# Week 2 load and reject checks

Install dependencies once with python -m pip install -r requirements-week2.txt.
Use a fresh database for this revision. The old November-only tables are historical snapshots.

    python load_week2.py TB_tickets_Nov25_Oct26.zip
    python load_week2.py TB_tickets_Nov25_Oct26.zip week2.duckdb TB_tickets_2025_12.csv
    python -m unittest test_rejects

The first command defaults to November. The second loads December into the same database.
Keep private archives and databases outside Git. See docs/design.md for proposed rules.

November check after scope filtering: 2552 read = 2119 loaded + 433 set aside.
The earlier 180 count preceded scope, test and zero-duration checks.
Breakdown by first reason: 254 out of scope, 98 missing area, 45 duplicate ID,
27 nonpositive duration and 9 test tickets. Scope exclusions are not data errors.

    SELECT source_file, source_row, reason_code FROM rejects
    WHERE source_file='TB_tickets_2025_11.csv' AND source_row=68;
    -- expected missing_area
    SELECT source_file, reason_code, count(*) FROM rejects GROUP BY 1,2;
    SELECT *, rows_read=rows_loaded+rows_set_aside AS balanced FROM week2_run_log;
