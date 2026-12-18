from pathlib import Path
import pandas as pd

PASTA = Path(__file__).resolve().parent

print("Lendo o Excel (pode levar 1 a 2 minutos)...")
df = pd.read_excel(PASTA / "BancoVDE_2026.xlsx")
print("Linhas e colunas:", df.shape)

df.to_csv(PASTA / "sinesp_vde_2026.csv", index=False, encoding="utf-8-sig")
print("CSV salvo!")
