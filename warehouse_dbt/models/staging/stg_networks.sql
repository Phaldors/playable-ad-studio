with source as (
    select * from {{ ref('raw_dim_networks') }}
)

select
    cast(network_id as {{ dbt.type_string() }}) as network_id,
    cast(name as {{ dbt.type_string() }}) as network_name,
    cast(format as {{ dbt.type_string() }}) as ad_format,
    cast(base_cpm_usd as {{ dbt.type_float() }}) as base_cpm_usd
from source
