-- The source fixes tonight's delivery: one clean row for 4 March.
DELETE FROM raw.weather_daily WHERE obs_date = '2026-03-04';
INSERT INTO raw.weather_daily VALUES ('2026-03-04', '0.6');
