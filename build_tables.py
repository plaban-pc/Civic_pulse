"""Build the reporting tables from accepted tickets or a Parquet snapshot."""
import argparse
from pathlib import Path
import duckdb

TABLES = ("dim_category", "dim_area", "dim_calendar", "fact_tickets", "daily_tickets")


def build(db, parquet=None):
    with duckdb.connect(str(db)) as c:
        c.execute("BEGIN")
        try:
            if parquet:
                c.execute("CREATE TEMP TABLE source_tickets AS SELECT * FROM read_parquet(?)", [str(parquet)])
            else:
                c.execute("CREATE TEMP VIEW source_tickets AS SELECT * FROM tickets")
            if c.execute("SELECT count(*) <> count(DISTINCT ticket_id) FROM source_tickets").fetchone()[0]:
                raise ValueError("Ticket IDs must be unique and non-null")
            for name in TABLES:
                sql = Path(__file__).parent / "sql" / (name + ".sql")
                c.execute(sql.read_text(encoding="utf8"))
            check = c.execute("""
                SELECT count(*), count(closed_at), count(*) - count(closed_at)
                FROM fact_tickets
            """).fetchone()
            actual = c.execute("""
                SELECT sum(opened_count), sum(closed_count),
                       sum(pending_eod) FILTER (WHERE date_key=(SELECT max(date_key) FROM dim_calendar))
                FROM daily_tickets
            """).fetchone()
            invalid = c.execute("""
                SELECT count(*) FROM fact_tickets f
                LEFT JOIN dim_area a USING(area_key)
                LEFT JOIN dim_category k USING(category_key)
                LEFT JOIN dim_calendar d ON f.opened_date=d.date_key
                WHERE a.area_name IS NULL OR k.category_name IS NULL OR d.date_key IS NULL
                   OR f.closed_at <= f.opened_at
            """).fetchone()[0]
            if invalid or not check[0] or actual != check:
                raise ValueError("Check accepted ticket dates, keys and daily totals")

        except Exception:
            c.execute("ROLLBACK")
            raise
        c.execute("COMMIT")
        return check


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("--parquet")
    args = parser.parse_args()
    print("Opened, closed, pending:", build(args.database, args.parquet))
