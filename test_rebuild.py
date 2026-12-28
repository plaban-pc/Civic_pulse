"""Synthetic inputs only. No client files needed."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import duckdb

from rebuild import COLUMN, MONTHS, rebuild


PERSON = "Demo" + "Person"
KEY = "Demo" + "Key"


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "sample.zip"
        self.output = Path(folder.name) / "sample.duckdb"

    def fixture(self, plan="HOME", months=MONTHS):
        with ZipFile(self.source, "w") as z:
            for n, month in enumerate(months):
                z.writestr(month, "TICKET_ID,CREATED,CLOSED,ISSUE,AREA,STATE,VIA,PLAN,"
                           "CUST_NAME,PHONE,CUST_ID\n"
                           f"T{n},01-11-2025 01:00,,LINK DOWN,KALOOR,OPEN,APP,HOME,"
                           f"{PERSON},masked,{KEY}\n"
                           f"R{n},,,TEST,KALOOR,OPEN,APP,{plan},{PERSON},masked,{KEY}\n")

    def test_clean_build_and_failure_preserves_previous_file(self):
        self.fixture()
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            self.assertEqual(rebuild(self.source, self.output), (24, 12, 12))
        self.assertNotIn(PERSON, log.getvalue())
        with duckdb.connect(str(self.output), read_only=True) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM fact_tickets").fetchone(), (12,))
        original = self.output.read_bytes()
        for value in (PERSON, KEY, "8" * 10):
            with self.subTest(value=value):
                self.fixture(value)
                with self.assertRaisesRegex(ValueError, "personal data"):
                    rebuild(self.source, self.output)
                self.assertEqual(original, self.output.read_bytes())

    def test_incomplete_archive(self):
        self.fixture(months=MONTHS[:-1])
        with self.assertRaisesRegex(ValueError, "monthly file"):
            rebuild(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_private_columns(self):
        for field in ("CUST_NAME", "PHONE", "CUST_ID", "customer_address", "email"):
            self.assertTrue(COLUMN.fullmatch(field))
        self.assertFalse(COLUMN.fullmatch("area_name"))
