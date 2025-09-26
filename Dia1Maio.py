import pandas as pd

# Caminho local do ficheiro
caminho_ficheiro = r'C:\Users\migue\Documents\Faculdade\TESE\Documentos\MAIO Valores eletricidade por Hora\marginalpdbcpt_20250501.txt'

# Leitura do ficheiro, ignorando cabeçalho e linhas inválidas
with open(caminho_ficheiro, 'r', encoding='utf-8') as f:
    linhas_validas = [linha for linha in f if '*' not in linha and ';' in linha]

# Criar DataFrame
df = pd.DataFrame([linha.strip().split(';') for linha in linhas_validas])
df.columns = ['ano', 'mes', 'dia', 'hora', 'preco']

# Conversão segura de tipos
df = df[df['hora'].notna() & df['preco'].notna()]
df['hora'] = pd.to_numeric(df['hora'], errors='coerce')
df['preco'] = pd.to_numeric(df['preco'], errors='coerce')
df = df.dropna(subset=['hora', 'preco'])
df['hora'] = df['hora'].astype(int)

# Ordenar por hora
df = df.sort_values('hora').reset_index(drop=True)

# Verifica se há pelo menos 10 valores
if len(df) < 10:
    print("Erro: Não existem pelo menos 10 horas com dados válidos.")
else:
    # 10 horas consecutivas mais baratas
    min_media = float('inf')
    melhor_inicio_prod = 0
    for i in range(len(df) - 4):
        media = df.loc[i:i+4, 'preco'].mean()
        if media < min_media:
            min_media = media
            melhor_inicio_prod = i
    horas_producao = df.loc[melhor_inicio_prod:melhor_inicio_prod+4, 'hora'].tolist()
    preco_medio_producao = df.loc[melhor_inicio_prod:melhor_inicio_prod+4, 'preco'].mean()

    # 3 horas consecutivas mais caras
    max_media = float('-inf')
    melhor_inicio_venda = 0
    for i in range(len(df) - 2):
        media = df.loc[i:i+2, 'preco'].mean()
        if media > max_media:
            max_media = media
            melhor_inicio_venda = i
    horas_venda = df.loc[melhor_inicio_venda:melhor_inicio_venda+2, 'hora'].tolist()
    preco_medio_venda = df.loc[melhor_inicio_venda:melhor_inicio_venda+2, 'preco'].mean()

    # Apresentação dos resultados
    print(f"Dia: 2025-05-01")
    print(f"Melhores 5h para produção: {horas_producao} | Preço médio: {preco_medio_producao:.2f} €/MWh")
    print(f"Melhores 3h para venda: {horas_venda} | Preço médio: {preco_medio_venda:.2f} €/MWh")
