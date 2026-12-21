-- Category dimension. Grain: one row per case-insensitive issue label.
-- Keep different spellings separate until the client approves aliases.
CREATE OR REPLACE TABLE dim_category AS
SELECT DISTINCT upper(trim(issue)) AS category_key, upper(trim(issue)) AS category_name
FROM source_tickets;
