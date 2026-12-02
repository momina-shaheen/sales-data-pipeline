import os
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("POSTGRES_USER", "etl_user")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "etl_pass")
DB_NAME = os.getenv("POSTGRES_DB", "sales_db")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

CSV_DIR = os.getenv("CSV_DIR", "data/raw")
API_URL = os.getenv("API_URL", "").strip()
API_RETRIES = int(os.getenv("API_RETRIES", "3"))
RUN_AT = os.getenv("RUN_AT", "02:00")
