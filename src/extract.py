import glob
import os
import time

import pandas as pd
import requests

from src.logger import get_logger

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
            df["source"] = "csv"
            frames.append(df)
            log.info("Read %d rows from %s", len(df), path)
        except Exception:
            # One bad file should not stop the whole run
            log.exception("Failed to read %s, skipping", path)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def extract_api(url: str, retries: int = 3) -> pd.DataFrame:
    if not url:
        log.info("API_URL not set, skipping API source")
        return pd.DataFrame()

    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            df = pd.DataFrame(resp.json()).astype(str)
            df["source"] = "api"
            log.info("Fetched %d rows from API", len(df))
            return df
        except Exception as exc:
            log.warning("API attempt %d/%d failed: %s", attempt, retries, exc)
            time.sleep(2 ** attempt)  # exponential backoff
    log.error("API extraction failed after %d attempts", retries)
    return pd.DataFrame()


def extract_all(csv_dir: str, api_url: str, retries: int) -> pd.DataFrame:
    frames = [extract_csv(csv_dir), extract_api(api_url, retries)]
    frames = [f for f in frames if not f.empty]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
