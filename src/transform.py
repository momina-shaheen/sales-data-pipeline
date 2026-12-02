import pandas as pd

from src.logger import get_logger

log = get_logger("etl.transform")

REQUIRED = ["row_id", "order_id", "order_date", "product", "quantity", "unit_price"]
COLUMNS = ["row_id", "order_id", "order_date", "customer_id", "product", "category",
           "sub_category", "quantity", "unit_price", "total_amount", "region",
           "state", "city", "source"]
TEXT_COLS = ["row_id", "order_id", "customer_id", "product", "category",
             "sub_category", "region", "state", "city"]

# Different datasets name the same thing differently
ALIASES = {"product_name": "product"}


def _parse_dates(series: pd.Series) -> pd.Series:
    """Accept ISO dates (2024-07-20) and day-first dates (08/11/2017)."""
    s = series.astype("string").str.strip()
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    dmy = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(dmy).dt.date


def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Clean raw data. Returns (clean_df, rejected_count)."""
    if df.empty:
        return pd.DataFrame(columns=COLUMNS), 0

    df = df.copy()
    start = len(df)

    # Standardize column names (Order ID / Order-ID / order_id -> order_id)
    df.columns = [c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]
    df = df.rename(columns=ALIASES)

    # Datasets without a row id: use the order id
    if "row_id" not in df.columns and "order_id" in df.columns:
        df["row_id"] = df["order_id"]

    # Numbers: bad values become NaN instead of crashing
    had_qty = "quantity" in df.columns
    had_price = "unit_price" in df.columns
    if "sales" in df.columns:
        df["sales"] = pd.to_numeric(df["sales"], errors="coerce")
    if not had_qty and "sales" in df.columns:
        df["quantity"] = 1          # assumption: one unit per line item
    if had_qty or "quantity" in df.columns:
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    if had_price:
        df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    elif "sales" in df.columns:
        df["unit_price"] = df["sales"] / df["quantity"]

    for col in COLUMNS:
        if col not in df.columns and col != "total_amount":
            df[col] = None

    # Trim text and normalize casing
    for col in TEXT_COLS:
        df[col] = df[col].astype("string").str.strip()
    df["region"] = df["region"].str.title()
    df["category"] = df["category"].str.title()

    df["order_date"] = _parse_dates(df["order_date"])

    # Drop rows missing required fields
    df = df.dropna(subset=REQUIRED)

    # Business rules
    df = df[(df["quantity"] > 0) & (df["unit_price"] >= 0)]

    # Remove duplicates (keep the latest occurrence)
    df = df.drop_duplicates(subset="row_id", keep="last")

    df["quantity"] = df["quantity"].astype(int)
    df["total_amount"] = (df["quantity"] * df["unit_price"]).round(2)

    df = df[COLUMNS].reset_index(drop=True)
    rejected = start - len(df)
    log.info("Transform done: %d in, %d clean, %d rejected", start, len(df), rejected)
    return df, rejected
