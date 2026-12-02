import pandas as pd

from src.logger import get_logger

log = get_logger("etl.transform")

REQUIRED = ["order_id", "order_date", "product", "quantity", "unit_price"]
COLUMNS = ["order_id", "order_date", "customer_id", "product", "category",
           "quantity", "unit_price", "total_amount", "region", "source"]


def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Clean raw data. Returns (clean_df, rejected_count)."""
    if df.empty:
        return pd.DataFrame(columns=COLUMNS), 0

    df = df.copy()
    start = len(df)

    # Standardize column names
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    for col in COLUMNS:
        if col not in df.columns and col != "total_amount":
            df[col] = None

    # Trim text and normalize casing
    for col in ["order_id", "customer_id", "product", "category", "region"]:
        df[col] = df[col].astype("string").str.strip()
    df["region"] = df["region"].str.title()
    df["category"] = df["category"].str.title()

    # Type conversion (bad values become NaN/NaT instead of crashing)
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce").dt.date
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    # Drop rows missing required fields
    df = df.dropna(subset=REQUIRED)

    # Business rules
    df = df[(df["quantity"] > 0) & (df["unit_price"] >= 0)]

    # Remove duplicates (keep the latest occurrence)
    df = df.drop_duplicates(subset="order_id", keep="last")

    df["quantity"] = df["quantity"].astype(int)
    df["total_amount"] = (df["quantity"] * df["unit_price"]).round(2)

    df = df[COLUMNS].reset_index(drop=True)
    rejected = start - len(df)
    log.info("Transform done: %d in, %d clean, %d rejected", start, len(df), rejected)
    return df, rejected
