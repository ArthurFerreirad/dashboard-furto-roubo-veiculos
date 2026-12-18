"""
limpeza.py - prepara os dados do Sinesp para o dashboard no Power BI.

Entrada : sinesp_vde_2026.csv   (gerado pelo transf_excel_csv.py)
Opcional: populacao_uf.csv      (colunas: uf, populacao - baixada do IBGE)
Saída   : pasta "saida" com
            fato_ocorrencias.csv  (uma linha por UF x evento x mês)
            dim_uf.csv            (UF, nome, região do Brasil e população)
            dim_mes.csv           (mês, ano, dias e minutos do mês)

Uso: salve este arquivo na mesma pasta do CSV e rode:  py limpeza.py
"""
import unicodedata
from pathlib import Path

import pandas as pd

PASTA = Path(__file__).resolve().parent
ENTRADA = PASTA / "sinesp_vde_2026.csv"
POPULACAO = PASTA / "populacao_uf.csv"
SAIDA = PASTA / "saida"

# Eventos que usam a mesma coluna de contagem ("total") e existem por UF.
EVENTOS = ["Furto de veículo", "Roubo de veículo", "Roubo de carga"]

SIGLA_NOME = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
    "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
    "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão",
    "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
    "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco",
    "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima",
    "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe",
    "TO": "Tocantins",
}

REGIAO = {
    "Norte": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Nordeste": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MT", "MS"],
    "Sudeste": ["ES", "MG", "RJ", "SP"],
    "Sul": ["PR", "RS", "SC"],
}
UF_PARA_REGIAO = {uf: reg for reg, ufs in REGIAO.items() for uf in ufs}

NOMES_MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho",
             "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def normalizar(txt):
    """'São Paulo' -> 'SAO PAULO' (sem acento, maiúsculo)."""
    sem_acento = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    return sem_acento.strip().upper()


NOME_PARA_SIGLA = {normalizar(nome): sigla for sigla, nome in SIGLA_NOME.items()}


def montar_fato():
    df = pd.read_csv(ENTRADA, parse_dates=["data_referencia"])
    print("Linhas lidas:", len(df))

    # 1) Só os eventos escolhidos e só os registros estaduais.
    #    (as linhas da Polícia Federal vêm sem valor)
    df = df[df["evento"].isin(EVENTOS) & (df["abrangencia"] == "Estadual")].copy()
    print("Linhas após o filtro:", len(df))

    # 2) Conferências de qualidade
    n_meses = df["data_referencia"].nunique()
    esperado = len(EVENTOS) * len(SIGLA_NOME) * n_meses
    print(f"Esperado: {len(EVENTOS)} eventos x {len(SIGLA_NOME)} UFs x {n_meses} meses = {esperado}",
          "-> OK" if len(df) == esperado else "-> ATENÇÃO: a contagem não bate")
    print("Valores vazios em 'total':", df["total"].isna().sum())
    chave = ["uf", "evento", "data_referencia"]
    print("Linhas duplicadas (UF, evento, mês):", df.duplicated(chave).sum())
    if set(df["uf"]) != set(SIGLA_NOME):
        print("ATENÇÃO: UFs diferentes das 27 esperadas:", set(df["uf"]) ^ set(SIGLA_NOME))

    # 3) Tabela fato enxuta
    #    Valor ausente NÃO vira zero: "não informado" é diferente de "zero ocorrências".
    fato = df[["uf", "evento", "data_referencia", "total"]].copy()
    fato["total"] = fato["total"].astype("Int64")
    fato = fato.sort_values(chave).reset_index(drop=True)

    faltantes = fato[fato["total"].isna()]
    if len(faltantes):
        print("ATENÇÃO: registros sem valor (ficam vazios no CSV, não viram zero):")
        print(faltantes[["uf", "evento", "data_referencia"]].to_string(index=False))
    return fato


def montar_dim_mes(fato):
    meses = pd.DataFrame({"data_referencia": sorted(fato["data_referencia"].unique())})
    meses["ano"] = meses["data_referencia"].dt.year
    meses["mes"] = meses["data_referencia"].dt.month
    meses["nome_mes"] = meses["mes"].apply(lambda m: NOMES_MES[m - 1])
    meses["dias_no_mes"] = meses["data_referencia"].dt.days_in_month
    meses["minutos_no_mes"] = meses["dias_no_mes"] * 1440
    return meses


def ler_populacao():
    """Lê populacao_uf.csv (colunas uf, populacao). Aceita sigla ou nome da UF."""
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            pop = pd.read_csv(POPULACAO, sep=None, engine="python", dtype=str,
                              encoding=codificacao)
            break
        except UnicodeDecodeError:
            continue
    pop.columns = [c.strip().lower() for c in pop.columns]
    pop["uf"] = pop["uf"].apply(
        lambda v: v.strip().upper() if len(v.strip()) == 2
        else NOME_PARA_SIGLA.get(normalizar(v), v))
    pop["populacao"] = (pop["populacao"].str.replace(".", "", regex=False)
                        .str.replace(" ", "", regex=False).astype(int))
    pop = pop[["uf", "populacao"]]
    if len(pop) != 27 or set(pop["uf"]) != set(SIGLA_NOME):
        print("ATENÇÃO: populacao_uf.csv deveria ter as 27 UFs. Confira:",
              set(pop["uf"]) ^ set(SIGLA_NOME))
    return pop


def montar_dim_uf():
    dim = pd.DataFrame({"uf": list(SIGLA_NOME)})
    dim["nome_uf"] = dim["uf"].map(SIGLA_NOME)
    dim["regiao"] = dim["uf"].map(UF_PARA_REGIAO)
    if POPULACAO.exists():
        dim = dim.merge(ler_populacao(), on="uf", how="left")
        print("População incluída. UFs sem população:", dim["populacao"].isna().sum())
    else:
        print("populacao_uf.csv não encontrado: seguindo sem população (sem taxa por 100 mil).")
    return dim


def main():
    SAIDA.mkdir(exist_ok=True)
    fato = montar_fato()
    dim_mes = montar_dim_mes(fato)
    dim_uf = montar_dim_uf()

    fato.to_csv(SAIDA / "fato_ocorrencias.csv", index=False, encoding="utf-8-sig")
    dim_mes.to_csv(SAIDA / "dim_mes.csv", index=False, encoding="utf-8-sig")
    dim_uf.to_csv(SAIDA / "dim_uf.csv", index=False, encoding="utf-8-sig")

    print("\nTotal por evento (jan a out):")
    print(fato.groupby("evento")["total"].sum().to_string())
    print(f"\nArquivos salvos em {SAIDA}")


if __name__ == "__main__":
    main()
