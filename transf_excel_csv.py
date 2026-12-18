import pandas as pd

print("Lendo o Excel (pode levar 1 a 2 minutos)...")
df = pd.read_excel(r"C:\dash_seguranca\BancoVDE_2026.xlsx")
print("Linhas e colunas:", df.shape)

df.to_csv(r"C:\dash_seguranca\sinesp_vde_2026.csv", index=False, encoding="utf-8-sig")
print("CSV salvo!")