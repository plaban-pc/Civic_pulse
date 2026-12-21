-- Daily activity. Grain: one calendar day per observed area/category pair.
-- Openings and closures use their own event dates, including across months.
CREATE OR REPLACE TABLE daily_tickets AS
WITH events AS (
    SELECT opened_date AS date_key, area_key, category_key, 1 AS opened, 0 AS closed
    FROM fact_tickets
    UNION ALL
    SELECT closed_date, area_key, category_key, 0, 1
    FROM fact_tickets WHERE closed_date IS NOT NULL
), totals AS (
    SELECT date_key, area_key, category_key, sum(opened)::BIGINT AS opened_count,
           sum(closed)::BIGINT AS closed_count
    FROM events GROUP BY 1,2,3
), grid AS (
    SELECT date_key, area_key, category_key FROM dim_calendar
    CROSS JOIN (SELECT DISTINCT area_key, category_key FROM fact_tickets)
)
SELECT date_key, area_key, category_key,
       coalesce(opened_count, 0) AS opened_count,
       coalesce(closed_count, 0) AS closed_count,
       sum(coalesce(opened_count, 0) - coalesce(closed_count, 0))
           OVER (PARTITION BY area_key, category_key ORDER BY date_key
                 ROWS UNBOUNDED PRECEDING)::BIGINT AS pending_eod
FROM grid LEFT JOIN totals USING (date_key, area_key, category_key);
