-- Area dimension. Grain: one row per case-insensitive service area label.
CREATE OR REPLACE TABLE dim_area AS
SELECT DISTINCT upper(trim(area)) AS area_key, upper(trim(area)) AS area_name
FROM source_tickets;
