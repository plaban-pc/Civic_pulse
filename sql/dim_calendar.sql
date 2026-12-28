-- Calendar dimension. Grain: one row per day from first opening to last event.
CREATE OR REPLACE TABLE dim_calendar AS
WITH bounds AS (
    SELECT min(created)::DATE AS first_day,
           greatest(max(created), max(closed))::DATE AS last_day
    FROM source_tickets
)
SELECT d::DATE AS date_key, date_trunc('month', d)::DATE AS month_start,
       isodow(d) AS iso_weekday
FROM bounds, LATERAL generate_series(first_day, last_day, INTERVAL 1 DAY) AS dates(d);
