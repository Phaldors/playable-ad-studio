-- Any row with paid impressions must carry positive spend.
select
    event_key,
    impressions,
    spend_usd
from {{ ref('mart_ua_daily_performance') }}
where impressions > 0
  and spend_usd <= 0
