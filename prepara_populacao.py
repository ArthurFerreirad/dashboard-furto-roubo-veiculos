"""
prepara_populacao.py - transforma o Excel de população do IBGE em CSVs prontos.

Entrada : POP2026_20261029.xlsx  (abas "MUNICÍPIOS" e "BRASIL E UFS")
Saída   : populacao_uf.csv          colunas: uf, populacao
                                    (é o arquivo que o limpeza.py lê)
          populacao_municipios.csv  colunas: uf, cod_ibge, municipio, populacao
                                    (será usado na página de São Paulo)

Uso: coloque este arquivo, o limpeza.py e o Excel do IBGE na mesma pasta e rode:
        py prepara_populacao.py
Depois rode o limpeza.py.
"""
from pathlib import Path

import pandas as pd

from limpeza import NOME_PARA_SIGLA, SIGLA_NOME, normalizar  # reaproveita o que já existe

PASTA = Path(__file__).resolve().parent
ENTRADA = PASTA / "POP2026_20261029.xlsx"


def ler_municipios():
    """Lê a aba MUNICÍPIOS e devolve uma linha por município."""
    bruto = pd.read_excel(ENTRADA, sheet_name="MUNICÍPIOS", header=1, dtype=str)
    bruto = bruto.iloc[:, :5]
    bruto.columns = ["uf", "cod_uf", "cod_munic", "municipio", "populacao"]

    # Fica só com as linhas de município (UF com 2 letras). Isso descarta o
    # título e as notas de rodapé que o IBGE coloca no começo e no fim da aba.
    mun = bruto[bruto["uf"].str.fullmatch(r"[A-Z]{2}", na=False)].copy()

    # Código IBGE de 7 dígitos = código da UF (2) + código do município (5), com zeros à esquerda.
    mun["cod_ibge"] = mun["cod_uf"].str.zfill(2) + mun["cod_munic"].str.zfill(5)
    mun["municipio"] = mun["municipio"].str.strip()
    mun["populacao"] = pd.to_numeric(mun["populacao"], errors="coerce")

    if mun["populacao"].isna().any():
        print("ATENÇÃO: municípios sem população numérica:")
        print(mun[mun["populacao"].isna()][["uf", "municipio"]].to_string(index=False))
    mun["populacao"] = mun["populacao"].astype("Int64")
    return mun[["uf", "cod_ibge", "municipio", "populacao"]].reset_index(drop=True)


def ler_total_oficial_por_uf():
    """Lê a aba BRASIL E UFS e devolve {sigla: população} e o total do Brasil."""
    aba = pd.read_excel(ENTRADA, sheet_name="BRASIL E UFS", header=None)
    oficial, brasil = {}, None
    for nome, valor in zip(aba[0], aba[1]):
        if str(nome).strip().upper() == "BRASIL":
            brasil = int(valor)
        sigla = NOME_PARA_SIGLA.get(normalizar(nome))
        if sigla and pd.notna(valor):
            oficial[sigla] = int(valor)
    return oficial, brasil


def main():
    mun = ler_municipios()
    print("Municípios lidos:", len(mun), "| UFs:", mun["uf"].nunique())
    print("Códigos IBGE duplicados:", mun["cod_ibge"].duplicated().sum())

    por_uf = mun.groupby("uf", as_index=False)["populacao"].sum()

    # Conferência: a soma dos municípios deve bater com a aba oficial de UFs.
    oficial, brasil = ler_total_oficial_por_uf()
    diferencas = {uf: int(p) - oficial[uf] for uf, p in zip(por_uf["uf"], por_uf["populacao"])
                  if uf in oficial and int(p) != oficial[uf]}
    print("Soma dos municípios no Brasil:", int(por_uf["populacao"].sum()),
          "| total oficial:", brasil)
    print("UFs com diferença entre municípios e aba oficial:", diferencas or "nenhuma")
    if set(por_uf["uf"]) != set(SIGLA_NOME):
        print("ATENÇÃO: não são exatamente as 27 UFs esperadas.")

    mun.to_csv(PASTA / "populacao_municipios.csv", index=False, encoding="utf-8-sig")
    por_uf.to_csv(PASTA / "populacao_uf.csv", index=False, encoding="utf-8-sig")
    print("Salvos: populacao_uf.csv e populacao_municipios.csv")


if __name__ == "__main__":
    main()
