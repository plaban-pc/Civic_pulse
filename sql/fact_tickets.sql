-- Ticket fact. Grain: one accepted ticket per unique ticket ID.
-- Retain the recorded close timestamp without inferring waiting intervals.
CREATE OR REPLACE TABLE fact_tickets AS
SELECT ticket_id, created AS opened_at, closed AS closed_at,
       created::DATE AS opened_date, closed::DATE AS closed_date,
       upper(trim(issue)) AS category_key, upper(trim(area)) AS area_key,
       upper(trim(state)) AS ticket_state, via AS channel, plan AS service_plan,
       source_file, source_row
FROM source_tickets;
ALTER TABLE fact_tickets ADD PRIMARY KEY (ticket_id);
