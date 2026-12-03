\echo '== Trusted report (what the dashboard shows) =='
SELECT obs_date, rain_mm FROM reporting.daily_rain ORDER BY obs_date;
\echo '== Publish status =='
SELECT report, to_char(published_at AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI') AS published_at_utc, row_count FROM reporting.publish_status;
