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
