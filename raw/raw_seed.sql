CREATE SCHEMA raw;
CREATE SCHEMA reporting;

-- One rain reading per day, as received.
CREATE TABLE raw.weather_daily (obs_date text, prcp text);

INSERT INTO raw.weather_daily VALUES
 ('2026-03-01', '4.0'), ('2026-03-02', '1.8'), ('2026-03-03', '2.5');

-- The TRUSTED table the dashboard reads. Only publish.py writes to it.
CREATE TABLE reporting.daily_rain (obs_date date, rain_mm numeric(5,1));
INSERT INTO reporting.daily_rain VALUES
 ('2026-03-01', 4.0), ('2026-03-02', 1.8), ('2026-03-03', 2.5);

-- One row per report: when it was last published and how many rows it had.
CREATE TABLE reporting.publish_status (report text PRIMARY KEY, published_at timestamptz, row_count integer);
INSERT INTO reporting.publish_status VALUES ('daily_rain', '2026-03-04 06:00:00+00', 3);
