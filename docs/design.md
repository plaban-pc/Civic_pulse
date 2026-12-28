# Proposed ticket validation rules

Pending client review. Each file is a snapshot. A transaction replaces that file's
tickets and rejects and appends a run log. Duplicate detection is per file only.
CSV record numbers start at 2 after the header. Use source_file and source_row
to locate the untouched original in the private archive. Keep that archive immutable.
No customer fields are projected. A malformed width keeps only its pointer and reason
to prevent displaced private fields from leaking. An unreadable file or invalid
header aborts the load. The original archive remains the source of truth.

First failure wins, in order:

1. invalid_width for a different field count, then missing_id for a blank ticket ID.
2. invalid_created or invalid_closed for unparseable times. Day-first 24-hour,
   day-first two-digit year with AM/PM and ISO local timestamps are accepted.
   nonpositive_duration means closure at or before creation.
3. missing_area or missing_issue for blanks.
4. out_of_scope for installation or billing, test_ticket for TEST.
5. unknown_issue, unknown_area, unknown_state or unknown_channel for values
   outside the proposed lists in load_week2.py. Case is ignored for checks only.
   Observed area and issue variants are retained without merging distinct names.
6. state_date_conflict if CLOSED or RESOLVED lacks a close time or an open or
   waiting ticket has one. The resolution policy needs client confirmation.
7. duplicate_id for later occurrences of an otherwise valid ticket within a file.

Blank plans are allowed. Accepted dates are typed. Rejected projected fields keep
their original text. No customer-level repeat matching is attempted here.
