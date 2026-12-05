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


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Order ID / Order-ID / order_id -> order_id, and map known aliases."""
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns]
    return df.rename(columns=ALIASES)


def _capitalize_words(series: pd.Series) -> pd.Series:
    """'north' -> 'North', "men's clothing" -> "Men's Clothing" (str.title() breaks on apostrophes)."""
    return series.str.replace(r"(^|\s)([a-z])", lambda m: m.group(1) + m.group(2).upper(), regex=True)


def _parse_dates(series: pd.Series) -> pd.Series:
    """Accept ISO dates (2024-07-20) and day-first dates (08/11/2017)."""
    s = series.astype("string").str.strip().str.slice(0, 10)   # drop any time part (2020-03-01T00:00:00Z)
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    dmy = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(dmy).dt.date


def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Clean raw data. Returns (clean_df, rejected_count)."""
    if df.empty:
        return pd.DataFrame(columns=COLUMNS), 0

    df = df.copy()
    start = len(df)

    df = normalize_columns(df)

    # Datasets without a row id: use the order id
    if "row_id" not in df.columns and "order_id" in df.columns:
        df["row_id"] = df["order_id"]

    # Numbers: bad values become NaN instead of crashing
    for col in ("sales", "quantity", "unit_price"):
        if col not in df.columns:
            df[col] = float("nan")
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Rows that only have `sales` (no quantity / unit price): assume one unit per line item
    has_sales = df["sales"].notna()
    df["quantity"] = df["quantity"].where(df["quantity"].notna() | ~has_sales, 1)
    df["unit_price"] = df["unit_price"].where(df["unit_price"].notna() | ~has_sales,
                                              df["sales"] / df["quantity"])

    for col in COLUMNS:
        if col not in df.columns and col != "total_amount":
            df[col] = None

    # Trim text and normalize casing
    for col in TEXT_COLS:
        df[col] = df[col].astype("string").str.strip()
    df["region"] = _capitalize_words(df["region"])
    df["category"] = _capitalize_words(df["category"])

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
