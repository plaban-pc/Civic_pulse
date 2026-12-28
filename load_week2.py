"""Load the first Tarang monthly export from its original ZIP."""
import csv
import sys
import time
import zipfile
import duckdb
import pandas as pd

MONTH = "TB_tickets_2025_11.csv"

def parse_dates(values):
    result = pd.to_datetime(values, format="%d-%m-%Y %H:%M", errors="coerce")
    for fmt in ("%d/%m/%y %I:%M %p", "%Y-%m-%dT%H:%M:%S"):
        result = result.fillna(pd.to_datetime(values, format=fmt, errors="coerce"))
    return result

FIELDS = "TICKET_ID CREATED CLOSED ISSUE AREA STATE VIA PLAN".split()
AREAS = set("KALOOR|EDAPPALLY|THRISSUR ROUND|KAKKANAD|GURUVAYUR|KAYAMKULAM|ALAPPUZHA TOWN|ALUVA|TRIPUNITHURA|CHERTHALA|VYTTILA|PALARIVATTOM|FORT KOCHI|OLLUR|EDAPALLY|KKD|ALWAYE|KAKKANAD EAST".split("|"))
ISSUES = set("NO INTERNET|FREQUENT DISCONNECTION|ONT FAULT|WIFI ISSUE|SLOW SPEED|SPEED ISSUE|LOS / LINK DOWN|NO CONNECTIVITY|INTERNET DOWN|LOW SPEED|LINK DOWN".split("|"))

def load(path, database, source=MONTH):
    started = time.monotonic()
    records = []
    with zipfile.ZipFile(path) as archive, archive.open(source) as stream:
        import io
        reader = csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig", newline=""), strict=True)
        header = next(reader)
        if len(set(header)) != len(header) or not set(FIELDS).issubset(header):
            raise ValueError("Invalid or ambiguous CSV header")
        for row in reader:
            # Never project shifted columns from malformed records.
            bad = len(row) != len(header)
            values = {} if bad else dict(zip(header, row))
            records.append([values.get(k, "") for k in FIELDS] + [bad])
    raw = pd.DataFrame(records, columns=FIELDS + ["bad_width"]).astype(
        {k: "string" for k in FIELDS})
    bad_width = raw.pop("bad_width")
    raw["source_row"] = raw.index + 2
    raw["source_file"] = source
    issue = raw.ISSUE.str.upper()
    state = raw.STATE.str.upper()
    opened, closed = map(parse_dates, (raw.CREATED, raw.CLOSED))
    reason = pd.Series("", index=raw.index)
    for condition, code in [
        (bad_width, "invalid_width"),
        (raw.TICKET_ID.str.strip().eq(""), "missing_id"),
        (opened.isna(), "invalid_created"),
        (raw.CLOSED.ne("") & closed.isna(), "invalid_closed"),
        (closed <= opened, "nonpositive_duration"),
        (raw.AREA.str.strip().eq(""), "missing_area"),
        (raw.ISSUE.str.strip().eq(""), "missing_issue"),
        (issue.isin(["INSTALLATION", "BILLING"]), "out_of_scope"),
        (issue.eq("TEST"), "test_ticket"),
        (~issue.isin(ISSUES), "unknown_issue"),
        (~raw.AREA.str.upper().isin(AREAS), "unknown_area"),
        (~state.isin(["OPEN", "AWAITING CUSTOMER", "CLOSED", "RESOLVED"]), "unknown_state"),
        (~raw.VIA.str.upper().isin(["APP", "PHONE", "WHATSAPP"]), "unknown_channel"),
        (state.isin(["CLOSED", "RESOLVED"]) != closed.notna(), "state_date_conflict")]:
        reason.loc[condition & reason.eq("")] = code
    valid = raw.loc[reason.eq("")]
    reason.loc[valid.index[valid.TICKET_ID.duplicated()]] = "duplicate_id"
    rejected = raw.loc[reason.ne("")].assign(reason_code=reason)
    accepted = raw.loc[reason.eq("")].assign(CREATED=opened, CLOSED=closed)
    with duckdb.connect(database) as db:
        db.execute("BEGIN")
        for name, frame in [("tickets", accepted), ("rejects", rejected)]:
            db.register("incoming", frame)
            db.execute(f"CREATE TABLE IF NOT EXISTS {name} AS SELECT * FROM incoming LIMIT 0")
            db.execute(f"DELETE FROM {name} WHERE source_file = ?", [source])
            db.execute(f"INSERT INTO {name} BY NAME SELECT * FROM incoming")
        db.execute("""CREATE TABLE IF NOT EXISTS week2_run_log(
            run_at TIMESTAMPTZ, source_file VARCHAR, rows_read BIGINT,
            rows_loaded BIGINT, rows_set_aside BIGINT,
            CHECK(rows_read = rows_loaded + rows_set_aside))""")
        db.execute("ALTER TABLE week2_run_log ADD COLUMN IF NOT EXISTS elapsed_ms BIGINT")
        counts = db.execute("""INSERT INTO week2_run_log SELECT now(), ?, ?,
            (SELECT count(*) FROM tickets WHERE source_file=?),
            (SELECT count(*) FROM rejects WHERE source_file=?), ?
            RETURNING rows_read, rows_loaded, rows_set_aside""",
            [source, len(raw), source, source, round((time.monotonic()-started)*1000)]).fetchone()
        db.execute("COMMIT")
        print(source, "read %d | loaded %d | set aside %d" % counts)

if __name__ == "__main__":
    load(*sys.argv[1:]) if len(sys.argv) > 2 else load(sys.argv[1], "week2.duckdb")
