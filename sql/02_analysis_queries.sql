-- =============================================================================
-- Task 3: SQL for Data Analysis — Ecommerce_SQL_Database
-- Covers:
--   a) SELECT, WHERE, ORDER BY, GROUP BY, HAVING
--   b) JOINS (INNER JOIN, LEFT JOIN, RIGHT JOIN)
--   c) Subqueries (Scalar, Correlated, Derived Table)
--   d) Aggregate Functions (SUM, AVG, COUNT, MIN, MAX) & ARPU + NULL handling
--   e) Views (CREATE VIEW) for reusable analysis
--   f) Query Optimization with Indexes (CREATE INDEX + EXPLAIN QUERY PLAN)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- [QUERY Q1] SELECT, WHERE, ORDER BY: Top High-Value Completed/Shipped Orders in Q4 2025
-- -----------------------------------------------------------------------------
SELECT
    o.order_id,
    o.order_date,
    c.full_name AS customer_name,
    c.segment,
    o.status,
    o.payment_method,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)) - o.discount_amount, 2) AS order_net_total
FROM orders o
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status IN ('Completed', 'Shipped')
  AND o.order_date >= '2025-10-01'
GROUP BY o.order_id, o.order_date, c.full_name, c.segment, o.status, o.payment_method, o.discount_amount
HAVING order_net_total >= 500
ORDER BY order_net_total DESC
LIMIT 10;

-- -----------------------------------------------------------------------------
-- [QUERY Q2] GROUP BY & HAVING: Payment Method & Order Status Breakdown
-- -----------------------------------------------------------------------------
SELECT
    o.payment_method,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CASE WHEN o.status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
    ROUND(100.0 * SUM(CASE WHEN o.status = 'Returned' THEN 1 ELSE 0 END) / COUNT(DISTINCT o.order_id), 1) AS return_rate_pct,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)), 2) AS gross_item_sales
FROM orders o
INNER JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.payment_method
HAVING COUNT(DISTINCT o.order_id) >= 10
ORDER BY gross_item_sales DESC;

-- -----------------------------------------------------------------------------
-- [QUERY Q3] INNER JOIN: Category Revenue, Units Sold, Cost & Gross Profit
-- -----------------------------------------------------------------------------
SELECT
    cat.category_name,
    cat.department,
    COUNT(DISTINCT o.order_id) AS valid_orders,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)), 2) AS net_sales,
    ROUND(SUM(oi.quantity * p.cost_price), 2) AS total_cogs,
    ROUND(SUM(oi.quantity * (oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) - p.cost_price)), 2) AS gross_profit,
    ROUND(
        100.0 * SUM(oi.quantity * (oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) - p.cost_price))
        / SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)),
        1
    ) AS realized_margin_pct
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN products p ON oi.product_id = p.product_id
INNER JOIN categories cat ON p.category_id = cat.category_id
WHERE o.status IN ('Completed', 'Shipped')
GROUP BY cat.category_id, cat.category_name, cat.department
ORDER BY net_sales DESC;

-- -----------------------------------------------------------------------------
-- [QUERY Q4] LEFT JOIN + NULL Handling: Inactive / Zero-Order Customers for Re-engagement
-- -----------------------------------------------------------------------------
SELECT
    c.customer_id,
    c.full_name,
    COALESCE(c.email, 'MISSING_EMAIL') AS contact_email,
    c.country,
    c.segment,
    c.signup_date,
    COUNT(o.order_id) AS order_count,
    COALESCE(MAX(o.order_date), 'Never Ordered') AS last_order_date
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.full_name, c.email, c.country, c.segment, c.signup_date
HAVING COUNT(o.order_id) = 0
ORDER BY c.signup_date ASC;

-- -----------------------------------------------------------------------------
-- [QUERY Q5] RIGHT JOIN: Identify Unsold Catalog Products (Dead Stock / New Launches)
-- -----------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    cat.category_name,
    p.unit_price,
    p.stock_qty,
    CASE WHEN p.is_active = 1 THEN 'Active' ELSE 'Inactive' END AS catalog_status,
    COALESCE(SUM(oi.quantity), 0) AS total_units_sold
FROM order_items oi
RIGHT JOIN products p ON oi.product_id = p.product_id
INNER JOIN categories cat ON p.category_id = cat.category_id
GROUP BY p.product_id, p.product_name, cat.category_name, p.unit_price, p.stock_qty, p.is_active
HAVING COALESCE(SUM(oi.quantity), 0) <= 5
ORDER BY total_units_sold ASC, p.stock_qty DESC;

-- -----------------------------------------------------------------------------
-- [QUERY Q6] Scalar Subquery: High-Value Customers Above Average Customer Spend
-- -----------------------------------------------------------------------------
SELECT
    cust_spend.customer_id,
    cust_spend.full_name,
    cust_spend.segment,
    cust_spend.country,
    cust_spend.orders_count,
    ROUND(cust_spend.total_spend, 2) AS total_spend,
    ROUND(
        (SELECT AVG(sub.total_spend)
         FROM (
             SELECT o2.customer_id,
                    SUM(oi2.quantity * oi2.unit_price * (1.0 - oi2.line_discount_pct / 100.0)) AS total_spend
             FROM orders o2
             INNER JOIN order_items oi2 ON o2.order_id = oi2.order_id
             WHERE o2.status IN ('Completed', 'Shipped')
             GROUP BY o2.customer_id
         ) sub),
        2
    ) AS avg_buyer_spend
FROM (
    SELECT
        c.customer_id,
        c.full_name,
        c.segment,
        c.country,
        COUNT(DISTINCT o.order_id) AS orders_count,
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)) AS total_spend
    FROM customers c
    INNER JOIN orders o ON c.customer_id = o.customer_id
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    WHERE o.status IN ('Completed', 'Shipped')
    GROUP BY c.customer_id, c.full_name, c.segment, c.country
) cust_spend
WHERE cust_spend.total_spend > (
    SELECT AVG(sub.total_spend)
    FROM (
        SELECT o3.customer_id,
               SUM(oi3.quantity * oi3.unit_price * (1.0 - oi3.line_discount_pct / 100.0)) AS total_spend
        FROM orders o3
        INNER JOIN order_items oi3 ON o3.order_id = oi3.order_id
        WHERE o3.status IN ('Completed', 'Shipped')
        GROUP BY o3.customer_id
    ) sub
)
ORDER BY cust_spend.total_spend DESC
LIMIT 10;

-- -----------------------------------------------------------------------------
-- [QUERY Q7] Correlated Subquery: Top-Selling Product Within Each Category
-- -----------------------------------------------------------------------------
SELECT
    ps.category_name,
    ps.product_name,
    ps.units_sold,
    ROUND(ps.product_revenue, 2) AS product_revenue
FROM (
    SELECT
        cat.category_id,
        cat.category_name,
        p.product_id,
        p.product_name,
        SUM(oi.quantity) AS units_sold,
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)) AS product_revenue
    FROM order_items oi
    INNER JOIN orders o ON oi.order_id = o.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    INNER JOIN categories cat ON p.category_id = cat.category_id
    WHERE o.status IN ('Completed', 'Shipped')
    GROUP BY cat.category_id, cat.category_name, p.product_id, p.product_name
) ps
WHERE ps.product_revenue = (
    SELECT MAX(ps2.product_revenue)
    FROM (
        SELECT
            p2.category_id,
            p2.product_id,
            SUM(oi2.quantity * oi2.unit_price * (1.0 - oi2.line_discount_pct / 100.0)) AS product_revenue
        FROM order_items oi2
        INNER JOIN orders o2 ON oi2.order_id = o2.order_id
        INNER JOIN products p2 ON oi2.product_id = p2.product_id
        WHERE o2.status IN ('Completed', 'Shipped')
        GROUP BY p2.category_id, p2.product_id
    ) ps2
    WHERE ps2.category_id = ps.category_id
)
ORDER BY ps.product_revenue DESC;

-- -----------------------------------------------------------------------------
-- [QUERY Q8] Aggregates (SUM, AVG, COUNT) & ARPU + Monthly Revenue Trend
-- -----------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT c.customer_id) AS total_registered_users,
    COUNT(DISTINCT CASE WHEN o.status IN ('Completed', 'Shipped') THEN o.customer_id END) AS active_buyers,
    COUNT(DISTINCT CASE WHEN o.status IN ('Completed', 'Shipped') THEN o.order_id END) AS valid_orders,
    ROUND(SUM(CASE WHEN o.status IN ('Completed', 'Shipped')
        THEN oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) ELSE 0 END), 2) AS total_net_revenue,
    ROUND(
        SUM(CASE WHEN o.status IN ('Completed', 'Shipped')
            THEN oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) ELSE 0 END)
        / COUNT(DISTINCT CASE WHEN o.status IN ('Completed', 'Shipped') THEN o.order_id END),
        2
    ) AS avg_order_value_aov,
    ROUND(
        SUM(CASE WHEN o.status IN ('Completed', 'Shipped')
            THEN oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) ELSE 0 END)
        / COUNT(DISTINCT CASE WHEN o.status IN ('Completed', 'Shipped') THEN o.customer_id END),
        2
    ) AS arpu_active_buyers,
    ROUND(
        SUM(CASE WHEN o.status IN ('Completed', 'Shipped')
            THEN oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) ELSE 0 END)
        / COUNT(DISTINCT c.customer_id),
        2
    ) AS arpu_all_registered
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
LEFT JOIN order_items oi ON o.order_id = oi.order_id;

-- -----------------------------------------------------------------------------
-- [QUERY Q9] NULL Value Analysis & Monthly Seasonality (STRFTIME + COALESCE)
-- -----------------------------------------------------------------------------
SELECT
    STRFTIME('%Y-%m', o.order_date) AS order_month,
    COUNT(DISTINCT o.order_id) AS valid_orders,
    COUNT(DISTINCT CASE WHEN o.coupon_code IS NOT NULL THEN o.order_id END) AS coupon_orders,
    COUNT(DISTINCT CASE WHEN o.coupon_code IS NULL THEN o.order_id END) AS non_coupon_orders,
    ROUND(SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)), 2) AS monthly_revenue,
    ROUND(AVG(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0)), 2) AS avg_line_value
FROM orders o
INNER JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status IN ('Completed', 'Shipped')
GROUP BY STRFTIME('%Y-%m', o.order_date)
ORDER BY order_month ASC;

-- -----------------------------------------------------------------------------
-- [SETUP VIEWS] Create Reusable Analytical Views
-- -----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_category_performance;
DROP VIEW IF EXISTS vw_customer_ltv;
DROP VIEW IF EXISTS vw_order_line_details;

CREATE VIEW vw_order_line_details AS
SELECT
    o.order_id,
    o.order_date,
    STRFTIME('%Y-%m', o.order_date) AS order_month,
    o.status,
    o.payment_method,
    COALESCE(o.coupon_code, 'NONE') AS coupon_code,
    c.customer_id,
    c.full_name AS customer_name,
    c.country,
    c.segment,
    p.product_id,
    p.product_name,
    cat.category_name,
    oi.quantity,
    oi.unit_price,
    oi.line_discount_pct,
    ROUND(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0), 2) AS line_net_revenue,
    ROUND(oi.quantity * p.cost_price, 2) AS line_cogs,
    ROUND(oi.quantity * (oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) - p.cost_price), 2) AS line_gross_profit
FROM order_items oi
INNER JOIN orders o ON oi.order_id = o.order_id
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN products p ON oi.product_id = p.product_id
INNER JOIN categories cat ON p.category_id = cat.category_id;

CREATE VIEW vw_customer_ltv AS
SELECT
    c.customer_id,
    c.full_name,
    c.country,
    c.segment,
    COUNT(DISTINCT CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.order_id END) AS completed_orders,
    COALESCE(SUM(CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.line_net_revenue ELSE 0 END), 0.0) AS lifetime_revenue,
    COALESCE(SUM(CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.line_gross_profit ELSE 0 END), 0.0) AS lifetime_profit,
    MAX(d.order_date) AS last_order_date,
    CASE
        WHEN COALESCE(SUM(CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.line_net_revenue ELSE 0 END), 0) >= 3000 THEN 'Platinum'
        WHEN COALESCE(SUM(CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.line_net_revenue ELSE 0 END), 0) >= 1500 THEN 'Gold'
        WHEN COALESCE(SUM(CASE WHEN d.status IN ('Completed', 'Shipped') THEN d.line_net_revenue ELSE 0 END), 0) > 0 THEN 'Standard'
        ELSE 'Inactive'
    END AS ltv_tier
FROM customers c
LEFT JOIN vw_order_line_details d ON c.customer_id = d.customer_id
GROUP BY c.customer_id, c.full_name, c.country, c.segment;

CREATE VIEW vw_category_performance AS
SELECT
    category_name,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(quantity) AS total_units,
    ROUND(SUM(line_net_revenue), 2) AS net_revenue,
    ROUND(SUM(line_gross_profit), 2) AS gross_profit,
    ROUND(100.0 * SUM(line_gross_profit) / NULLIF(SUM(line_net_revenue), 0), 1) AS margin_pct
FROM vw_order_line_details
WHERE status IN ('Completed', 'Shipped')
GROUP BY category_name;

-- -----------------------------------------------------------------------------
-- [QUERY Q10] Querying Analytical Views: Segment & LTV Tier Summary
-- -----------------------------------------------------------------------------
SELECT
    ltv_tier,
    COUNT(*) AS customers_in_tier,
    SUM(completed_orders) AS total_orders,
    ROUND(SUM(lifetime_revenue), 2) AS tier_revenue,
    ROUND(AVG(lifetime_revenue), 2) AS avg_ltv_per_customer,
    ROUND(SUM(lifetime_profit), 2) AS tier_profit
FROM vw_customer_ltv
GROUP BY ltv_tier
ORDER BY tier_revenue DESC;

-- -----------------------------------------------------------------------------
-- [QUERY Q11] Querying Analytical Views: Country Performance from vw_order_line_details
-- -----------------------------------------------------------------------------
SELECT
    country,
    COUNT(DISTINCT customer_id) AS active_customers,
    COUNT(DISTINCT order_id) AS valid_orders,
    SUM(quantity) AS units_sold,
    ROUND(SUM(line_net_revenue), 2) AS net_revenue,
    ROUND(SUM(line_gross_profit), 2) AS gross_profit,
    ROUND(100.0 * SUM(line_gross_profit) / SUM(line_net_revenue), 1) AS margin_pct
FROM vw_order_line_details
WHERE status IN ('Completed', 'Shipped')
GROUP BY country
ORDER BY net_revenue DESC;

-- -----------------------------------------------------------------------------
-- [INDEX BENCHMARK TARGET] Query used to compare EXPLAIN QUERY PLAN before/after indexes
-- -----------------------------------------------------------------------------
-- [QUERY Q12] Indexed Lookup: Q4 2025 Completed Orders for Customer 4
SELECT
    o.order_id,
    o.order_date,
    o.status,
    oi.product_id,
    oi.quantity,
    ROUND(oi.quantity * oi.unit_price, 2) AS line_gross
FROM orders o
INNER JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.customer_id = 4
  AND o.status = 'Completed'
  AND o.order_date >= '2025-10-01'
ORDER BY o.order_date DESC;

-- -----------------------------------------------------------------------------
-- [SETUP INDEXES] Create Covering & Foreign-Key Indexes for Query Optimization
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_orders_customer_status_date
    ON orders (customer_id, status, order_date);

CREATE INDEX IF NOT EXISTS idx_orders_status_date
    ON orders (status, order_date);

CREATE INDEX IF NOT EXISTS idx_order_items_order_product
    ON order_items (order_id, product_id);

CREATE INDEX IF NOT EXISTS idx_products_category
    ON products (category_id);
