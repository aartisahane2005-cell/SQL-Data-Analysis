"""Automated verification tests for Task 3 SQL Data Analysis deliverables."""

from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "ecommerce.db"
CSV_DIR = ROOT_DIR / "data" / "csv"
RESULTS_JSON_PATH = ROOT_DIR / "reports" / "query_results.json"
SCREENSHOTS_DIR = ROOT_DIR / "reports" / "screenshots"


class TestEcommerceSqlAnalysis(unittest.TestCase):
    """Verify database schema, query outputs, views, indexes, and screenshots."""

    def test_database_tables_and_row_counts(self) -> None:
        self.assertTrue(DB_PATH.exists(), "data/ecommerce.db must exist")
        expected_counts = {
            "categories": 6,
            "products": 26,
            "customers": 30,
            "orders": 140,
            "order_items": 287,
        }
        with sqlite3.connect(DB_PATH) as conn:
            for table, expected in expected_counts.items():
                count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                self.assertEqual(count, expected, f"Unexpected row count in {table}")
                self.assertTrue((CSV_DIR / f"{table}.csv").exists(), f"Missing CSV export for {table}")

    def test_views_and_indexes_exist(self) -> None:
        with sqlite3.connect(DB_PATH) as conn:
            views = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='view'"
                ).fetchall()
            }
            self.assertEqual(
                views,
                {"vw_order_line_details", "vw_customer_ltv", "vw_category_performance"},
            )

            indexes = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
                ).fetchall()
            }
            self.assertEqual(
                indexes,
                {
                    "idx_orders_customer_status_date",
                    "idx_orders_status_date",
                    "idx_order_items_order_product",
                    "idx_products_category",
                },
            )

    def test_query_results_and_explain_plan_improvement(self) -> None:
        self.assertTrue(RESULTS_JSON_PATH.exists(), "reports/query_results.json must exist")
        data = json.loads(RESULTS_JSON_PATH.read_text(encoding="utf-8"))

        for q_num in range(1, 13):
            key = f"QUERY Q{q_num}"
            self.assertIn(key, data)
            self.assertGreater(len(data[key]["rows"]), 0, f"{key} returned no rows")

        # Verify Q4 (LEFT JOIN) finds the 3 zero-order customers
        self.assertEqual(len(data["QUERY Q4"]["rows"]), 3)
        # Verify Q5 (RIGHT JOIN) finds the 2 unsold products
        self.assertEqual(len(data["QUERY Q5"]["rows"]), 2)
        # Verify Q8 KPIs
        q8_row = data["QUERY Q8"]["rows"][0]
        self.assertEqual(q8_row[0], 30)
        self.assertEqual(q8_row[1], 26)
        self.assertEqual(q8_row[2], 118)
        self.assertAlmostEqual(q8_row[3], 62787.65, places=2)

        # Verify Q12 EXPLAIN QUERY PLAN switched from SCAN to COVERING INDEX
        before_details = " ".join(r[3] for r in data["QUERY Q12"]["plan_before"]["rows"])
        after_details = " ".join(r[3] for r in data["QUERY Q12"]["plan_after"]["rows"])
        self.assertIn("SCAN oi", before_details)
        self.assertIn("COVERING INDEX idx_orders_customer_status_date", after_details)
        self.assertNotIn("USE TEMP B-TREE", after_details)

    def test_screenshots_generated(self) -> None:
        expected_pngs = [
            "01_select_where_groupby_having.png",
            "02_joins_inner_left_right.png",
            "03_subqueries_scalar_correlated.png",
            "04_aggregates_arpu_null_monthly.png",
            "05_views_analysis.png",
            "06_index_optimization_explain.png",
        ]
        for fname in expected_pngs:
            p = SCREENSHOTS_DIR / fname
            self.assertTrue(p.exists(), f"Missing screenshot: {fname}")
            self.assertGreater(p.stat().st_size, 20_000, f"Screenshot too small: {fname}")


if __name__ == "__main__":
    unittest.main()
