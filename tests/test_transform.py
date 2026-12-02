import pandas as pd

from src.transform import transform


def make_df():
    return pd.DataFrame({
        "order_id": ["1", "2", "2", "3", "4", "5"],
        "order_date": ["2026-01-01", "2026-01-02", "2026-01-02", "bad", "2026-01-04", "2026-01-05"],
        "customer_id": ["a", "b", "b", "c", "d", "e"],
        "product": [" Laptop ", "Mouse", "Mouse", "Desk", "Chair", "Pen"],
        "category": ["x"] * 6,
        "quantity": ["1", "2", "2", "1", "-3", "2"],
        "unit_price": ["100", "10", "10", "50", "20", None],
        "region": ["north", "south", "south", "east", "west", "north"],
        "source": ["csv"] * 6,
    })


def test_cleaning_rules():
    clean, rejected = transform(make_df())
    assert list(clean["order_id"]) == ["1", "2"]
    assert rejected == 4
    assert clean.loc[0, "product"] == "Laptop"
    assert clean.loc[1, "total_amount"] == 20.0
    assert clean.loc[0, "region"] == "North"


def test_empty_input():
    clean, rejected = transform(pd.DataFrame())
    assert clean.empty and rejected == 0


def test_superstore_style_columns():
    """Row_ID/Product_Name/Sales layout, day-first dates, no quantity column."""
    raw = pd.DataFrame({
        "Row_ID": ["1", "2", "3", "3"],
        "Order_ID": ["CA-2017-1", "CA-2017-1", "CA-2017-2", "CA-2017-2"],
        "Order_Date": ["08/11/2017", "08/11/2017", "not-a-date", "12/06/2016"],
        "Customer_ID": ["CG-1", "CG-1", "DV-2", "DV-2"],
        "Region": ["south", "south", "West", "West"],
        "Category": ["Furniture", "Furniture", "Office Supplies", "Office Supplies"],
        "Sub_Category": ["Bookcases", "Chairs", "Labels", "Labels"],
        "Product_Name": ["Bush Bookcase", "Hon Chair", "Labels", "Labels"],
        "Sales": ["261.96", "731.94", "14.62", "14.62"],
        "source": ["csv"] * 4,
    })
    clean, rejected = transform(raw)
    # two lines of the same order are both kept (different Row_ID)
    assert list(clean["row_id"]) == ["1", "2", "3"] or len(clean) == 3
    assert str(clean.loc[0, "order_date"]) == "2017-11-08"    # day-first
    assert clean.loc[0, "quantity"] == 1                      # assumed
    assert clean.loc[0, "total_amount"] == 261.96             # equals Sales
    assert clean.loc[0, "region"] == "South"
