from datetime import datetime

import pandas as pd
from sqlalchemy import MetaData, Table, create_engine, text
from sqlalchemy.dialects.postgresql import insert

from src.logger import get_logger

log = get_logger("etl.load")


def get_engine(url: str):
    return create_engine(url, pool_pre_ping=True)


def init_db(engine, schema_path: str = "sql/schema.sql") -> None:
    with open(schema_path) as f:
        ddl = f.read()
    with engine.begin() as conn:
        conn.execute(text(ddl))


def load_sales(engine, df: pd.DataFrame) -> int:
    """Upsert rows into sales. Re-running the pipeline never creates duplicates."""
    if df.empty:
        return 0
    sales = Table("sales", MetaData(), autoload_with=engine)
    records = df.astype(object).where(df.notna(), None).to_dict("records")

    stmt = insert(sales).values(records)
    update_cols = {c.name: c for c in stmt.excluded if c.name not in ("order_id", "loaded_at")}
    stmt = stmt.on_conflict_do_update(index_elements=["order_id"], set_=update_cols)

    with engine.begin() as conn:  # single transaction: all or nothing
        conn.execute(stmt)
    log.info("Upserted %d rows into sales", len(records))
    return len(records)


def log_run(engine, started: datetime, status: str, extracted: int,
            loaded: int, rejected: int, error: str | None = None) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("""INSERT INTO etl_runs
                    (started_at, finished_at, status, rows_extracted, rows_loaded, rows_rejected, error_message)
                    VALUES (:s, :f, :st, :e, :l, :r, :err)"""),
            {"s": started, "f": datetime.now(), "st": status, "e": extracted,
             "l": loaded, "r": rejected, "err": error},
        )
