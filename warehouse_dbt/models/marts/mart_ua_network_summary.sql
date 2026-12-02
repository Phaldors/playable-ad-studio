{{
    config(
        materialized='table'
    )
}}

with network_totals as (
    select
        network_id,
        network_name,
        ad_format,
        count(distinct creative_id) as active_creatives,
        sum(impressions) as impressions,
        sum(clicks) as clicks,
        sum(installs) as installs,
        round(sum(spend_usd), 2) as spend_usd,
        round(sum(d7_revenue_usd), 2) as d7_revenue_usd
    from {{ ref('int_creative_daily_metrics') }}
    group by network_id, network_name, ad_format
)

select
    network_id,
    network_name,
    ad_format,
    active_creatives,
    impressions,
    clicks,
    installs,
    spend_usd,
    d7_revenue_usd,
    round(100.0 * clicks / nullif(impressions, 0), 2) as ctr_pct,
    round(1000.0 * installs / nullif(impressions, 0), 2) as ipm,
    round(spend_usd / nullif(installs, 0), 2) as cpi_usd,
    round(100.0 * d7_revenue_usd / nullif(spend_usd, 0), 1) as d7_roas_pct,
    round(100.0 * spend_usd / nullif(sum(spend_usd) over (), 0), 1) as share_of_spend_pct
from network_totals
order by ipm desc
