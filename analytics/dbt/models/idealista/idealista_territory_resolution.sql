{{ config(materialized='external', format='parquet', location=env_var('IDEALISTA_BUILD_DIR', '.data/ci-idealista') ~ '/lake/silver/idealista_territory_resolution/data.parquet') }}

select *
from read_parquet('{{ env_var('IDEALISTA_PREPARED_DIR', '.data/ci-idealista/prepared') }}/territory_resolution.parquet')
