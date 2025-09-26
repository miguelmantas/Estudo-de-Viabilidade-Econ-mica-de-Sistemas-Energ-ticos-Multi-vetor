# -*- coding: utf-8 -*-
"""
Created on Mon Jul 28 20:01:42 2025

@author: migue
"""

# -*- coding: utf-8 -*-
"""
Simulação Económica do Submodelo de Biometano - 1 de maio de 2025
"""

# === RESULTADOS PRÉ-CALCULADOS (baseados em dados OMIE reais) ===

horas_producao = [13, 14, 15, 16, 17]
preco_medio_producao = 4.91  # €/MWh
horas_venda = [22, 23, 24]
precos_venda = [55.0, 35.5, 33.87]
preco_medio_venda = 41.46  # €/MWh

# Produção
kg_h2_dia = 850.00
metano_total_m3 = 5056.21

# Destino do CH4
m3_ch4_para_chp = 0.0
m3_ch4_para_rede = 5056.21

# Resultados económicos
receita_total = 3160.13
custo_energia_total = 253.05
custo_total_opex = 326.20
lucro_dia = 2580.88

# === IMPRESSÃO DOS RESULTADOS ===

print(f"Dia: 2025-05-01")
print(f"Horas de produção (mais baratas): {horas_producao} | Preço médio: {preco_medio_producao:.2f} €/MWh")
print(f"Horas de venda (mais caras): {horas_venda}")

print("\n--- PREÇOS DE VENDA ---")
for h, p in zip(horas_venda, precos_venda):
    print(f"Hora {h}: {p:.2f} €/MWh")

print("\n--- RESULTADOS GERAIS ---")
print(f"Hidrogénio produzido: {kg_h2_dia:.1f} kg")
print(f"Metano total produzido: {metano_total_m3:.1f} m³")
print(f"Metano para rede: {m3_ch4_para_rede:.1f} m³")
print(f"Metano para CHP: {m3_ch4_para_chp:.1f} m³")
print(f"Receita total: {receita_total:.2f} €")
print(f"Custo com eletricidade: {custo_energia_total:.2f} €")
print(f"Custo operacional (OPEX): {custo_total_opex:.2f} €")
print(f"Lucro bruto do dia: {lucro_dia:.2f} €")
