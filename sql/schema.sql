CREATE TABLE IF NOT EXISTS sales (
    row_id        VARCHAR(50) PRIMARY KEY,
    order_id      VARCHAR(50)  NOT NULL,
    order_date    DATE         NOT NULL,
    customer_id   VARCHAR(50),
    product       VARCHAR(255) NOT NULL,
    category      VARCHAR(100),
    sub_category  VARCHAR(100),
    quantity      INTEGER      NOT NULL CHECK (quantity > 0),
    unit_price    NUMERIC(12,2) NOT NULL CHECK (unit_price >= 0),
    total_amount  NUMERIC(14,2) NOT NULL,
    region        VARCHAR(100),
    state         VARCHAR(100),
    city          VARCHAR(100),
    source        VARCHAR(20),
    loaded_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_sales_order_id ON sales(order_id);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(order_date);
CREATE INDEX IF NOT EXISTS idx_sales_product ON sales(product);

CREATE TABLE IF NOT EXISTS etl_runs (
    run_id         SERIAL PRIMARY KEY,
    started_at     TIMESTAMP NOT NULL,
    finished_at    TIMESTAMP,
    status         VARCHAR(20),
    rows_extracted INTEGER,
    rows_loaded    INTEGER,
    rows_rejected  INTEGER,
    error_message  TEXT
);
