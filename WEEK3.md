# Week 3 reporting tables

Use Python 3.11+ and install DuckDB with pip install duckdb==2.0.1.
Run python -m unittest test_tables for a self-contained synthetic example.
The tests create temporary data and check both input paths, a quiet day,
month boundaries, same-day closure, duplicate detection and rollback.

Run one of these commands from the repository root:

    python build_tables.py reporting.duckdb --parquet accepted.parquet
    python build_tables.py week2.duckdb

The second command reads the tickets table produced by the Week 2 loader.
For a separate database, export that table first in a private location with
COPY tickets TO 'accepted.parquet' (FORMAT PARQUET).
Use only accepted records with unique IDs, typed timestamps and the columns
selected in sql/fact_tickets.sql. Keep databases and inputs out of Git.

## Decisions and limits

The build transaction replaces five reporting tables. Area and category
keys ignore whitespace at the edges and case. Spelling variants remain separate
pending approval. The calendar includes late closures beyond the input months.
Daily rows include quiet days for every observed area and category combination.
Pending counts start at zero before the first input event. Prior history is unknown.
A closure means a recorded close timestamp, including resolved rows with a time.
No customer waiting intervals or outage adjustments are inferred.

Check totals with SELECT sum(opened_count), sum(closed_count) FROM daily_tickets.
Sum pending_eod across groups for a single date only. Do not sum it over dates.
