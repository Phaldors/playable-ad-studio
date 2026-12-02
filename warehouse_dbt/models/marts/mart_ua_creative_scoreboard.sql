{{
    config(
        materialized='table',
        cluster_by=["module", "promotion_status"] if target.type == 'bigquery' else none
    )
}}

with creative_totals as (
    select
        creative_id,
        run_id,
        variant_id,
        game_name,
        module,
        visual_style,
        scene_theme,
        hook_copy,
        passed_qa_gates,
        count(distinct event_date) as active_days,
        count(distinct network_id) as active_networks,
        sum(impressions) as impressions,
        sum(clicks) as clicks,
        sum(installs) as installs,
        round(sum(spend_usd), 2) as spend_usd,
        round(sum(d7_revenue_usd), 2) as d7_revenue_usd
    from {{ ref('int_creative_daily_metrics') }}
    group by
        creative_id,
        run_id,
        variant_id,
        game_name,
        module,
        visual_style,
        scene_theme,
        hook_copy,
        passed_qa_gates
),

with_kpis as (
    select
        *,
        round(100.0 * clicks / nullif(impressions, 0), 2) as ctr_pct,
        round(1000.0 * installs / nullif(impressions, 0), 2) as ipm,
        round(spend_usd / nullif(installs, 0), 2) as cpi_usd,
        round(100.0 * d7_revenue_usd / nullif(spend_usd, 0), 1) as d7_roas_pct,
        1000.0 * sum(installs) over (partition by module)
            / nullif(sum(impressions) over (partition by module), 0) as module_baseline_ipm
    from creative_totals
),

ranked as (
    select
        *,
        round(100.0 * (ipm - module_baseline_ipm) / nullif(module_baseline_ipm, 0), 2) as ipm_lift_vs_module_pct,
        dense_rank() over (
            partition by module
            order by ipm desc, d7_roas_pct desc
        ) as module_ipm_rank
    from with_kpis
)

select
    creative_id,
    run_id,
    variant_id,
    game_name,
    module,
    visual_style,
    scene_theme,
    hook_copy,
    passed_qa_gates,
    active_days,
    active_networks,
    impressions,
    clicks,
    installs,
    spend_usd,
    d7_revenue_usd,
    ctr_pct,
    ipm,
    cpi_usd,
    d7_roas_pct,
    round(module_baseline_ipm, 2) as module_baseline_ipm,
    ipm_lift_vs_module_pct,
    module_ipm_rank,
    case
        when module_ipm_rank = 1 and impressions >= 20000 and ipm_lift_vs_module_pct > 0 then 'promote_to_rag'
        when ipm_lift_vs_module_pct >= -5.0 then 'keep_testing'
        else 'pause_candidate'
    end as promotion_status
from ranked
