# Week 4 verification | Tarang Broadband

**28 December 2026.** The local rebuild and data checks passed. Dashboard
verification is pending. No dashboard source or live URL was supplied in
the team checkout, project submission or team chat.

## Repeat the check

Use a Git checkout, Python 3.11+ and a virtual environment. Install once
with `python -m pip install -r requirements-week4.txt`. Tested on Windows
with Python 3.14. Keep the original client ZIP outside this checkout.
From the repository root, run this single command with your own paths.

    python rebuild.py ../TB_tickets_Nov25_Oct26.zip ../civic.duckdb

Use a dedicated output path. Close the destination before starting.
Success replaces it, including its run log. A failed check leaves the
previous database in place. The script uses the Week 2 loader and Week 3
SQL directly. It selects the twelve monthly exports from November 2025
through October 2026, excluding the separate targets lookup.
Run `python -m unittest discover -v` for synthetic tests.

## Evidence

- Rebuilt from an absent database, removed the disposable output and ran
  again. Both builds produced the same data across eight tables, excluding
  run timestamps and elapsed milliseconds. Each of 12 log entries balanced.
- 34,760 rows read = 28,854 tickets + 5,906 rejects. The fact table has
  28,854 rows. Dimensions have 18 areas, 11 categories and 373 dates.
  Daily activity has 72,735 rows. These counts reflect the current Week 2
  validation rules, including rejected area and issue variants.
- BRD Annexure A.3 protects names and phone numbers. Searches for CUST_NAME,
  PHONE, CUST_ID, address, mobile and email found field labels in the
  checks, synthetic fixtures and this note. PHONE also denotes the call
  channel in the loader. No client contact values were found in the
  checkout, rebuild logs or eight output tables, including rejects.
- The check compares text against source names and customer IDs, looks for
  phone and email patterns, and rejects personal columns. It covers Git
  tracked and non-ignored text files, projected inputs and the new database.
  Keep raw files outside the project. Never publish databases or raw rows.
  Pattern checks cannot detect every spelling change or identify text in images.

## Before release

Inspect the deployed dashboard, including hover details, filtered tables
and downloads, plus final report and screenshots. Record the URL and
result here before marking the task complete. Rerun after any merge that
changes the loader or reporting tables.
