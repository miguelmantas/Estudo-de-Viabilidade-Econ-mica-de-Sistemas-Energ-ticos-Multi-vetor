import os
import pandas as pd
from dataclasses import dataclass

# ========= CONFIG =========
# Aponte para a pasta com ficheiros .txt diários:
PASTA_DADOS = r'C:\Users\migue\Documents\Faculdade\TESE\Documentos\Valores Eletricidade por Hora ANO'

# ========= PARÂMETROS TÉCNICOS =========
@dataclass
class TechParams:
    potencia_eletrolise_mw: float = 10.0
    horas_producao_dia: int = 5
    energia_por_kg_h2_bruta: float = 50.0
    eficiencia_eletrolise: float = 0.60
    perdas_armazenamento_h2: float = 0.15
    eficiencia_pem: float = 0.70
    capacidade_dia_substrato_kg: float = 70000.0
    biogas_por_kg_substrato_m3: float = 0.08
    teor_metano_biogas: float = 0.65
    eficiencia_digestao: float = 0.85
    h2_por_m3_co2: float = 4.0
    eficiencia_metanacao: float = 0.85
    eficiencia_purificacao: float = 0.98
    eficiencia_arm_biometano: float = 0.96
    eficiencia_chp_total: float = 0.70
    energia_mwh_por_m3_ch4: float = 10.0 / 1000.0  # 10 kWh/m3 -> MWh/m3
    nm3_por_kg_h2: float = 11.1

# ========= PARÂMETROS ECONÓMICOS =========
@dataclass
class EconParams:
    preco_limite_producao_mwh: float = 60.0
    preco_venda_h2_mwh: float = 148.4
    preco_venda_biometano_mwh: float = 62.5
    opex_electroliser_dia: float = 1750.0
    capex_digestao: float = 1_500_000
    capex_metanacao: float = 1_350_000
    capex_arm_biometano: float = 750_000
    capex_chp: float = 1_500_000
    opex_arm_h2_dia: float = 250.0

    # OPEX anuais proporcionais ao CAPEX convertidos para €/dia
    def opex_digestao_dia(self):     return (self.capex_digestao     * 0.025)   / 365.0
    def opex_metanacao_dia(self):    return (self.capex_metanacao    * 0.01875) / 365.0
    def opex_arm_biometano_dia(self):return (self.capex_arm_biometano* 0.015)   / 365.0
    def opex_chp_dia(self):          return (self.capex_chp          * 0.03)    / 365.0

# ========= HELPERS =========
def extrair_preco_por_dia(pasta_txt: str) -> pd.DataFrame:
    """
    Lê os ficheiros diários 'ano;mes;dia;hora;preco' e devolve, por dia:
      - preco_entrada: média das 5 horas consecutivas mais baratas entre 07–19
      - preco_saida:   média das 3 horas consecutivas mais caras (qualquer hora)
    """
    resultados = []
    if not os.path.isdir(pasta_txt):
        return pd.DataFrame(columns=['data','preco_entrada','preco_saida'])

    for ficheiro in sorted(os.listdir(pasta_txt)):
        if not ficheiro.endswith('.txt'):
            continue
        caminho = os.path.join(pasta_txt, ficheiro)
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                linhas = [l.strip() for l in f if ';' in l and l.count(';') >= 4]
        except Exception:
            continue
        if not linhas:
            continue

        df = pd.DataFrame([linha.split(';') for linha in linhas],
                          columns=['ano','mes','dia','hora','preco'])
        df['hora']  = pd.to_numeric(df['hora'], errors='coerce')
        df['preco'] = pd.to_numeric(df['preco'], errors='coerce')
        df = df.dropna(subset=['hora','preco'])
        if df.empty:
            continue

        data_str = f"{int(df.iloc[0]['ano']):04d}-{int(df.iloc[0]['mes']):02d}-{int(df.iloc[0]['dia']):02d}"

        janela = df[(df['hora']>=7) & (df['hora']<=19)].sort_values('hora').reset_index(drop=True)
        if len(janela) < 5:
            continue
        min_media = float('inf'); i_best = 0
        for i in range(len(janela)-4):
            media = janela.loc[i:i+4,'preco'].mean()
            if media < min_media:
                min_media = media; i_best = i
        preco_entrada = janela.loc[i_best:i_best+4,'preco'].mean()

        df_ord = df.sort_values('hora').reset_index(drop=True)
        if len(df_ord) < 3:
            continue
        max_media = float('-inf'); j_best = 0
        for j in range(len(df_ord)-2):
            media = df_ord.loc[j:j+2,'preco'].mean()
            if media > max_media:
                max_media = media; j_best = j
        preco_saida = df_ord.loc[j_best:j_best+2,'preco'].mean()

        resultados.append({
            'data': data_str,
            'preco_entrada': round(float(preco_entrada), 2),
            'preco_saida':   round(float(preco_saida),   2)
        })

    return pd.DataFrame(resultados, columns=['data','preco_entrada','preco_saida']).sort_values('data')

# ========= CORE: simulação de 1 dia (compara TODAS as combinações) =========
def simular_dia(linha, tech: TechParams, econ: EconParams):
    preco_in  = linha['preco_entrada']
    preco_out = linha['preco_saida']

    # Sem produção se preço de entrada for alto
    if preco_in > econ.preco_limite_producao_mwh:
        return {'data': linha['data'], 'lucro_total_eur': 0.0,
                'usar_metanacao': False, 'rota_ch4': 'nenhum', 'rota_h2': 'nenhum'}

    # --- Produção diária de H2 ---
    energia_consumida_mwh = tech.potencia_eletrolise_mw * tech.horas_producao_dia
    h2_kwh_eq = energia_consumida_mwh * 1000 * tech.eficiencia_eletrolise
    kg_h2 = h2_kwh_eq / tech.energia_por_kg_h2_bruta
    kg_h2_util = kg_h2 * (1 - tech.perdas_armazenamento_h2)

    # --- Digestão (biogás base) ---
    biogas_m3 = tech.capacidade_dia_substrato_kg * tech.biogas_por_kg_substrato_m3 * tech.eficiencia_digestao
    co2_m3 = biogas_m3 * (1 - tech.teor_metano_biogas)
    ch4_from_digest_m3 = biogas_m3 * tech.teor_metano_biogas * tech.eficiencia_purificacao

    # H2 em Nm3 e estequiometria
    h2_avail_nm3 = kg_h2_util * tech.nm3_por_kg_h2
    h2_need_nm3  = co2_m3 * tech.h2_por_m3_co2

    # Testar todas as combinações
    cenarios = []

    for usar_metanacao in [False, True]:
        if usar_metanacao:
            h2_to_meth_nm3 = min(h2_avail_nm3, h2_need_nm3)
            h2_left_nm3    = max(0.0, h2_avail_nm3 - h2_to_meth_nm3)
            ch4_from_meth_m3 = (h2_to_meth_nm3 / tech.h2_por_m3_co2) * tech.eficiencia_metanacao * tech.eficiencia_purificacao
            opex_meth = econ.opex_metanacao_dia()
        else:
            h2_to_meth_nm3 = 0.0
            h2_left_nm3    = h2_avail_nm3
            ch4_from_meth_m3 = 0.0
            opex_meth = 0.0

        ch4_total_m3     = (ch4_from_digest_m3 + ch4_from_meth_m3) * tech.eficiencia_arm_biometano
        energia_ch4_mwh  = ch4_total_m3 * tech.energia_mwh_por_m3_ch4

        for rota_ch4 in ["rede", "chp", "nenhum"]:
            if rota_ch4 == "rede":
                receita_ch4 = energia_ch4_mwh * econ.preco_venda_biometano_mwh
                opex_chp = 0.0
            elif rota_ch4 == "chp":
                energia_util_mwh = energia_ch4_mwh * tech.eficiencia_chp_total
                receita_ch4 = energia_util_mwh * preco_out
                opex_chp = econ.opex_chp_dia()
            else:  # nenhum
                receita_ch4 = 0.0
                opex_chp = 0.0

            for rota_h2 in ["direto", "pem"]:
                energia_h2_left_mwh = (h2_left_nm3 / tech.nm3_por_kg_h2) * tech.energia_por_kg_h2_bruta / 1000.0
                if rota_h2 == "direto":
                    receita_h2 = energia_h2_left_mwh * econ.preco_venda_h2_mwh
                else:
                    receita_h2 = energia_h2_left_mwh * tech.eficiencia_pem * preco_out

                custo_energia = energia_consumida_mwh * preco_in

                # OPEX só do que efetivamente opera
                opex_total = (
                    econ.opex_electroliser_dia +
                    econ.opex_arm_h2_dia +
                    econ.opex_digestao_dia() +
                    econ.opex_arm_biometano_dia() +
                    opex_meth + opex_chp
                )

                lucro = receita_ch4 + receita_h2 - custo_energia - opex_total

                cenarios.append({
                    "usar_metanacao": usar_metanacao,
                    "rota_ch4": rota_ch4,
                    "rota_h2": rota_h2,
                    "lucro": lucro,
                    "receita_ch4": receita_ch4,
                    "receita_h2": receita_h2,
                    "custo_energia": custo_energia,
                    "opex_total": opex_total
                })

    melhor = max(cenarios, key=lambda x: x["lucro"])
    return {
        'data': linha['data'],
        'usar_metanacao': melhor['usar_metanacao'],
        'rota_ch4': melhor['rota_ch4'],
        'rota_h2': melhor['rota_h2'],
        'lucro_total_eur': float(melhor['lucro']),
        'receita_biometano_eur': float(melhor['receita_ch4']),
        'receita_h2_eur': float(melhor['receita_h2']),
        'custo_energia_eur': float(melhor['custo_energia']),
        'opex_total_eur': float(melhor['opex_total'])
    }

# ========= SIMULAÇÃO DO ANO =========
def simular_ano(pasta_dados: str, tech: TechParams, econ: EconParams):
    dados = extrair_preco_por_dia(pasta_dados)
    resultados = [simular_dia(linha, tech, econ) for _, linha in dados.iterrows()]
    df = pd.DataFrame(resultados)

    totais = {
        'Lucro bruto anual (€)': df['lucro_total_eur'].sum(),
        'Receita biometh (€)':   df['receita_biometano_eur'].sum(),
        'Receita H2 (€)':        df['receita_h2_eur'].sum(),
        'Custo energia (€)':     df['custo_energia_eur'].sum(),
        'OPEX total (€)':        df['opex_total_eur'].sum()
    }
    df['mes'] = df['data'].str[5:7]
    mensais = df.groupby('mes')['lucro_total_eur'].sum().to_dict()

    return df, {'totais': totais, 'mensais': mensais}

# ========= MAIN =========
if __name__ == "__main__":
    tech = TechParams()
    econ = EconParams()

    df_res, resumo = simular_ano(PASTA_DADOS, tech, econ)

    # Resumo rápido no terminal
    if not df_res.empty:
        print("\n=== RESUMO ANUAL — SISTEMA INTEGRADO (ÓPTIMO) ===")
        for k, v in resumo['totais'].items():
            print(f"{k}: {v:,.2f}")

        print("\nLucro por mês (€):")
        for m in sorted(resumo['mensais']):
            print(f"M{m}: {resumo['mensais'][m]:,.2f}")

        # Estatísticas adicionais
        dias_total = len(df_res)
        dias_h2_direto = (df_res['rota_h2'] == 'direto').sum()
        dias_h2_pem    = (df_res['rota_h2'] == 'pem').sum()
        dias_rede      = (df_res['rota_ch4'] == 'rede').sum()
        dias_chp       = (df_res['rota_ch4'] == 'chp').sum()
        dias_sem_ch4   = (df_res['rota_ch4'] == 'nenhum').sum()

        print("\n— Estatísticas de rotas —")
        print(f"H2 direto: {dias_h2_direto}/{dias_total} dias")
        print(f"H2 via PEM: {dias_h2_pem}/{dias_total} dias")
        print(f"CH4 → rede: {dias_rede}/{dias_total} dias")
        print(f"CH4 → CHP:  {dias_chp}/{dias_total} dias")
        print(f"CH4 não valorizado: {dias_sem_ch4}/{dias_total} dias")

        # Guardar CSV com os resultados diários
        out_csv = os.path.join(os.path.dirname(__file__) or ".", "resultados_sistema_integrado_opt.csv")
        df_res.to_csv(out_csv, index=False)
        print(f"\nResultados diários guardados em: {out_csv}")
    else:
        print("Sem resultados. Verifique PASTA_DADOS e o formato dos ficheiros .txt.")
