# -*- coding: utf-8 -*-
"""
Created on Fri Jul 11 18:32:48 2025

@author: migue
"""

# -*- coding: utf-8 -*-
"""
Simulação de viabilidade económica para sistema de hidrogénio
— Mês de maio de 2025 com preços horários da OMIE
"""
import os
import pandas as pd
from dataclasses import dataclass

# === CONFIGURAÇÕES ===
PASTA_DADOS = r'C:\Users\migue\Documents\Faculdade\TESE\Documentos\MAIO Valores eletricidade por Hora'

@dataclass
class SistemaHidrogenioDia:
    potencia_eletrolise_mw: float = 10.0
    energia_por_kg_h2: float = 50.0  # kWh/kg
    eficiencia_eletrolise: float = 85.0  # %
    eficiencia_pem: float = 85.0     # %
    perdas_armazenamento: float = 15.0  # %
    preco_venda_h2: float = 148.4    # €/MWh
    fracao_eletricidade: float = 25.0  # %
    fracao_h2_direto: float = 75.0     # %
    opex_diario: float = 2178.0  # estimado
    dias_mes: int = 30

    def simular_dia(self, preco_entrada, preco_saida, horas_producao=5):
        eta_el = self.eficiencia_eletrolise / 100
        eta_pem = self.eficiencia_pem / 100
        perdas = self.perdas_armazenamento / 100
        fr_elec = self.fracao_eletricidade / 100
        fr_direto = self.fracao_h2_direto / 100

        energia_consumida_mwh = self.potencia_eletrolise_mw * horas_producao
        custo_energia = energia_consumida_mwh * preco_entrada
        energia_h2_mwh = energia_consumida_mwh * eta_el * (1 - perdas)
        kg_h2 = energia_h2_mwh * 1000 / self.energia_por_kg_h2

        energia_reconvertida_mwh = energia_h2_mwh * fr_elec * eta_pem
        receita_eletricidade = energia_reconvertida_mwh * preco_saida
        receita_h2 = energia_h2_mwh * fr_direto * self.preco_venda_h2
        receita_total = receita_eletricidade + receita_h2

        
        opex_diario = self.opex_diario
        lucro_bruto = receita_total - custo_energia - opex_diario

        return {
            "Energia consumida (MWh)": energia_consumida_mwh,
            "Produção H2 (kg)": kg_h2,
            "Receita total (€)": receita_total,
            "Custo energia (€)": custo_energia,
            "OPEX mensal (€)": opex_diario,
            "Lucro bruto (€)": lucro_bruto
        }

# === EXTRAÇÃO DE PREÇOS DIÁRIOS ===

def extrair_preco_por_dia(pasta_txt):
    resultados = []
    for ficheiro in os.listdir(pasta_txt):
        if not ficheiro.endswith('.txt'):
            continue

        caminho = os.path.join(pasta_txt, ficheiro)
        with open(caminho, 'r', encoding='utf-8') as f:
            linhas = [linha for linha in f if '*' not in linha and ';' in linha]

        if not linhas:
            continue

        df = pd.DataFrame([linha.strip().split(';') for linha in linhas])
        df.columns = ['ano', 'mes', 'dia', 'hora', 'preco']

        df['preco'] = pd.to_numeric(df['preco'], errors='coerce')
        df['hora'] = pd.to_numeric(df['hora'], errors='coerce')
        df = df.dropna(subset=['preco', 'hora'])
        df['hora'] = df['hora'].astype(int)

        if df.empty:
            continue

        data_str = f"{int(df.iloc[0]['ano']):04d}-{int(df.iloc[0]['mes']):02d}-{int(df.iloc[0]['dia']):02d}"
        grupo_producao = df[(df['hora'] >= 7) & (df['hora'] <= 19)].sort_values('hora').reset_index(drop=True)

        # Seleção das 5h mais baratas consecutivas
        if len(grupo_producao) >= 5:
            min_media = float('inf')
            melhor_inicio_prod = 0
            for i in range(len(grupo_producao) - 4):
                media = grupo_producao.loc[i:i+4, 'preco'].mean()
                if media < min_media:
                    min_media = media
                    melhor_inicio_prod = i
            preco_medio_producao = grupo_producao.loc[melhor_inicio_prod:melhor_inicio_prod+4, 'preco'].mean()
        else:
            continue

        # Seleção das 3h mais caras consecutivas (venda)
        grupo_venda = df.sort_values('hora').reset_index(drop=True)
        if len(grupo_venda) >= 3:
            max_media = float('-inf')
            melhor_inicio_venda = 0
            for i in range(len(grupo_venda) - 2):
                media = grupo_venda.loc[i:i+2, 'preco'].mean()
                if media > max_media:
                    max_media = media
                    melhor_inicio_venda = i
            preco_medio_venda = grupo_venda.loc[melhor_inicio_venda:melhor_inicio_venda+2, 'preco'].mean()
        else:
            continue

        resultados.append({
            'data': data_str,
            'preco_entrada': round(preco_medio_producao, 2),
            'preco_saida': round(preco_medio_venda, 2)
        })

    return pd.DataFrame(resultados).sort_values('data')

# === EXECUÇÃO ===

if __name__ == "__main__":
    dados_precos = extrair_preco_por_dia(PASTA_DADOS)
    modelo = SistemaHidrogenioDia()
    resultados_finais = []

    for _, linha in dados_precos.iterrows():
        resultado = modelo.simular_dia(preco_entrada=linha['preco_entrada'],
                                       preco_saida=linha['preco_saida'])
        resultado['data'] = linha['data']
        resultados_finais.append(resultado)

    df_final = pd.DataFrame(resultados_finais)

    # Formatar resultados
    pd.options.display.float_format = '{:,.2f}'.format
    print("\n=== RESULTADOS MENSAIS DO SISTEMA DE HIDROGÉNIO (MAIO 2025) ===\n")
    print(df_final.to_string(index=False))

    # Resultados agregados
    print("\n=== TOTAIS DO MÊS ===\n")
    print(df_final.drop(columns='data').sum(numeric_only=True).apply(lambda x: f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")))
