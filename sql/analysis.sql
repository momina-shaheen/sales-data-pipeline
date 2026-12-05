-- Sales analysis queries for the Automated Sales Data Pipeline
-- Run each query with: docker compose exec db psql -U etl_user -d sales_db -c "<query>"

-- Queries 1-3 use the Superstore CSV rows only (source = 'csv').

-- 1. Top 5 products by revenue
SELECT product, COUNT(*) AS line_items, ROUND(SUM(total_amount),2) AS revenue
FROM sales
WHERE source = 'csv'
GROUP BY product
ORDER BY revenue DESC
LIMIT 5;

-- 2. Revenue by region
SELECT region,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(*) AS line_items,
       ROUND(SUM(total_amount),2) AS revenue
FROM sales
WHERE source = 'csv'
GROUP BY region
ORDER BY revenue DESC;

-- 3. Revenue by category, with share of total
SELECT category,
       COUNT(*) AS line_items,
       ROUND(SUM(total_amount),2) AS revenue,
       ROUND(100.0 * SUM(total_amount) / (SELECT SUM(total_amount) FROM sales WHERE source = 'csv'), 1) AS pct_of_total
FROM sales
WHERE source = 'csv'
GROUP BY category
ORDER BY revenue DESC;

-- 4. Rows and revenue by source (csv vs api)
SELECT source,
       COUNT(*) AS line_items,
       COUNT(DISTINCT order_id) AS orders,
       ROUND(SUM(total_amount),2) AS revenue
FROM sales
GROUP BY source;
