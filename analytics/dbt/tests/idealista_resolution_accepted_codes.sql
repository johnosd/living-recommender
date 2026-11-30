{{ config(tags=['idealista']) }}

select r.*
from {{ ref('idealista_territory_resolution') }} r
left join {{ source('caop_silver', 'dim_municipality') }} m
  on r.field = 'municipality' and r.accepted_code = m.dico
left join {{ source('caop_silver', 'dim_parish') }} p
  on r.field = 'parish' and r.accepted_code = p.dicofre
where
  (r.accepted_code is not null and r.status not in ('declared_valid', 'recovered_validated'))
  or (r.status in ('declared_valid', 'recovered_validated') and r.accepted_code is null)
  or (r.field = 'municipality' and r.accepted_code is not null and m.dico is null)
  or (r.field = 'parish' and r.accepted_code is not null and p.dicofre is null)
