with source as (
    select * from {{ ref('raw_fact_ad_events') }}
)

select
    {{ dbt.concat([
        "cast(event_date as " ~ dbt.type_string() ~ ")",
        "'|'",
        "cast(creative_id as " ~ dbt.type_string() ~ ")",
        "'|'",
        "cast(network_id as " ~ dbt.type_string() ~ ")"
    ]) }} as event_key,
    cast(event_date as date) as event_date,
    cast(creative_id as {{ dbt.type_string() }}) as creative_id,
    cast(network_id as {{ dbt.type_string() }}) as network_id,
    cast(impressions as {{ dbt.type_int() }}) as impressions,
    cast(clicks as {{ dbt.type_int() }}) as clicks,
    cast(installs as {{ dbt.type_int() }}) as installs,
    cast(spend_usd as {{ dbt.type_float() }}) as spend_usd,
    cast(d7_revenue_usd as {{ dbt.type_float() }}) as d7_revenue_usd
from source
