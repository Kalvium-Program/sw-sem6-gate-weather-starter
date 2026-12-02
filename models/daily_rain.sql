-- Candidate: tonight's version of the report. Nobody reads it until it is published.
select obs_date::date        as obs_date,
       prcp::numeric(5,1)    as rain_mm
from {{ source('raw', 'weather_daily') }}
