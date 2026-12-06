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
- [Problem and business questions](#problem-and-business-questions)
- [Demo](#demo)
- [Results](#results)
- [Dashboard](#dashboard)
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

## Problem and business questions

**The problem.** Sales data comes from several places and is usually messy: duplicate rows, invalid dates, missing prices. Cleaning it by hand is slow, easy to get wrong and hard to trust. This pipeline loads it automatically into one clean, queryable PostgreSQL table, in the same way on every run, and keeps a record of each run.

**Business questions the loaded data answers** (Superstore CSV rows, see [Results](#results)):

| Question | Answer from this project |
|---|---|
| Which products earn the most? | Canon imageCLASS 2200 Advanced Copier leads (61,599.83), followed by Fellowes PB500, Cisco TelePresence EX90, HON 5400 and GBC DocuBind TL300. |
| Which region leads and which lags? | West leads (710,219.60) and South lags (389,151.38). South has about half the orders of West (810 vs 1,587). |
| How is revenue split by category? | Technology 36.6%, Furniture 32.2%, Office Supplies 31.2%. |
| Is counting rows enough? | No. Office Supplies has the most line items (5,909) but the smallest revenue share. |
| What is a typical order worth? | 459.48 on average. East orders are worth more than West orders (about 489 vs 448), so West leads because it has more orders, not bigger ones. |

**Data quality questions the pipeline answers**

- **Did everything load?** Yes. Revenue in PostgreSQL matches the source CSV (the only difference is rounding).
- **Is re-running safe?** Yes. Repeated runs never create duplicate rows (upserts on `row_id`).
- **How do I know a run failed?** Every run, successful or not, is recorded in `etl_runs` with row counts and any error message.

**Limits.** Superstore is a sample dataset, not real company data. It has no quantity column (one unit per line item is assumed), and profit and customer segment are not loaded, so profitability questions are out of scope. The API source is a public mock API.

## Demo

Screenshots from a run on the synthetic test dataset (20,400 rows with deliberately dirty data, used to test the cleaning step).

**Pipeline logs:** 20,400 raw rows read, 1,000 rejected, 19,400 loaded.

![Pipeline logs](docs/01-logs.png)

**`etl_runs` audit table:** every run is recorded, including row counts and status.

![etl_runs table](docs/02-etl-runs.png)

**Running containers:** PostgreSQL (healthy) and the pipeline.

![Containers](docs/03-containers.png)

**Power BI dashboard** built on top of the PostgreSQL `sales` table (Superstore data).

![Power BI dashboard](docs/04-dashboard.png)

## Results

### Real dataset: Superstore sales (Kaggle, `source = csv`)

| Metric | Value |
|---|---|
| Rows extracted | 9,800 |
| Rows rejected | 0 (this dataset was already clean) |
| Rows loaded into `sales` | 9,800 |
| Distinct orders | 4,922 (one order can have several line items) |
| Total revenue in PostgreSQL | 2,261,536.55 |
| Total `Sales` in the source CSV | 2,261,536.78 |

The 0.23 difference comes from rounding `Sales` values with 3 to 4 decimals to 2 decimals when loading.

> **Assumption:** this dataset has no quantity column, so each row is treated as one line item (`quantity = 1`, `unit_price = sales`).

**Top 5 products by revenue**

| Product | Line items | Revenue |
|---|---|---|
| Canon imageCLASS 2200 Advanced Copier | 5 | 61,599.83 |
| Fellowes PB500 Electric Punch Plastic… | 10 | 27,453.38 |
| Cisco TelePresence System EX90 Videoco… | 1 | 22,638.48 |
| HON 5400 Series Task Chairs for Big an… | 8 | 21,870.57 |
| GBC DocuBind TL300 Electric Binding Sy… | 11 | 19,823.47 |

**Revenue by region**

| Region | Orders | Line items | Revenue |
|---|---|---|---|
| West | 1,587 | 3,140 | 710,219.60 |
| East | 1,369 | 2,785 | 669,518.79 |
| Central | 1,156 | 2,277 | 492,646.78 |
| South | 810 | 1,598 | 389,151.38 |

**Revenue by category**

| Category | Line items | Revenue | Share of total |
|---|---|---|---|
| Technology | 1,813 | 827,455.86 | 36.6% |
| Furniture | 2,078 | 728,658.50 | 32.2% |
| Office Supplies | 5,909 | 705,422.19 | 31.2% |

Office Supplies has the most line items (5,909) but the smallest share of revenue, while Technology earns the most from far fewer line items. The queries are in [`sql/analysis.sql`](sql/analysis.sql).

### API source: Fake Store API (`source = api`)

The pipeline also pulls orders from a public mock REST API (`/carts` joined with `/products` for names, categories and prices). It is test data, not real sales, and it is the only source here with real quantities.

| Metric | Value |
|---|---|
| Carts fetched | 7 |
| Order lines loaded | 14 |
| Revenue from the API rows | 4,691.27 |
| Rows in `sales` after both sources | 9,814 (9,800 CSV + 14 API) |
| Rows after re-running the pipeline | 9,814 (no duplicates) |

The Superstore tables above, `sql/analysis.sql` and the dashboard screenshot are for the CSV source (`source = 'csv'`). The dashboard was built before the API source was added.

### Synthetic test dataset (cleaning and idempotency test)

A generated dataset of 20,000 orders plus 400 injected duplicate rows, with deliberately dirty data (bad dates, negative quantities, missing prices, inconsistent casing).

| Metric | Value |
|---|---|
| Raw rows extracted | 20,400 |
| Rows rejected (duplicates, bad dates, negative quantities, missing prices) | 1,000 |
| Clean rows loaded into `sales` | 19,400 |
| Pipeline runs completed | 3, all `SUCCESS` |
| Rows in `sales` after repeated runs | 19,400 (no duplicates, so loads are idempotent) |

## Dashboard

A Power BI dashboard connects directly to the PostgreSQL `sales` table (Power BI Desktop, PostgreSQL connector, `localhost:5432`, Import mode) and reads the data the pipeline loaded.

**Contents**

- KPI cards: total revenue, orders, line items and average order value
- Line chart of revenue by month
- Revenue by region, revenue by category, and the top 10 products
- Region and category filters (slicers) that update every visual

**How the numbers are defined**

| Metric | Definition |
|---|---|
| Total revenue | Sum of `total_amount` |
| Orders | Distinct count of `order_id` |
| Line items | Count of `row_id` |
| Average order value | Revenue divided by distinct orders (DAX below) |

```
Avg Order Value = DIVIDE(SUM('public sales'[total_amount]), DISTINCTCOUNT('public sales'[order_id]))
Month = FORMAT('public sales'[order_date], "YYYY-MM")
```

The dashboard totals match the SQL results above (revenue 2.26M, 4,922 orders, 9,800 line items). The `.pbix` file is not committed because it embeds a copy of the dataset.

## Core capabilities

| Capability | What it provides |
|---|---|
| Multi-source extraction | Reads every CSV in `data/raw/` and optionally pulls orders from a REST API (Fake Store API: `/carts` joined with `/products`). |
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
| Column names | Lower-cased, spaces and hyphens replaced with underscores (`Product_Name` becomes `product`) |
| Text fields | Whitespace trimmed; region and category title-cased |
| Dates | ISO dates (`2024-07-20`) and day-first dates (`08/11/2017`) are converted to real dates; invalid dates are rejected |
| Quantity and price | Converted to numbers; non-numeric values are rejected. If a row has only `sales` (no quantity or unit price), `quantity = 1` and `unit_price = sales`; API rows keep their real quantity |
| Missing required fields | Row rejected |
| Business rules | Quantity must be greater than 0 and price cannot be negative |
| Duplicates | Duplicate `row_id` values removed (latest kept); if a file has no `row_id`, the order ID is used |
| Derived field | `total_amount = quantity × unit_price` |

## Database design

**`sales`** holds the cleaned sales records, with `row_id` as the primary key (one order can have several lines), `CHECK` constraints and indexes on order, date and product.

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
| Power BI Desktop | Dashboard on top of the PostgreSQL `sales` table |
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

The pipeline reads every CSV in `data/raw/`. Raw CSV files are not committed to the repository, so add one of these first:

**Option A: Superstore sales dataset from Kaggle (used for the real results above).** Download it from Kaggle (follow the dataset's own licence), then save the CSV as `data/raw/superstore.csv`. Expected columns: `Row_ID, Order_ID, Order_Date, ..., Region, ..., Category, Sub_Category, Product_Name, Sales`.

**Option B: generate a synthetic test dataset** with deliberately dirty data (duplicates, bad dates, negative quantities, missing prices):

```bash
pip install pandas
python scripts/generate_sales_data.py --rows 20000 --out data/raw/sales_20k.csv
```

Use one dataset at a time. If you switch datasets, reset the database first with `docker compose down -v`.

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
| `API_URL` | empty | Optional base URL of a Fake Store style API (`/carts` and `/products`), for example `https://fakestoreapi.com`; skipped if empty |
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

**Garbled characters when reading the CSV.** Some CSV files use `latin-1` instead of UTF-8. The pipeline retries with `latin-1` automatically.

**Port 5432 already in use.** Stop any local PostgreSQL service or change the host port in `docker-compose.yml`.

## Progress tracker

- [x] Project structure, Dockerfile and Docker Compose
- [x] Extract, transform and load modules with logging
- [x] Unit tests and CI workflow
- [x] Generate a 20,000-row synthetic dataset with realistic dirty data
- [x] Connect a real dataset (Superstore sales from Kaggle) with column mapping
- [x] Connect an API source (Fake Store API: carts joined with products)
- [x] End-to-end run in Docker and idempotency check
- [x] SQL analysis queries
- [x] Dashboard (Power BI)
- [x] Add screenshots and results to this README

## Future enhancements

- Data quality report saved for each run (which rows were rejected and why).
- Store rejected rows in a separate table instead of dropping them.
- Incremental loading so only new files or records are processed.
- Orchestration with Apache Airflow.
- Alerts (email or Slack) when a run fails.
- Schedule dashboard refresh and publish it online (Power BI Service).
- Integration tests that run the full pipeline against a test database.

## Author

**Momina Shaheen** · Data Engineer focused on AI

[GitHub](https://github.com/momina-shaheen) · [LinkedIn](https://www.linkedin.com/in/momina-shaheenn)

## License

Released under the MIT License. Add a `LICENSE` file to the repository root.
