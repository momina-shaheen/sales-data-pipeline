import glob
import os
import time

import pandas as pd
import requests

from src.logger import get_logger
from src.transform import normalize_columns

log = get_logger("etl.extract")


def extract_csv(csv_dir: str) -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(csv_dir, "*.csv")))
    if not files:
        log.warning("No CSV files found in %s", csv_dir)
        return pd.DataFrame()

    frames = []
    for path in files:
        try:
            try:
                df = pd.read_csv(path, dtype=str)
            except UnicodeDecodeError:
                df = pd.read_csv(path, dtype=str, encoding="latin-1")
            df = normalize_columns(df)
            df["source"] = "csv"
            frames.append(df)
            log.info("Read %d rows from %s", len(df), path)
        except Exception:
            # One bad file should not stop the whole run
            log.exception("Failed to read %s, skipping", path)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _get_json(url: str, retries: int):
    """GET a URL and return its JSON, retrying with exponential backoff. None if it never works."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            log.warning("API request %s failed (attempt %d/%d): %s", url, attempt, retries, exc)
            time.sleep(2 ** attempt)
    return None


def extract_api(base_url: str, retries: int = 3) -> pd.DataFrame:
    """Read orders from a Fake Store style API: /carts (orders) joined with /products (prices)."""
    if not base_url:
        log.info("API_URL not set, skipping API source")
        return pd.DataFrame()

    base = base_url.rstrip("/")
    carts = _get_json(f"{base}/carts", retries)
    products = _get_json(f"{base}/products", retries)
    if carts is None or products is None:
        log.error("API extraction failed after %d attempts", retries)
        return pd.DataFrame()

    product_by_id = {p["id"]: p for p in products}
    rows, skipped = [], 0
    for cart in carts:
        for line in cart.get("products", []):
            product = product_by_id.get(line.get("productId"))
            if product is None:
                skipped += 1
                continue
            rows.append({
                "row_id": f"api-{cart['id']}-{line['productId']}",
                "order_id": f"API-{cart['id']}",
                "order_date": str(cart["date"])[:10],
                "customer_id": f"U{cart['userId']}",
                "product": product["title"],
                "category": product["category"],
                "quantity": line["quantity"],
                "unit_price": product["price"],
            })
    if skipped:
        log.warning("Skipped %d cart lines whose product was not found", skipped)

    df = pd.DataFrame(rows).astype(str)
    df["source"] = "api"
    log.info("Fetched %d order lines from API (%d carts)", len(df), len(carts))
    return df


def extract_all(csv_dir: str, api_url: str, retries: int) -> pd.DataFrame:
    frames = [extract_csv(csv_dir), extract_api(api_url, retries)]
    frames = [f for f in frames if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
