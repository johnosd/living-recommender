-- Painel municipal equivalente ao formato largo de uma base final.
-- Requer as views Gold/dim_municipality do notebook validar_gold.ipynb.
-- Parâmetro ?: tipologia (ALL, T0, T1, T2, T3, T4+).
-- Posições calculadas somente por aluguel; não são Ranking_Geral/Ranking_Regional multicritério.
WITH parametros AS (
    SELECT ?::VARCHAR AS tipologia
), perfil_selecionado AS (
    SELECT i.*
    FROM gold_municipality_indicator i CROSS JOIN parametros p
    WHERE (i.criterion_id = 'custo_aluguel_mediana' AND i.variant = p.tipologia)
       OR (i.criterion_id = 'custo_aluguel_m2' AND i.variant = 'ALL')
       OR (i.criterion_id NOT IN ('custo_aluguel_mediana', 'custo_aluguel_m2') AND i.variant = '')
), valores AS (
    SELECT dico,
        max(value) FILTER (WHERE criterion_id = 'clima_dias_calor_pct') AS clima_dias_calor_pct,
        max(value) FILTER (WHERE criterion_id = 'clima_dias_chuva_pct') AS clima_dias_chuva_pct,
        max(value) FILTER (WHERE criterion_id = 'clima_dias_extremos_pct') AS clima_dias_extremos_pct,
        max(value) FILTER (WHERE criterion_id = 'clima_dias_frio_pct') AS clima_dias_frio_pct,
        max(value) FILTER (WHERE criterion_id = 'clima_dias_neve_pct') AS clima_dias_neve_pct,
        max(value) FILTER (WHERE criterion_id = 'clima_precipitacao_anual') AS clima_precipitacao_anual,
        max(value) FILTER (WHERE criterion_id = 'clima_sol_horas_dia') AS clima_sol_horas_dia,
        max(value) FILTER (WHERE criterion_id = 'clima_tci_anual') AS clima_tci_anual,
        max(value) FILTER (WHERE criterion_id = 'clima_temp_max_anual') AS clima_temp_max_anual,
        max(value) FILTER (WHERE criterion_id = 'clima_temp_max_verao') AS clima_temp_max_verao,
        max(value) FILTER (WHERE criterion_id = 'clima_temp_media_anual') AS clima_temp_media_anual,
        max(value) FILTER (WHERE criterion_id = 'clima_temp_min_anual') AS clima_temp_min_anual,
        max(value) FILTER (WHERE criterion_id = 'clima_temp_min_inverno') AS clima_temp_min_inverno,
        max(value) FILTER (WHERE criterion_id = 'comunidade_brasileira_pct') AS comunidade_brasileira_pct,
        max(value) FILTER (WHERE criterion_id = 'comunidade_estrangeira_pct') AS comunidade_estrangeira_pct,
        max(value) FILTER (WHERE criterion_id = 'cultura_cinemas_10k') AS cultura_cinemas_10k,
        max(value) FILTER (WHERE criterion_id = 'cultura_espetaculos_10k') AS cultura_espetaculos_10k,
        max(value) FILTER (WHERE criterion_id = 'custo_aluguel_m2') AS custo_aluguel_m2,
        max(value) FILTER (WHERE criterion_id = 'custo_aluguel_mediana') AS custo_aluguel_mediana,
        max(value) FILTER (WHERE criterion_id = 'custo_renda_ine_m2') AS custo_renda_ine_m2,
        max(value) FILTER (WHERE criterion_id = 'distancia_aeroporto_carro_km') AS distancia_aeroporto_carro_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_aeroporto_carro_min') AS distancia_aeroporto_carro_min,
        max(value) FILTER (WHERE criterion_id = 'distancia_aeroporto_km') AS distancia_aeroporto_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_lisboa_carro_km') AS distancia_lisboa_carro_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_lisboa_carro_min') AS distancia_lisboa_carro_min,
        max(value) FILTER (WHERE criterion_id = 'distancia_lisboa_km') AS distancia_lisboa_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_porto_carro_km') AS distancia_porto_carro_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_porto_carro_min') AS distancia_porto_carro_min,
        max(value) FILTER (WHERE criterion_id = 'distancia_porto_km') AS distancia_porto_km,
        max(value) FILTER (WHERE criterion_id = 'distancia_sede_distrito_km') AS distancia_sede_distrito_km,
        max(value) FILTER (WHERE criterion_id = 'economia_agencias_bancarias_10k') AS economia_agencias_bancarias_10k,
        max(value) FILTER (WHERE criterion_id = 'economia_poder_compra') AS economia_poder_compra,
        max(value) FILTER (WHERE criterion_id = 'educacao_ensino_superior') AS educacao_ensino_superior,
        max(value) FILTER (WHERE criterion_id = 'educacao_escolas_1000_jovens') AS educacao_escolas_1000_jovens,
        max(value) FILTER (WHERE criterion_id = 'emprego_desemprego_100') AS emprego_desemprego_100,
        max(value) FILTER (WHERE criterion_id = 'emprego_ganho_medio_mensal') AS emprego_ganho_medio_mensal,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_a_pct') AS emprego_setor_a_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_b_pct') AS emprego_setor_b_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_c_pct') AS emprego_setor_c_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_d_pct') AS emprego_setor_d_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_e_pct') AS emprego_setor_e_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_f_pct') AS emprego_setor_f_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_g_pct') AS emprego_setor_g_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_h_pct') AS emprego_setor_h_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_i_pct') AS emprego_setor_i_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_j_pct') AS emprego_setor_j_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_l_pct') AS emprego_setor_l_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_m_pct') AS emprego_setor_m_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_n_pct') AS emprego_setor_n_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_p_pct') AS emprego_setor_p_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_q_pct') AS emprego_setor_q_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_r_pct') AS emprego_setor_r_pct,
        max(value) FILTER (WHERE criterion_id = 'emprego_setor_s_pct') AS emprego_setor_s_pct,
        max(value) FILTER (WHERE criterion_id = 'mercado_fogos_concluidos_1000') AS mercado_fogos_concluidos_1000,
        max(value) FILTER (WHERE criterion_id = 'populacao_densidade') AS populacao_densidade,
        max(value) FILTER (WHERE criterion_id = 'populacao_pct_25_39') AS populacao_pct_25_39,
        max(value) FILTER (WHERE criterion_id = 'populacao_pct_65_mais') AS populacao_pct_65_mais,
        max(value) FILTER (WHERE criterion_id = 'populacao_residentes') AS populacao_residentes,
        max(value) FILTER (WHERE criterion_id = 'saude_farmacias_10k') AS saude_farmacias_10k,
        max(value) FILTER (WHERE criterion_id = 'saude_hospitais') AS saude_hospitais,
        max(value) FILTER (WHERE criterion_id = 'seguranca_crimes_pessoas_1000') AS seguranca_crimes_pessoas_1000,
        max(value) FILTER (WHERE criterion_id = 'seguranca_taxa_criminalidade') AS seguranca_taxa_criminalidade,
        count(*) AS indicadores_no_perfil,
        count(value) AS indicadores_com_valor,
        count(*) FILTER (WHERE origin = 'herdado') AS indicadores_herdados,
        max(period) FILTER (WHERE criterion_id = 'custo_aluguel_mediana') AS aluguel_periodo,
        max(origin) FILTER (WHERE criterion_id = 'custo_aluguel_mediana') AS aluguel_origem,
        max(origin_level) FILTER (WHERE criterion_id = 'custo_aluguel_mediana') AS aluguel_nivel_origem,
        max(missing_reason) FILTER (WHERE criterion_id = 'custo_aluguel_mediana') AS aluguel_motivo_ausencia,
        max(origin_level) FILTER (WHERE criterion_id = 'custo_aluguel_m2') AS aluguel_m2_nivel_origem
    FROM perfil_selecionado
    GROUP BY dico
), painel AS (
    SELECT m.dico, m.official_name AS municipio, m.district_or_island AS distrito_ou_ilha,
           m.autonomous_region AS regiao_autonoma, r.source_region AS regiao_fonte_idealista,
           p.tipologia AS aluguel_tipologia,
           v.* EXCLUDE (dico),
           r.n_eligible AS aluguel_n_elegiveis_proprios,
           r.rent_median AS aluguel_mediana_propria,
           r.rent_p25 AS aluguel_p25_proprio, r.rent_p75 AS aluguel_p75_proprio,
           r.sample_status AS aluguel_amostra_propria,
           CASE v.aluguel_nivel_origem
               WHEN 'municipio' THEN r.n_eligible
               WHEN 'distrito' THEN d.n_eligible
               WHEN 'regiao' THEN g.n_eligible
           END AS aluguel_n_elegiveis_origem,
           CASE v.aluguel_nivel_origem
               WHEN 'municipio' THEN m.official_name
               WHEN 'distrito' THEN r.district_or_island
               WHEN 'regiao' THEN r.source_region
           END AS aluguel_territorio_origem,
           'ALL' AS aluguel_m2_tipologia,
           r.snapshot_month AS snapshot_aluguel
    FROM dim_municipality m
    CROSS JOIN parametros p
    LEFT JOIN valores v ON v.dico = m.dico
    LEFT JOIN gold_rent_by_municipality_typology r ON r.dico = m.dico AND r.typology = p.tipologia
    LEFT JOIN gold_rent_by_district_typology d ON d.district_or_island = r.district_or_island
                                             AND d.typology = p.tipologia
    LEFT JOIN gold_rent_by_region_typology g ON g.source_region = r.source_region AND g.typology = p.tipologia
)
SELECT
    CASE WHEN custo_aluguel_mediana IS NOT NULL
         THEN dense_rank() OVER (ORDER BY custo_aluguel_mediana ASC NULLS LAST)
    END AS posicao_aluguel_nacional,
    CASE WHEN custo_aluguel_mediana IS NOT NULL AND regiao_fonte_idealista IS NOT NULL
         THEN dense_rank() OVER (PARTITION BY regiao_fonte_idealista ORDER BY custo_aluguel_mediana ASC NULLS LAST)
    END AS posicao_aluguel_regiao_fonte,
    *
FROM painel
ORDER BY custo_aluguel_mediana ASC NULLS LAST, municipio, dico;
