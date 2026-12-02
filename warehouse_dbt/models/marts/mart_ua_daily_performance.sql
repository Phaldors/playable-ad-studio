{{
    config(
        materialized='table',
        partition_by={"field": "event_date", "data_type": "date", "granularity": "day"} if target.type == 'bigquery' else none,
        cluster_by=["network_id", "module"] if target.type == 'bigquery' else none
    )
}}

select
    event_key,
    event_date,
    creative_id,
    game_name,
    module,
    visual_style,
    scene_theme,
    network_id,
    network_name,
    ad_format,
    impressions,
    clicks,
    installs,
    spend_usd,
    d7_revenue_usd,
    ctr_pct,
    cvr_pct,
    ipm,
    cpi_usd,
    d7_roas_pct,
    rolling_7d_impressions,
    rolling_7d_installs,
    rolling_7d_ipm,
    network_day_ipm_rank
from {{ ref('int_creative_daily_metrics') }}
