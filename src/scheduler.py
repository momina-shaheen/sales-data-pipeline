import time

import schedule

from src import config
from src.logger import get_logger
from src.pipeline import run

log = get_logger("etl.scheduler")

if __name__ == "__main__":
    log.info("Scheduler started, daily run at %s", config.RUN_AT)
    for attempt in range(1, 4):  # run once on startup, retry if it failed
        if run():
            break
        log.warning("Startup run failed (attempt %d/3), retrying in 60 seconds", attempt)
        time.sleep(60)
    schedule.every().day.at(config.RUN_AT).do(run)
    while True:
        schedule.run_pending()
        time.sleep(30)
