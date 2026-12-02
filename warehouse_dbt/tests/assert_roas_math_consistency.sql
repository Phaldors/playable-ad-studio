-- Verify creative scoreboard ROAS math stays consistent with lifetime revenue / spend.
select
    creative_id,
    spend_usd,
    d7_revenue_usd,
    d7_roas_pct
from {{ ref('mart_ua_creative_scoreboard') }}
where spend_usd > 0
  and abs(d7_roas_pct - round(100.0 * d7_revenue_usd / spend_usd, 1)) > 0.2
