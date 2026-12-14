# Task 3: SQL for Data Analysis — Ecommerce SQL Database

## Objective
Extract, aggregate, join, and optimize relational e-commerce data (`Ecommerce_SQL_Database`) using SQLite SQL queries, reusable analytical views, and targeted indexes.

## Tools Used (Zero-Cost Open Stack)
- **SQLite 3.50.4** (via Python 3.14 built-in `sqlite3`) — supports `INNER`, `LEFT`, and `RIGHT` joins, subqueries, views, and `EXPLAIN QUERY PLAN`
- **Pillow (`PIL`)** — renders crisp high-DPI SQL + output table screenshots
- **`unittest`** — automated test suite verifying schema integrity, query outputs, views, and index plans

## Database Schema (`Ecommerce_SQL_Database`)
Built in [`sql/01_schema_and_seed.sql`](sql/01_schema_and_seed.sql) and materialized in [`data/ecommerce.db`](data/ecommerce.db) with CSV exports in [`data/csv/`](data/csv/):

| Table | Rows | Key Columns |
| --- | --- | --- |
| `categories` | 6 | `category_id`, `category_name`, `department`, `target_margin_pct` |
| `products` | 26 | `product_id`, `product_name`, `category_id`, `unit_price`, `cost_price`, `stock_qty`, `is_active` |
| `customers` | 30 | `customer_id`, `full_name`, `email` (nullable), `city`, `country`, `segment`, `signup_date`, `referral_code` (nullable) |
| `orders` | 140 | `order_id`, `customer_id`, `order_date`, `status`, `shipping_cost`, `discount_amount`, `payment_method`, `coupon_code` (nullable) |
| `order_items` | 287 | `order_item_id`, `order_id`, `product_id`, `quantity`, `unit_price`, `line_discount_pct` |

## SQL Coverage & Output Screenshots
All analytical SQL queries live in [`sql/02_analysis_queries.sql`](sql/02_analysis_queries.sql) and are captured with live query outputs in [`reports/screenshots/`](reports/screenshots/):

| Concept Covered | Queries | Output Screenshot |
| --- | --- | --- |
| **a. `SELECT`, `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`** | `Q1`, `Q2` | [`01_select_where_groupby_having.png`](reports/screenshots/01_select_where_groupby_having.png) |
| **b. `JOINS` (`INNER`, `LEFT`, `RIGHT`)** | `Q3`, `Q4`, `Q5` | [`02_joins_inner_left_right.png`](reports/screenshots/02_joins_inner_left_right.png) |
| **c. Subqueries (Scalar & Correlated)** | `Q6`, `Q7` | [`03_subqueries_scalar_correlated.png`](reports/screenshots/03_subqueries_scalar_correlated.png) |
| **d. Aggregates (`SUM`, `AVG`, `COUNT`), ARPU & `NULL` Handling** | `Q8`, `Q9` | [`04_aggregates_arpu_null_monthly.png`](reports/screenshots/04_aggregates_arpu_null_monthly.png) |
| **e. Analytical Views (`CREATE VIEW`)** | `Q10`, `Q11` | [`05_views_analysis.png`](reports/screenshots/05_views_analysis.png) |
| **f. Query Optimization with Indexes (`CREATE INDEX` + `EXPLAIN QUERY PLAN`)** | `Q12` | [`06_index_optimization_explain.png`](reports/screenshots/06_index_optimization_explain.png) |

![Index Optimization EXPLAIN QUERY PLAN](reports/screenshots/06_index_optimization_explain.png)

## Key Analytical Findings
1. **Top-Line KPIs & ARPU (`Q8`):** Across **118 valid orders** (`Completed` / `Shipped`) from **26 active buyers** (out of **30 registered users**), net revenue reached **\$62,787.65** with an Average Order Value (AOV) of **\$532.10**, **\$2,414.91** ARPU per active buyer, and **\$2,092.92** ARPU across all registered users.
2. **Category Mix vs. Margins (`Q3`):** **Electronics** leads revenue at **\$21,361.55** (`30.9%` margin), followed by **Office Gear** (**\$13,001.00**, `37.9%` margin). **Apparel & Accessories** delivers the highest realized margin at **50.4%** (**\$2,288.95** profit on **\$4,543.95** sales).
3. **Retention & Catalog Gaps via `LEFT` / `RIGHT` Joins (`Q4`, `Q5`):**
   - `LEFT JOIN` identifies **3 zero-order signups** (`Neha Joshi`, `Oliver Wright`, and `Zara Ali`, whose missing email is flagged via `COALESCE`).
   - `RIGHT JOIN` flags **2 unsold SKUs** (`Smart Body Composition Scale` — Inactive, 60 units in stock; `Solar Camping Lantern Pro` — Active, 45 units in stock).
4. **Pareto LTV Concentration (`Q10`):** Via `vw_customer_ltv`, the **8 Platinum customers** generate **\$36,146.25** (**57.6%** of total revenue).
5. **PayPal Return Anomaly (`Q2`):** Orders paid via **PayPal** show a **42.9%** return rate (9 of 21 orders), compared to **10.4%** for **Credit Card** (7 of 67).
6. **Index Optimization Impact (`Q12`):** Adding composite index `idx_orders_customer_status_date (customer_id, status, order_date)` and `idx_order_items_order_product (order_id, product_id)` transforms the execution plan from `SCAN oi` + `USE TEMP B-TREE FOR ORDER BY` into `SEARCH o USING COVERING INDEX idx_orders_customer_status_date` + `SEARCH oi USING INDEX idx_order_items_order_product`.

## Project Structure
```text
task3-sql-data-analysis/
├── data/
│   ├── csv/                                 # Raw table CSV exports
│   │   ├── categories.csv
│   │   ├── customers.csv
│   │   ├── order_items.csv
│   │   ├── orders.csv
│   │   └── products.csv
│   └── ecommerce.db                         # Populated SQLite database (with views & indexes)
├── reports/
│   ├── query_results.json                   # Machine-readable query results & EXPLAIN plans
│   └── screenshots/                         # Crisp PNG screenshots of SQL queries & outputs
├── sql/
│   ├── 01_schema_and_seed.sql               # DDL + deterministic seed INSERTs
│   └── 02_analysis_queries.sql              # All analysis queries, views & indexes
├── src/
│   ├── build_database.py                    # Generates seed SQL, CSVs, and ecommerce.db
│   └── run_queries_and_capture.py           # Runs SQL & renders output screenshots
├── tests/
│   └── test_sql_analysis.py                 # Automated unittest verification suite
├── INTERVIEW_QUESTIONS.md                   # Answers to Task 3 SQL interview questions
├── requirements.txt
└── README.md
```

## How to Reproduce
```powershell
# 1. Rebuild the SQLite database and CSV dataset
python src/build_database.py

# 2. Execute all SQL analysis queries and regenerate output screenshots
python src/run_queries_and_capture.py

# 3. Run automated verification tests
python -m unittest discover -s tests -v
```

## Interview Preparation
See [`INTERVIEW_QUESTIONS.md`](INTERVIEW_QUESTIONS.md) for concise, structured answers to all 7 Task 3 SQL interview questions.
