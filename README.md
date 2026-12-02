<div align="center">

# Automated Sales Data Pipeline

**An end-to-end ETL pipeline that turns messy sales files and API data into a clean, query-ready PostgreSQL database, automatically.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-ETL-150458?logo=pandas&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

</div>

> **Status:** 🚧 In progress. See the [progress tracker](#progress-tracker).

---

## Table of contents

- [Abstract](#abstract)
- [Demo](#demo)
- [Results](#results)
- [Core capabilities](#core-capabilities)
- [How the pipeline works](#how-the-pipeline-works)
- [System architecture](#system-architecture)
- [Data cleaning rules](#data-cleaning-rules)
- [Database design](#database-design)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Progress tracker](#progress-tracker)
- [Future enhancements](#future-enhancements)
- [Author](#author)
- [License](#license)

---

## Abstract

Sales data usually arrives in different shapes: CSV exports, API responses, files with missing values, duplicate rows and inconsistent formats. Cleaning and loading it by hand is slow and easy to get wrong.

This project automates the whole flow. It reads sales data from CSV files and an optional REST API, cleans and validates it with Pandas, and loads it into PostgreSQL using idempotent upserts. Every run is logged to files and to an audit table, and the whole system starts with a single `docker compose up` command.

### Project goals

- Automate extraction, transformation and loading with no manual steps.
- Keep the pipeline safe to re-run: no duplicate rows, no half-loaded batches.
- Make failures visible: clear logs and a per-run audit record.
- Keep the code modular: extract, transform, load and scheduling are separate.
- Package everything with Docker so it runs the same on any machine.

## Demo

Screenshots from a real run on the 20,000-order synthetic dataset.

**Pipeline logs:** 20,400 raw rows read, 1,000 rejected, 19,400 loaded.

![Pipeline logs](docs/01-logs.png)

**`etl_runs` audit table:** every run is recorded, including row counts and status.

![etl_runs table](docs/02-etl-runs.png)

**Running containers:** PostgreSQL (healthy) and the pipeline.

![Containers](docs/03-containers.png)

## Results

Run on a synthetic dataset of 20,000 orders (plus 400 injected duplicate rows) containing deliberately dirty data.

| Metric | Value |
|---|---|
| Raw rows extracted | 20,400 |
| Rows rejected (duplicates, bad dates, negative quantities, missing prices) | 1,000 |
| Clean rows loaded into `sales` | 19,400 |
| Pipeline runs completed | 3, all `SUCCESS` |
| Rows in `sales` after repeated runs | 19,400 (no duplicates, so loads are idempotent) |

### Sample analysis (`sql/analysis.sql`)

**Top 5 products by revenue**

| Product | Orders | Revenue |
|---|---|---|
| Laptop | 978 | 5,293,073.31 |
| Smartphone | 928 | 3,287,596.56 |
| Tablet | 981 | 2,623,939.58 |
| Desk | 1,201 | 2,281,374.28 |
| Office Chair | 1,247 | 1,573,644.18 |

**Revenue by region**

| Region | Orders | Revenue |
|---|---|---|
| West | 3,993 | 4,177,304.50 |
| South | 3,920 | 4,022,614.21 |
| Central | 3,859 | 3,919,486.45 |
| North | 3,851 | 3,900,704.23 |
| East | 3,777 | 3,876,947.87 |

> The data is synthetic and randomly generated, so these figures demonstrate the pipeline and queries, not real business performance.

## Core capabilities

| Capability | What it provides |
|---|---|
| Multi-source extraction | Reads every CSV in `data/raw/` and optionally pulls from a REST API. |
| Resilient API calls | Retries failed requests with exponential backoff; one bad source never stops the run. |
| Data cleaning | Type casting, trimming, text normalization, validation and deduplication with Pandas. |
| Rejected-row tracking | Counts how many rows were rejected in each run. |
| Idempotent loading | `INSERT ... ON CONFLICT DO UPDATE` inside a single transaction, so re-runs are safe. |
| Run auditing | Every run (success or failure) is saved in the `etl_runs` table. |
| Logging | Console logs plus rotating log files in `logs/`. |
| Automation | A scheduler runs the pipeline at startup and then once per day. |
| Containerization | PostgreSQL and the pipeline start together with Docker Compose and a database healthcheck. |
| Quality checks | Unit tests with pytest and a GitHub Actions CI workflow. |

## How the pipeline works

```mermaid
flowchart LR
    A[CSV files] --> C[Extract]
    B[REST API] --> C
    C --> D[Standardize columns]
    D --> E[Cast types and trim text]
    E --> F[Validate rows]
    F -->|Invalid| G[Reject and count]
    F -->|Valid| H[Remove duplicates]
    H --> I[Calculate total_amount]
    I --> J[Upsert into PostgreSQL]
    J --> K[Write run record to etl_runs]
    G --> K
```

### Run lifecycle

1. The scheduler (or you) starts a run and the database schema is created if needed.
2. CSV files and the API are read into one Pandas DataFrame.
3. The transform step cleans the data and counts rejected rows.
4. Clean rows are upserted into `sales` in one transaction.
5. The result (status, row counts, error message if any) is written to `etl_runs`.

## System architecture

```mermaid
flowchart TB
    subgraph Sources
      CSV[CSV files in data/raw]
      API[REST API]
    end

    subgraph Pipeline[Python container]
      EX[extract.py]
      TR[transform.py]
      LD[load.py]
      PL[pipeline.py]
      SC[scheduler.py]
      LG[logger.py]
    end

    subgraph DB[PostgreSQL container]
      S[(sales)]
      R[(etl_runs)]
    end

    CSV --> EX
    API --> EX
    SC --> PL
    PL --> EX --> TR --> LD
    LD --> S
    PL --> R
    PL -.-> LG
```

## Data cleaning rules

| Rule | Action |
|---|---|
| Column names | Lower-cased, spaces replaced with underscores |
| Text fields | Whitespace trimmed; region and category title-cased |
| Dates | Converted to real dates; invalid dates are rejected |
| Quantity and price | Converted to numbers; non-numeric values are rejected |
| Missing required fields | Row rejected |
| Business rules | Quantity must be greater than 0 and price cannot be negative |
| Duplicates | Duplicate order IDs removed (latest kept) |
| Derived field | `total_amount = quantity × unit_price` |

## Database design

**`sales`** holds the cleaned sales records, with primary key, `CHECK` constraints and indexes on date and product.

**`etl_runs`** is the audit table:

| Column | Meaning |
|---|---|
| `started_at`, `finished_at` | When the run began and ended |
| `status` | `SUCCESS` or `FAILED` |
| `rows_extracted` | Rows read from all sources |
| `rows_loaded` | Rows written to `sales` |
| `rows_rejected` | Rows removed during cleaning |
| `error_message` | Error text for failed runs |

The full SQL is in [`sql/schema.sql`](sql/schema.sql).

## Technology stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Pipeline code |
| Pandas | Data cleaning and transformation |
| SQLAlchemy and psycopg2 | Database access and upserts |
| PostgreSQL 16 | Data storage |
| Requests | API extraction |
| Schedule | Daily automation |
| Docker and Docker Compose | Containerization |
| Pytest | Unit tests |
| GitHub Actions | Continuous integration |

## Project structure

```
sales-data-pipeline/
├── src/
│   ├── config.py        # environment settings
│   ├── logger.py        # console and rotating file logs
│   ├── extract.py       # CSV and API extraction
│   ├── transform.py     # cleaning and validation
│   ├── load.py          # PostgreSQL upsert and run logging
│   ├── pipeline.py      # runs one full ETL cycle
│   └── scheduler.py     # daily automation
├── sql/schema.sql       # tables and indexes
├── data/raw/            # input CSV files
├── tests/               # unit tests
├── .github/workflows/   # CI
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Getting started

### Prerequisites

- Docker Desktop
- Git
- Python 3.11 (only needed to run tests locally)

### 1. Clone the repository

```bash
git clone https://github.com/momina-shaheen/sales-data-pipeline.git
cd sales-data-pipeline
```

### 2. Add the data

This project uses a synthetic dataset of 20,000 orders with realistic dirty data (duplicates, bad dates, negative quantities, missing prices, inconsistent casing). Raw CSV files are not committed to the repository, so generate it first:

```bash
pip install pandas
python scripts/generate_sales_data.py --rows 20000 --out data/raw/sales_20k.csv
```

You can also drop your own sales CSV (for example from Kaggle) into `data/raw/`; the column names may need mapping in `src/transform.py`.

### 3. Configure and run

```bash
cp .env.example .env
docker compose up --build
```

### 4. Check the results

```bash
docker compose exec db psql -U etl_user -d sales_db -c "SELECT * FROM sales LIMIT 10;"
docker compose exec db psql -U etl_user -d sales_db -c "SELECT * FROM etl_runs;"
```

## Configuration

All settings live in `.env` (see `.env.example`).

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_USER` | `etl_user` | Database user |
| `POSTGRES_PASSWORD` | `etl_pass` | Database password (change it) |
| `POSTGRES_DB` | `sales_db` | Database name |
| `POSTGRES_HOST` | `db` | Database host (`localhost` outside Docker) |
| `POSTGRES_PORT` | `5432` | Database port |
| `CSV_DIR` | `data/raw` | Folder with input CSV files |
| `API_URL` | empty | Optional API endpoint; skipped if empty |
| `API_RETRIES` | `3` | API retry attempts |
| `RUN_AT` | `02:00` | Daily run time (24h) |

## Testing

```bash
pip install -r requirements.txt
pytest -q
```

The tests cover the cleaning rules (duplicates, bad dates, negative quantities, missing prices) and empty input. CI runs them on every push.

## Troubleshooting

**The pipeline cannot connect to the database.** Make sure the `db` container is healthy (`docker compose ps`) and that `POSTGRES_HOST=db` in `.env` when running inside Docker.

**Nothing is loaded.** Check that your CSV is in `data/raw/` and look at `logs/etl.log` for the number of rejected rows.

**Dates are all rejected.** The date format in your CSV may differ from what the transform step expects; check the `order_date` column.

**Garbled characters when reading the CSV.** Some CSV files use `latin-1` encoding instead of UTF-8.

**Port 5432 already in use.** Stop any local PostgreSQL service or change the host port in `docker-compose.yml`.

## Progress tracker

- [x] Project structure, Dockerfile and Docker Compose
- [x] Extract, transform and load modules with logging
- [x] Unit tests and CI workflow
- [x] Generate a 20,000-row synthetic dataset with realistic dirty data
- [ ] Connect a real dataset (for example from Kaggle) with column mapping
- [ ] Connect a real API source
- [x] End-to-end run in Docker and idempotency check
- [x] SQL analysis queries
- [ ] Dashboard (Power BI or Tableau)
- [x] Add screenshots and results to this README

## Future enhancements

- Data quality report saved for each run (which rows were rejected and why).
- Store rejected rows in a separate table instead of dropping them.
- Incremental loading so only new files or records are processed.
- Orchestration with Apache Airflow.
- Alerts (email or Slack) when a run fails.
- Dashboard connected directly to the `sales` table.
- Integration tests that run the full pipeline against a test database.

## Author

**Momina Shaheen** · Data Engineer focused on AI

[GitHub](https://github.com/momina-shaheen) · [LinkedIn](https://www.linkedin.com/in/momina-shaheenn)

## License

Released under the MIT License. Add a `LICENSE` file to the repository root.
