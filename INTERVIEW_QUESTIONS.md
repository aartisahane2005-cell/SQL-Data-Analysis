# Task 3 — SQL for Data Analysis: Interview Questions & Answers

### 1. What is the difference between `WHERE` and `HAVING`?
- **`WHERE`** filters **individual rows before** grouping or aggregation takes place. It cannot reference aggregate functions like `SUM()` or `COUNT()`.
- **`HAVING`** filters **grouped rows after** `GROUP BY` and aggregate calculations are computed.
- **Example from this project (`Q1`):** `WHERE o.status IN ('Completed', 'Shipped')` removes cancelled/returned orders first, while `HAVING order_net_total >= 500` filters aggregated order totals afterward.

---

### 2. What are the different types of joins?
- **`INNER JOIN`:** Returns only rows with matching keys in both tables (e.g., `Q3` linking `order_items`, `orders`, `products`, and `categories`).
- **`LEFT JOIN` (`LEFT OUTER JOIN`):** Returns all rows from the left table and matching rows from the right table, filling `NULL` where no match exists (e.g., `Q4` finding customers with zero orders).
- **`RIGHT JOIN` (`RIGHT OUTER JOIN`):** Returns all rows from the right table and matching rows from the left table, filling `NULL` for unmatched left rows (e.g., `Q5` finding unsold catalog products in `products`).
- **`FULL OUTER JOIN`:** Returns all rows from both tables, matching where possible and filling `NULL` on either side when unmatched.
- **`CROSS JOIN`:** Produces the Cartesian product of two tables (every row of A paired with every row of B).
- **`SELF JOIN`:** Joins a table to itself (e.g., employee–manager hierarchies or comparing orders from the same customer).

---

### 3. How do you calculate Average Revenue Per User (ARPU) in SQL?
Divide total valid revenue by the distinct user count, carefully choosing between **active buyers** vs. **all registered users** (`Q8`):
```sql
SELECT
    ROUND(
        SUM(oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0))
        / NULLIF(COUNT(DISTINCT o.customer_id), 0),
        2
    ) AS arpu_active_buyers,
    ROUND(
        SUM(CASE WHEN o.status IN ('Completed', 'Shipped')
            THEN oi.quantity * oi.unit_price * (1.0 - oi.line_discount_pct / 100.0) ELSE 0 END)
        / NULLIF(COUNT(DISTINCT c.customer_id), 0),
        2
    ) AS arpu_all_registered
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
LEFT JOIN order_items oi ON o.order_id = oi.order_id;
```
Using `NULLIF(..., 0)` prevents division-by-zero errors on empty subsets.

---

### 4. What are subqueries?
A **subquery** (inner/nested query) is a `SELECT` statement embedded inside another SQL query (`SELECT`, `FROM`, `WHERE`, or `HAVING`):
- **Scalar subquery:** Returns a single value used for comparison (e.g., `Q6` comparing each buyer's spend against the overall average buyer spend).
- **Derived table (inline view):** A subquery in the `FROM` clause treated as a temporary table.
- **Correlated subquery:** References columns from the outer query and executes per outer candidate group/row (e.g., `Q7` finding the highest-revenue product within each `category_id`).
- **Multi-row subquery (`IN` / `EXISTS`):** Checks membership or existence against a set of rows.

---

### 5. How do you optimize a SQL query?
1. **Create targeted indexes** on `WHERE` filter columns, `JOIN` foreign keys, and `ORDER BY` sort keys (e.g., `Q12`: `CREATE INDEX idx_orders_customer_status_date ON orders (customer_id, status, order_date)` converts a full table `SCAN` + `USE TEMP B-TREE FOR ORDER BY` into `SEARCH USING COVERING INDEX`).
2. **Inspect execution plans** using `EXPLAIN QUERY PLAN` (SQLite) or `EXPLAIN ANALYZE` (PostgreSQL/MySQL) to spot full table scans and temp sorts.
3. **Filter early with `WHERE` before `GROUP BY`**, avoid `SELECT *` in production queries, and keep predicates **sargable** (avoid wrapping indexed columns in functions like `YEAR(order_date) = 2025`; prefer range filters like `order_date >= '2025-01-01'`).
4. **Use `EXISTS` instead of `IN`** for large correlated checks and materialize heavy repeated aggregations into summary tables or indexed views when appropriate.

---

### 6. What is a view in SQL?
A **view** is a saved, virtual table defined by a named `SELECT` query (`CREATE VIEW vw_name AS ...`).
- It stores **no duplicate row data** (unless materialized); each query against the view runs the underlying `SELECT` against live base tables.
- **Benefits:** Encapsulates complex multi-table joins and KPI formulas (e.g., `vw_order_line_details`, `vw_customer_ltv`, `vw_category_performance`), ensures metric consistency across analysts, and restricts column/row exposure for security.

---

### 7. How would you handle `NULL` values in SQL?
- **Filtering:** Use `IS NULL` / `IS NOT NULL` (never `= NULL`, because `NULL = NULL` evaluates to `UNKNOWN`).
- **Substituting defaults:** Use `COALESCE(col, fallback)` (ANSI standard) or `IFNULL()` to replace missing values in reports (e.g., `Q4`: `COALESCE(c.email, 'MISSING_EMAIL')`, `COALESCE(MAX(o.order_date), 'Never Ordered')`).
- **Safe arithmetic & division:** Use `NULLIF(denominator, 0)` so zero denominators yield `NULL` instead of runtime division-by-zero errors.
- **Aggregation awareness:** Aggregate functions (`SUM`, `AVG`, `COUNT(col)`) ignore `NULL`s automatically, whereas `COUNT(*)` counts all rows including `NULL`s (`Q9` contrasts `coupon_code IS NOT NULL` vs `IS NULL`).
