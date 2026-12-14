"""Execute SQL analysis queries against ecommerce.db and render crisp output screenshots."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "ecommerce.db"
SEED_SQL_PATH = ROOT_DIR / "sql" / "01_schema_and_seed.sql"
ANALYSIS_SQL_PATH = ROOT_DIR / "sql" / "02_analysis_queries.sql"
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"
RESULTS_JSON_PATH = REPORTS_DIR / "query_results.json"

FONT_MONO = Path(r"C:\Windows\Fonts\consola.ttf")
FONT_MONO_BOLD = Path(r"C:\Windows\Fonts\consolab.ttf")
FONT_UI = Path(r"C:\Windows\Fonts\segoeui.ttf")
FONT_UI_BOLD = Path(r"C:\Windows\Fonts\segoeuib.ttf")


def load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def parse_sql_blocks(sql_text: str) -> dict[str, dict[str, Any]]:
    """Parse labeled blocks from sql/02_analysis_queries.sql without duplicating SQL."""
    lines = sql_text.splitlines()
    blocks: dict[str, dict[str, Any]] = {}
    current_key: str | None = None
    current_title = ""
    buf: list[str] = []

    query_re = re.compile(r"^--\s*\[(QUERY\s+Q\d+)\]\s*(.+)$")
    setup_re = re.compile(r"^--\s*\[(SETUP\s+\w+)\]\s*(.+)$")

    def flush() -> None:
        if current_key is not None:
            sql_body = "\n".join(buf).strip()
            blocks[current_key] = {"title": current_title, "sql": sql_body}

    for line in lines:
        qm = query_re.match(line.strip())
        sm = setup_re.match(line.strip())
        if qm or sm:
            flush()
            m = qm or sm
            assert m is not None
            current_key = m.group(1).strip()
            current_title = m.group(2).strip()
            buf = []
        elif line.strip().startswith("-- ---") or line.strip().startswith("-- ==="):
            continue
        elif line.strip().startswith("-- [INDEX BENCHMARK"):
            continue
        else:
            if current_key is not None:
                buf.append(line)
    flush()
    return blocks


def format_cell(val: Any) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, float):
        if val.is_integer():
            return f"{int(val):,}"
        return f"{val:,.2f}"
    return str(val)


def format_ascii_table(columns: list[str], rows: list[tuple[Any, ...]]) -> list[str]:
    """Format SQL result rows into a clean box-bordered table."""
    str_rows = [[format_cell(v) for v in row] for row in rows]
    widths = [len(col) for col in columns]
    for r in str_rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(cell))

    def is_numeric_col(col_idx: int) -> bool:
        vals = [rows[r_idx][col_idx] for r_idx in range(len(rows)) if rows[r_idx][col_idx] is not None]
        return bool(vals) and all(isinstance(v, (int, float)) for v in vals)

    numeric_flags = [is_numeric_col(i) for i in range(len(columns))]

    def pad(text: str, w: int, right: bool) -> str:
        return text.rjust(w) if right else text.ljust(w)

    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header = "| " + " | ".join(pad(col, widths[i], False) for i, col in enumerate(columns)) + " |"
    out = [sep, header, sep]
    for r in str_rows:
        out.append("| " + " | ".join(pad(r[i], widths[i], numeric_flags[i]) for i in range(len(columns))) + " |")
    out.append(sep)
    out.append(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")
    return out


def execute_all() -> dict[str, Any]:
    """Reset DB cleanly from 01_schema_and_seed.sql and execute all analysis blocks."""
    seed_sql = SEED_SQL_PATH.read_text(encoding="utf-8")
    analysis_sql = ANALYSIS_SQL_PATH.read_text(encoding="utf-8")
    blocks = parse_sql_blocks(analysis_sql)

    if DB_PATH.exists():
        DB_PATH.unlink()

    results: dict[str, Any] = {}
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(seed_sql)
        cur = conn.cursor()

        # Execute Q1..Q9
        for q_num in range(1, 10):
            key = f"QUERY Q{q_num}"
            blk = blocks[key]
            cur.execute(blk["sql"])
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            results[key] = {
                "title": blk["title"],
                "sql": blk["sql"],
                "columns": cols,
                "rows": rows,
            }

        # Create Views
        conn.executescript(blocks["SETUP VIEWS"]["sql"])

        # Execute Q10, Q11
        for q_num in (10, 11):
            key = f"QUERY Q{q_num}"
            blk = blocks[key]
            cur.execute(blk["sql"])
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            results[key] = {
                "title": blk["title"],
                "sql": blk["sql"],
                "columns": cols,
                "rows": rows,
            }

        # Capture Q12 EXPLAIN QUERY PLAN BEFORE Indexes
        q12_blk = blocks["QUERY Q12"]
        cur.execute(f"EXPLAIN QUERY PLAN {q12_blk['sql']}")
        plan_before_cols = [d[0] for d in cur.description]
        plan_before_rows = cur.fetchall()

        cur.execute(q12_blk["sql"])
        q12_cols = [d[0] for d in cur.description]
        q12_rows = cur.fetchall()

        # Create Indexes
        conn.executescript(blocks["SETUP INDEXES"]["sql"])

        # Capture Q12 EXPLAIN QUERY PLAN AFTER Indexes
        cur.execute(f"EXPLAIN QUERY PLAN {q12_blk['sql']}")
        plan_after_cols = [d[0] for d in cur.description]
        plan_after_rows = cur.fetchall()

        results["QUERY Q12"] = {
            "title": q12_blk["title"],
            "sql": q12_blk["sql"],
            "columns": q12_cols,
            "rows": q12_rows,
            "indexes_sql": blocks["SETUP INDEXES"]["sql"],
            "plan_before": {"columns": plan_before_cols, "rows": plan_before_rows},
            "plan_after": {"columns": plan_after_cols, "rows": plan_after_rows},
        }
        conn.commit()

    return results


def render_screenshot(
    filename: str,
    banner_title: str,
    banner_subtitle: str,
    sections: list[dict[str, Any]],
) -> Path:
    """Render one crisp SQL + output screenshot PNG."""
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SCREENSHOTS_DIR / filename

    font_title = load_font(FONT_UI_BOLD, 24)
    font_sub = load_font(FONT_UI, 15)
    font_sec = load_font(FONT_UI_BOLD, 17)
    font_code = load_font(FONT_MONO, 14)
    font_table = load_font(FONT_MONO, 14)
    font_badge = load_font(FONT_MONO_BOLD, 13)

    # First measure width & height dynamically
    pad_x = 34
    pad_y = 26
    line_h_code = 21
    line_h_table = 21

    max_content_w = 1120
    prepared_sections = []
    for sec in sections:
        sql_lines = sec["sql"].strip().splitlines()
        table_lines = sec["table_lines"]
        extra_blocks = sec.get("extra_blocks", [])
        for ln in sql_lines + table_lines:
            max_content_w = max(max_content_w, len(ln) * 8 + 48)
        for eb in extra_blocks:
            for ln in eb["lines"]:
                max_content_w = max(max_content_w, len(ln) * 8 + 48)
        prepared_sections.append((sec, sql_lines, table_lines, extra_blocks))

    img_w = min(max(max_content_w + pad_x * 2, 1180), 1750)

    # Calculate total height
    header_h = 84
    total_h = header_h + pad_y
    for sec, sql_lines, table_lines, extra_blocks in prepared_sections:
        total_h += 36  # section title bar
        total_h += 14 + len(sql_lines) * line_h_code + 16  # SQL box
        total_h += 12
        if table_lines:
            total_h += 14 + len(table_lines) * line_h_table + 16  # output table box
            total_h += 14
        for eb in extra_blocks:
            total_h += 30 + 14 + len(eb["lines"]) * line_h_table + 16 + 12
        total_h += 18
    total_h += 24

    # Palette (clean dark-slate SQL Workbench aesthetic)
    bg_page = "#0F172A"
    bg_header = "#1E293B"
    border_col = "#334155"
    bg_sql = "#0B1120"
    bg_out = "#111827"
    accent_blue = "#38BDF8"
    accent_green = "#34D399"
    accent_amber = "#FBBF24"
    text_primary = "#F1F5F9"
    text_muted = "#94A3B8"
    text_code = "#E2E8F0"
    text_table = "#D1FAE5"

    img = Image.new("RGB", (img_w, total_h), bg_page)
    draw = ImageDraw.Draw(img)

    # Top header banner
    draw.rectangle([0, 0, img_w, header_h], fill=bg_header)
    draw.line([0, header_h, img_w, header_h], fill=accent_blue, width=3)
    draw.text((pad_x, 16), banner_title, font=font_title, fill=text_primary)
    draw.text((pad_x, 49), banner_subtitle, font=font_sub, fill=text_muted)

    # Engine pill on right
    pill_text = "SQLite 3.50.4  |  ecommerce.db"
    pill_bbox = draw.textbbox((0, 0), pill_text, font=font_badge)
    pw = pill_bbox[2] - pill_bbox[0] + 24
    ph = 28
    px = img_w - pad_x - pw
    py = 28
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=6, fill="#0F172A", outline=accent_blue, width=1)
    draw.text((px + 12, py + 6), pill_text, font=font_badge, fill=accent_blue)

    y = header_h + pad_y
    for sec, sql_lines, table_lines, extra_blocks in prepared_sections:
        # Section title
        draw.text((pad_x, y), sec["heading"], font=font_sec, fill=accent_blue)
        y += 32

        # SQL card
        sql_box_h = 14 + len(sql_lines) * line_h_code + 14
        draw.rounded_rectangle(
            [pad_x, y, img_w - pad_x, y + sql_box_h],
            radius=8,
            fill=bg_sql,
            outline=border_col,
            width=1,
        )
        cy = y + 12
        for ln in sql_lines:
            col = "#64748B" if ln.strip().startswith("--") else text_code
            draw.text((pad_x + 16, cy), ln, font=font_code, fill=col)
            cy += line_h_code
        y += sql_box_h + 12

        # Output table card
        if table_lines:
            out_box_h = 14 + len(table_lines) * line_h_table + 14
            draw.rounded_rectangle(
                [pad_x, y, img_w - pad_x, y + out_box_h],
                radius=8,
                fill=bg_out,
                outline="#1F2937",
                width=1,
            )
            ty = y + 12
            for idx, ln in enumerate(table_lines):
                if idx in (0, 2, len(table_lines) - 2):
                    col = "#475569"
                elif idx == 1:
                    col = accent_amber
                elif idx == len(table_lines) - 1:
                    col = text_muted
                else:
                    col = text_table
                draw.text((pad_x + 16, ty), ln, font=font_table, fill=col)
                ty += line_h_table
            y += out_box_h + 14

        # Extra blocks (e.g., EXPLAIN QUERY PLAN before/after)
        for eb in extra_blocks:
            draw.text((pad_x, y), eb["label"], font=font_sec, fill=eb.get("color", accent_green))
            y += 28
            eb_h = 14 + len(eb["lines"]) * line_h_table + 14
            draw.rounded_rectangle(
                [pad_x, y, img_w - pad_x, y + eb_h],
                radius=8,
                fill=bg_out,
                outline=eb.get("color", border_col),
                width=1,
            )
            ey = y + 12
            for idx, ln in enumerate(eb["lines"]):
                if idx in (0, 2, len(eb["lines"]) - 2):
                    col = "#475569"
                elif idx == 1:
                    col = accent_amber
                elif idx == len(eb["lines"]) - 1:
                    col = text_muted
                else:
                    col = eb.get("row_color", text_table)
                draw.text((pad_x + 16, ey), ln, font=font_table, fill=col)
                ey += line_h_table
            y += eb_h + 14

        y += 16

    img.save(out_path, format="PNG", dpi=(144, 144))
    return out_path


def main() -> None:
    results = execute_all()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_JSON_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")

    def make_sec(q_key: str) -> dict[str, Any]:
        item = results[q_key]
        return {
            "heading": f"{q_key.replace('QUERY ', '')} — {item['title']}",
            "sql": item["sql"],
            "table_lines": format_ascii_table(item["columns"], item["rows"]),
        }

    shots = [
        (
            "01_select_where_groupby_having.png",
            "Task 3: SQL Data Analysis — SELECT, WHERE, ORDER BY, GROUP BY, HAVING",
            "Queries Q1 & Q2 | High-value Q4 orders & payment method return analysis",
            [make_sec("QUERY Q1"), make_sec("QUERY Q2")],
        ),
        (
            "02_joins_inner_left_right.png",
            "Task 3: SQL Data Analysis — INNER JOIN, LEFT JOIN & RIGHT JOIN",
            "Queries Q3, Q4 & Q5 | Category profit, inactive customers, and unsold catalog stock",
            [make_sec("QUERY Q3"), make_sec("QUERY Q4"), make_sec("QUERY Q5")],
        ),
        (
            "03_subqueries_scalar_correlated.png",
            "Task 3: SQL Data Analysis — Scalar & Correlated Subqueries",
            "Queries Q6 & Q7 | Above-average buyers & top revenue product per category",
            [make_sec("QUERY Q6"), make_sec("QUERY Q7")],
        ),
        (
            "04_aggregates_arpu_null_monthly.png",
            "Task 3: SQL Data Analysis — Aggregate Functions, ARPU & NULL Handling",
            "Queries Q8 & Q9 | Revenue KPIs, Average Revenue Per User (ARPU), and monthly seasonality",
            [make_sec("QUERY Q8"), make_sec("QUERY Q9")],
        ),
        (
            "05_views_analysis.png",
            "Task 3: SQL Data Analysis — Analytical Views (CREATE VIEW)",
            "Queries Q10 & Q11 | Querying vw_customer_ltv & vw_order_line_details",
            [make_sec("QUERY Q10"), make_sec("QUERY Q11")],
        ),
    ]

    for fname, title, sub, secs in shots:
        p = render_screenshot(fname, title, sub, secs)
        print(f"Saved screenshot: {p}")

    # Screenshot 6: Index Optimization + EXPLAIN QUERY PLAN before/after
    q12 = results["QUERY Q12"]
    q12_sec = {
        "heading": f"Q12 — {q12['title']}",
        "sql": q12["sql"] + "\n\n" + q12["indexes_sql"],
        "table_lines": format_ascii_table(q12["columns"], q12["rows"]),
        "extra_blocks": [
            {
                "label": "BEFORE Indexes — EXPLAIN QUERY PLAN (Full Table SCAN on orders & order_items)",
                "lines": format_ascii_table(q12["plan_before"]["columns"], q12["plan_before"]["rows"]),
                "color": "#F87171",
                "row_color": "#FECACA",
            },
            {
                "label": "AFTER Indexes — EXPLAIN QUERY PLAN (Indexed SEARCH using idx_orders_customer_status_date & idx_order_items_order_product)",
                "lines": format_ascii_table(q12["plan_after"]["columns"], q12["plan_after"]["rows"]),
                "color": "#34D399",
                "row_color": "#A7F3D0",
            },
        ],
    }
    p6 = render_screenshot(
        "06_index_optimization_explain.png",
        "Task 3: SQL Data Analysis — Query Optimization with Indexes",
        "Query Q12 | EXPLAIN QUERY PLAN comparison before and after CREATE INDEX",
        [q12_sec],
    )
    print(f"Saved screenshot: {p6}")


if __name__ == "__main__":
    main()
