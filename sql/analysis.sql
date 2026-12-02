-- Sales analysis queries for the Automated Sales Data Pipeline
-- Run each query with: docker compose exec db psql -U etl_user -d sales_db -c "<query>"

-- 1. Top 5 products by revenue
SELECT product, COUNT(*) AS orders, ROUND(SUM(total_amount),2) AS revenue
FROM sales
GROUP BY product
ORDER BY revenue DESC
LIMIT 5;

-- 2. Revenue by region
SELECT region, COUNT(*) AS orders, ROUND(SUM(total_amount),2) AS revenue
FROM sales
GROUP BY region
ORDER BY revenue DESC;

-- 3. Monthly revenue
SELECT TO_CHAR(order_date,'YYYY-MM') AS month, COUNT(*) AS orders, ROUND(SUM(total_amount),2) AS revenue
FROM sales
GROUP BY 1
ORDER BY 1;
