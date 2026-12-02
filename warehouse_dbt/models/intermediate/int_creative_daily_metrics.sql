with events as (
    select * from {{ ref('stg_ad_events') }}
),

creatives as (
    select * from {{ ref('stg_creatives') }}
),

networks as (
    select * from {{ ref('stg_networks') }}
),

joined as (
    select
        e.event_key,
        e.event_date,
        e.creative_id,
        c.run_id,
        c.variant_id,
        c.game_name,
        c.module,
        c.visual_style,
        c.scene_theme,
        c.hook_copy,
        c.passed_qa_gates,
        e.network_id,
        n.network_name,
        n.ad_format,
        e.impressions,
        e.clicks,
        e.installs,
        e.spend_usd,
        e.d7_revenue_usd,
        round(100.0 * e.clicks / nullif(e.impressions, 0), 2) as ctr_pct,
        round(100.0 * e.installs / nullif(e.clicks, 0), 2) as cvr_pct,
        round(1000.0 * e.installs / nullif(e.impressions, 0), 2) as ipm,
        round(e.spend_usd / nullif(e.installs, 0), 2) as cpi_usd,
        round(100.0 * e.d7_revenue_usd / nullif(e.spend_usd, 0), 1) as d7_roas_pct
    from events e
    inner join creatives c on c.creative_id = e.creative_id
    inner join networks n on n.network_id = e.network_id
),

with_windows as (
    select
        *,
        sum(impressions) over (
            partition by creative_id, network_id
            order by event_date
            rows between 6 preceding and current row
        ) as rolling_7d_impressions,
        sum(installs) over (
            partition by creative_id, network_id
            order by event_date
            rows between 6 preceding and current row
        ) as rolling_7d_installs,
        dense_rank() over (
            partition by network_id, event_date
            order by ipm desc, d7_roas_pct desc
        ) as network_day_ipm_rank
    from joined
)

select
    *,
    round(1000.0 * rolling_7d_installs / nullif(rolling_7d_impressions, 0), 2) as rolling_7d_ipm
from with_windows
