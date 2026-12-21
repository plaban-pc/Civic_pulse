import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb
from build_tables import build, TABLES


class TestReporting(unittest.TestCase):
    def test_calendar_and_rebuild(self):
        with TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "fixture.db")
            with duckdb.connect(db) as c:
                c.execute("""CREATE TABLE tickets AS
                    SELECT ticket_id, created, closed, area, issue, 'APP' via,
                           'HOME' plan, 'sample.csv' source_file, row_number() over () source_row,
                           CASE WHEN closed IS NULL THEN 'OPEN' ELSE 'CLOSED' END state
                    FROM (VALUES
                    ('A',TIMESTAMP '2026-01-31 22:00',TIMESTAMP '2026-02-02 10:00','East','Link'),
                    ('B',TIMESTAMP '2026-01-31 23:00',NULL,'EAST','LINK'),
                    ('C',TIMESTAMP '2026-02-02 01:00',TIMESTAMP '2026-02-02 04:00','West','Speed')
                    ) src(ticket_id,created,closed,area,issue)""")
                c.execute("COPY tickets TO ? (FORMAT PARQUET)", [str(Path(tmp)/"test.parquet")])
            self.assertEqual(build(db), (3, 2, 1))
            self.assertEqual(build(db, Path(tmp)/"test.parquet"), (3, 2, 1))
            with duckdb.connect(db) as c:
                self.assertEqual([c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES], [2,2,3,3,6])
                self.assertEqual(c.execute("""SELECT opened_count,closed_count,pending_eod
                    FROM daily_tickets WHERE area_key='EAST' ORDER BY date_key""").fetchall(),
                    [(2,0,2),(0,0,2),(0,1,1)])
                c.execute("INSERT INTO tickets SELECT * FROM tickets LIMIT 1")
            with self.assertRaises(ValueError):
                build(db)
            with duckdb.connect(db) as c:
                self.assertEqual(c.execute("SELECT count(*) FROM fact_tickets").fetchone()[0], 3)
