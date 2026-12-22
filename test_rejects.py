import tempfile
import unittest
import zipfile
from pathlib import Path

import duckdb
from load_week2 import MONTH, load


class RejectTest(unittest.TestCase):
    def test_reasons_and_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            db = str(Path(tmp) / "test.db")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr(MONTH, """TICKET_ID,CREATED,CLOSED,ISSUE,AREA,STATE,VIA,PLAN,PHONE
A,,,LINK DOWN,KALOOR,OPEN,APP,,private
B,01-11-2025 01:00,,LINK DOWN,KALOOR,OPEN,APP,,private
C,02-11-2025 02:00,01-11-2025 02:00,LINK DOWN,KALOOR,CLOSED,APP,,private
D,short
E,01-11-2025 01:00,,TEST,KALOOR,OPEN,APP,,private
B,01-11-2025 01:00,,LINK DOWN,KALOOR,OPEN,APP,,private
""")
            load(path, db)
            with duckdb.connect(db) as c:
                rows = c.execute("""SELECT source_row, reason_code FROM rejects
                    WHERE source_file=? ORDER BY source_row""", [MONTH]).fetchall()
                self.assertEqual(rows, [(2, "invalid_created"), (4, "nonpositive_duration"),
                                        (5, "invalid_width"), (6, "test_ticket"), (7, "duplicate_id")])
                self.assertEqual(c.execute("SELECT CREATED FROM rejects WHERE source_row=2").fetchone(), ("",))
                self.assertEqual(c.execute("SELECT source_row FROM tickets").fetchall(), [(3,)])
                self.assertEqual(c.execute("SELECT rows_read,rows_loaded,rows_set_aside FROM week2_run_log").fetchall(), [(6, 1, 5)])
                self.assertNotIn("private", str(c.execute("SELECT * FROM rejects").fetchall()))
