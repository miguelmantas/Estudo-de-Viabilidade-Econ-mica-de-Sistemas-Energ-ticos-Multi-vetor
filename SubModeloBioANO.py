# -*- coding: utf-8 -*-
"""
Created on Tue Jul 29 16:24:01 2025

@author: migue
"""

# -*- coding: utf-8 -*-
"""
Script adaptado para o submodelo de biometano ao longo de todos os meses do ano.
"""

import pandas as pd
import os

# === PARÂMETROS DO SISTEMA === (inalterados)

# Técnicos
potencia_eletrolise = 10  # MW
horas_operacao_max = 5
eficiencia_eletrolise = 0.60
energia_eletrolise_por_kg_h2_bruta = 50  # kWh/kg
energia_eletrolise_por_kg_h2 = energia_eletrolise_por_kg_h2_bruta / eficiencia_eletrolise
h2_por_m3_co2 = 4.0
eficiencia_metanacao = 0.85
eficiencia_purificacao = 0.98
eficiencia_digestao = 0.85
eficiencia_armazenamento = 0.96
eficiencia_chp_total = 0.70
energia_compressao_m3 = 0.3  # kWh/m3

# Digestão
capacidade_dia_substrato = 70000  # kg/dia
biogas_por_kg_substrato = 0.08  # m3/kg
teor_metano_biogas = 0.65

# Económicos
preco_venda_biometano = 62.5  # €/MWh
preco_limite_producao = 60  # €/MWh

# OPEX diário
capex_digestao = 1_500_000
capex_metanacao = 1_350_000
capex_armazenamento = 750_000
capex_chp = 1_500_000

opex_dia_digestao = (capex_digestao * 0.025) / 365
opex_dia_metanacao = (capex_metanacao * 0.01875) / 365
opex_dia_armazenamento = (capex_armazenamento * 0.015) / 365
opex_dia_chp = (capex_chp * 0.03) / 365
custo_total_opex = opex_dia_digestao + opex_dia_metanacao + opex_dia_armazenamento + opex_dia_chp

# === CAMINHO DOS FICHEIROS ===
diretorio = r'C:\Users\migue\Documents\Faculdade\TESE\Documentos\Valores Eletricidade por Hora ANO'
ficheiros = sorted([f for f in os.listdir(diretorio) if f.endswith(".txt")])

lucros_dias = []
lucros_mensais = {}
total_lucro_anual = 0

for ficheiro in ficheiros:
    caminho = os.path.join(diretorio, ficheiro)
    with open(caminho, 'r', encoding='utf-8') as f:
        linhas_validas = [linha for linha in f if ';' in linha and linha.count(';') >= 4]

    df = pd.DataFrame([linha.strip().split(';') for linha in linhas_validas])
    df.columns = ['ano', 'mes', 'dia', 'hora', 'preco']
    df['hora'] = pd.to_numeric(df['hora'], errors='coerce')
    df['preco'] = pd.to_numeric(df['preco'], errors='coerce')
    df = df.dropna(subset=['hora', 'preco'])

    # Filtrar horas entre 7h e 19h
    df_dia = df[(df['hora'] >= 7) & (df['hora'] <= 19)]
    melhores_horas = df_dia.sort_values('preco').head(horas_operacao_max)

    if melhores_horas.empty:
        lucros_dias.append((ficheiro[:12], 0.0))
        continue

    preco_eletricidade_interna = melhores_horas['preco'].mean()

    # 3 horas consecutivas mais caras para venda
    df = df.sort_values('hora').reset_index(drop=True)
    max_media = float('-inf')
    melhor_inicio_venda = 0
    for i in range(len(df) - 2):
        media = df.loc[i:i+2, 'preco'].mean()
        if media > max_media:
            max_media = media
            melhor_inicio_venda = i
    precos_venda = df.loc[melhor_inicio_venda:melhor_inicio_venda+2, 'preco'].tolist()
    preco_medio_venda = sum(precos_venda) / 3

    if preco_eletricidade_interna > preco_limite_producao:
        lucros_dias.append((ficheiro[:12], 0.0))
        continue

    # Digestão Anaeróbia
    biogas_m3 = capacidade_dia_substrato * biogas_por_kg_substrato * eficiencia_digestao
    metano_digesto_m3 = biogas_m3 * teor_metano_biogas

    # Eletrólise + Metanação Biológica
    energia_total_kWh = potencia_eletrolise * horas_operacao_max * 1000
    kg_h2_dia = energia_total_kWh / energia_eletrolise_por_kg_h2
    nm3_h2 = kg_h2_dia * 11.1
    nm3_co2 = nm3_h2 / h2_por_m3_co2
    metano_biologico_m3 = nm3_co2 * eficiencia_metanacao * eficiencia_purificacao

    # Total de CH4 com perdas
    metano_total_m3 = (metano_digesto_m3 + metano_biologico_m3) * eficiencia_armazenamento
    energia_total_ch4_kWh = metano_total_m3 * 10

    # Decisão: CHP ou venda direta
    if preco_medio_venda > preco_venda_biometano:
        energia_util_kWh = energia_total_ch4_kWh * eficiencia_chp_total
        receita_total = (energia_util_kWh / 1000) * preco_medio_venda
    else:
        receita_total = (energia_total_ch4_kWh / 1000) * preco_venda_biometano

    # Custos
    energia_eletrolise_kWh = kg_h2_dia * energia_eletrolise_por_kg_h2
    energia_compressao_kWh = metano_total_m3 * energia_compressao_m3
    custo_energia_total = (energia_eletrolise_kWh + energia_compressao_kWh) / 1000 * preco_eletricidade_interna

    lucro_dia = receita_total - custo_energia_total - custo_total_opex
    total_lucro_anual += lucro_dia
    data = ficheiro[:12]
    lucros_dias.append((data, round(lucro_dia, 2)))

    mes = data[4:6]
    if mes not in lucros_mensais:
        lucros_mensais[mes] = 0
    lucros_mensais[mes] += lucro_dia

# Resultado Final
df_lucros = pd.DataFrame(lucros_dias, columns=['Data', 'Lucro (€)'])
print(df_lucros)
print("\nLucros mensais:")
for mes, lucro in sorted(lucros_mensais.items()):
    print(f"Mês {mes}: {round(lucro, 2)} €")
print(f"\nLucro bruto total anual: {round(total_lucro_anual, 2)} €")
