from unittest.mock import MagicMock, patch

import pandas as pd

from src.extract import extract_api, extract_all
from src.transform import transform

CARTS = [
    {"id": 1, "userId": 1, "date": "2020-03-02T00:00:02.000Z",
     "products": [{"productId": 1, "quantity": 4}, {"productId": 2, "quantity": 1}]},
    {"id": 2, "userId": 3, "date": "2020-03-01T00:00:00.000Z",
     "products": [{"productId": 2, "quantity": 2}, {"productId": 99, "quantity": 1}]},  # 99 does not exist
]
PRODUCTS = [
    {"id": 1, "title": "Backpack", "price": 109.95, "category": "men's clothing"},
    {"id": 2, "title": "Slim T-Shirt", "price": 22.3, "category": "men's clothing"},
]


def fake_get(url, timeout=30):
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = CARTS if url.endswith("/carts") else PRODUCTS
    return resp


def test_api_orders_are_joined_with_product_details():
    with patch("src.extract.requests.get", side_effect=fake_get):
        df = extract_api("https://example.test/", retries=1)
    assert len(df) == 3                                   # the unknown product line is skipped
    assert set(df["source"]) == {"api"}
    first = df.iloc[0]
    assert first["row_id"] == "api-1-1"
    assert first["order_id"] == "API-1"
    assert first["order_date"] == "2020-03-02"
    assert first["product"] == "Backpack" and first["unit_price"] == "109.95"


def test_api_failure_returns_empty_frame():
    with patch("src.extract.requests.get", side_effect=RuntimeError("boom")), \
         patch("src.extract.time.sleep"):
        df = extract_api("https://example.test", retries=2)
    assert df.empty


def test_api_not_configured_is_skipped():
    assert extract_api("", retries=1).empty


def test_csv_and_api_rows_clean_together(tmp_path):
    # Superstore-style CSV (Sales only) + API rows (quantity and unit price)
    (tmp_path / "s.csv").write_text(
        "Row_ID,Order_ID,Order_Date,Customer_ID,Region,Category,Product_Name,Sales\n"
        "1,CA-1,8/11/2017,CG-1,south,Furniture,Bookcase,261.96\n"
        "2,CA-1,8/11/2017,CG-1,south,Furniture,Chair,731.94\n"
    )
    with patch("src.extract.requests.get", side_effect=fake_get):
        raw = extract_all(str(tmp_path), "https://example.test", retries=1)
    clean, rejected = transform(raw)
    assert rejected == 0 and len(clean) == 5               # 2 csv + 3 api rows
    csv_rows = clean[clean["source"] == "csv"]
    api_rows = clean[clean["source"] == "api"]
    assert list(csv_rows["quantity"]) == [1, 1]            # assumed one unit
    assert list(csv_rows["total_amount"]) == [261.96, 731.94]
    assert api_rows.iloc[0]["quantity"] == 4               # real quantity kept
    assert api_rows.iloc[0]["total_amount"] == 439.8       # 4 x 109.95
    assert "Men's Clothing" in set(api_rows["category"])   # apostrophe-safe capitalisation
    assert str(csv_rows.iloc[0]["order_date"]) == "2017-11-08"
