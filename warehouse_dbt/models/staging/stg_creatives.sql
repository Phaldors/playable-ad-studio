with source as (
    select * from {{ ref('raw_dim_creatives') }}
)

select
    cast(creative_id as {{ dbt.type_string() }}) as creative_id,
    cast(run_id as {{ dbt.type_string() }}) as run_id,
    cast(variant_id as {{ dbt.type_string() }}) as variant_id,
    cast(game_name as {{ dbt.type_string() }}) as game_name,
    cast(module as {{ dbt.type_string() }}) as module,
    cast(style as {{ dbt.type_string() }}) as visual_style,
    cast(scene as {{ dbt.type_string() }}) as scene_theme,
    cast(hook as {{ dbt.type_string() }}) as hook_copy,
    case when cast(ok as {{ dbt.type_int() }}) = 1 then true else false end as passed_qa_gates
from source
