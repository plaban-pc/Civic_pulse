"""Rebuild Tarang tickets from the original archive, publishing only checked output."""
import argparse
import csv
import io
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import duckdb

from build_tables import TABLES, build
from load_week2 import FIELDS, load

ROOT = Path(__file__).resolve().parent
MONTHS = [f"TB_tickets_{year}_{month:02}.csv"
          for year, months in [(2025, (11, 12)), (2026, range(1, 11))]
          for month in months]
PRIVATE = {"CUST_NAME", "PHONE", "CUST_ID"}
CONTACT = re.compile(r"(?<!\d)\d(?:[ .()-]?\d){9}(?!\d)|[\w.+-]+@[\w.-]+\.\w+")
COLUMN = re.compile(r"(?i)^(?:(?:cust|customer|subscriber)[_ ]?)?"
                    r"(?:name|address|phone|mobile|email|telephone|phone_number)$|^(?:cust|customer)_?id$")


def inspect_archive(path):
    """Reject schema drift and misplaced identifiers before writing any rows."""
    names, ids = set(), set()
    with ZipFile(path) as archive:
        for month in MONTHS:
            if archive.namelist().count(month) != 1:
                raise ValueError("Expected exactly one copy of each monthly file")
            with archive.open(month) as stream:
                reader = csv.DictReader(io.TextIOWrapper(stream, "utf-8-sig", newline=""), strict=True)
                fields = reader.fieldnames or []
                if len(set(fields)) != len(fields) or set(fields) != PRIVATE.union(FIELDS):
                    raise ValueError("Unexpected monthly schema")
                for row in reader:
                    if None in row or None in row.values():
                        raise ValueError("Cannot audit a shifted record")
                    names.add(row["CUST_NAME"].strip().casefold())
                    ids.add(row["CUST_ID"].strip().casefold())
    names.discard("")
    ids.discard("")
    # Match exact names even inside free text. Never log matched values.
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)") if names else None
    private = pattern, ids
    # Scan projected fields before even the temporary database is created.
    with ZipFile(path) as archive:
        for month in MONTHS:
            with archive.open(month) as stream:
                reader = csv.DictReader(io.TextIOWrapper(stream, "utf-8-sig", newline=""), strict=True)
                check_text("\n".join(row[k] for row in reader for k in FIELDS), private)
    return private


def check_text(text, private):
    names, ids = private
    folded = text.casefold()
    without_dates = re.sub(r"\b(?:\d{4}-\d\d-\d\d|\d\d-\d\d-\d{4})[ T](?=\d\d:)", "", text)
    if (CONTACT.search(without_dates) or (names and names.search(folded))
            or not ids.isdisjoint(re.findall(r"[a-z0-9-]+", folded))):
        raise ValueError("Possible personal data detected. Output withheld.")


def check_repo(private):
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    for entry in files.decode().split("\0"):
        if entry:
            path = ROOT / entry
            if path.suffix.lower() in {".zip", ".csv", ".parquet", ".db", ".duckdb"}:
                raise ValueError("Unexpected data artifact in repository")
            check_text(entry, private)
            check_text(path.read_text(encoding="utf-8"), private)


def audit(db, private):
    expected = {"tickets", "rejects", "week2_run_log", *TABLES}
    if {t for t, in db.execute("SHOW TABLES").fetchall()} != expected:
        raise ValueError("Unexpected table inventory")
    for table in sorted(expected):
        result = db.execute(f"SELECT * FROM {table}")
        if any(COLUMN.fullmatch(col[0]) for col in result.description):
            raise ValueError("Personal field in output")
        while rows := result.fetchmany(2048):
            check_text("\n".join(v for row in rows for v in row if isinstance(v, str)), private)
    totals = db.execute("""
        SELECT count(DISTINCT source_file), count(*), sum(rows_read),
               sum(rows_loaded), sum(rows_set_aside),
               (SELECT count(*) FROM tickets), (SELECT count(*) FROM rejects),
               (SELECT count(*) FROM fact_tickets)
        FROM week2_run_log
    """).fetchone()
    months, runs, read, loaded, rejected, tickets, rejects, facts = totals
    if (months != len(MONTHS) or runs != months or read != loaded + rejected
            or tickets != loaded or facts != loaded or rejects != rejected):
        raise ValueError("Run log does not reconcile")
    return read, loaded, rejected


def rebuild(archive, output):
    archive, output = Path(archive).resolve(), Path(output).resolve()
    if output.suffix != ".duckdb" or output == archive or Path(str(output) + ".wal").exists():
        raise ValueError("Choose a closed .duckdb destination without a pending WAL")
    private = inspect_archive(archive)
    check_repo(private)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "stage.duckdb"
        for month in MONTHS:
            load(archive, str(stage), month)
        build(stage)
        with duckdb.connect(str(stage), read_only=True) as db:
            counts = audit(db, private)
        stage.replace(output)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print("Checked | read %d | loaded %d | set aside %d" % rebuild(args.archive, args.output))
    except Exception:
        # Parser and SQL errors can include input values.
        raise SystemExit("Rebuild failed. Check archive, Git checkout, privacy and output access.") from None
