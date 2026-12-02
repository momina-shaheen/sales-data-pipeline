import sys
from datetime import datetime

from src import config
from src.extract import extract_all
from src.load import get_engine, init_db, load_sales, log_run, wait_for_db
from src.logger import get_logger
from src.transform import transform

log = get_logger("etl.pipeline")


def run() -> bool:
    started = datetime.now()
    extracted = loaded = rejected = 0
    engine = get_engine(config.DATABASE_URL)
    try:
        log.info("=== ETL run started ===")
        wait_for_db(engine)
        init_db(engine)

        raw = extract_all(config.CSV_DIR, config.API_URL, config.API_RETRIES)
        extracted = len(raw)
        if raw.empty:
            log.warning("Nothing to process")
            log_run(engine, started, "SUCCESS", 0, 0, 0)
            return True

        clean, rejected = transform(raw)
        loaded = load_sales(engine, clean)

        log_run(engine, started, "SUCCESS", extracted, loaded, rejected)
        log.info("=== ETL run finished: %d loaded, %d rejected ===", loaded, rejected)
        return True
    except Exception as exc:
        log.exception("ETL run failed")
        try:
            log_run(engine, started, "FAILED", extracted, loaded, rejected, str(exc))
        except Exception:
            log.exception("Could not write failure record to etl_runs")
        return False


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
