-- Funnel monotonicity & non-negativity guard:
-- Every ad event row must satisfy 0 <= installs <= clicks <= impressions and non-negative revenue/spend.
select
    event_key,
    impressions,
    clicks,
    installs,
    spend_usd,
    d7_revenue_usd
from {{ ref('stg_ad_events') }}
where impressions < 0
   or clicks < 0
   or installs < 0
   or spend_usd < 0
   or d7_revenue_usd < 0
   or clicks > impressions
   or installs > clicks
