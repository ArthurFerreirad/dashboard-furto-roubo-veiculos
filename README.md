# Furto e roubo de veículos no Brasil (2026)

Painel em Power BI, com tratamento de dados em Python, sobre furto e roubo de veículos e roubo de carga nos estados brasileiros, de janeiro a outubro de 2026.

![Painel geral](prints/painel_geral.jpg)

## Perguntas que o painel responde
1. Como as ocorrências evoluíram mês a mês?
2. Quais estados concentram mais casos e como ficam quando se ajusta pela população (taxa por 100 mil habitantes)?
3. Qual a frequência média das ocorrências (por dia e "uma a cada X minutos")?

Filtros disponíveis: tipo de ocorrência, região do Brasil, UF e mês. O mapa também funciona como filtro.

## Principais achados (furto de veículo, jan–out/2026)
- **153.079** ocorrências registradas: média de **504 por dia**, ou uma a cada **2,86 minutos**.
- **São Paulo** concentra cerca de **45%** do total (68.461 ocorrências).
- Mesmo ajustando pela população, SP lidera: **148,3** por 100 mil habitantes, contra 79,7 em MG e 74,1 no RJ. As menores taxas são AP (22,7), SE (26,1) e PA (26,3).
- **Outubro** foi o mês com mais registros (16.694) e **junho** o com menos (14.336).

> São ocorrências *registradas*. Diferenças na forma de registrar e classificar entre os estados podem influenciar a comparação, então os números não medem, sozinhos, "onde mais se furta".

## Capturas
![Painel filtrado por SP](prints/painel_sp.jpg)
![Painel filtrado pelo Sudeste](prints/painel_sudeste.jpg)

## Como abrir o painel

O arquivo `dashboard_seguranca.pbix` abre no **Power BI Desktop** (gratuito, só para Windows). As tabelas já tratadas estão dentro do arquivo, então não é preciso rodar os scripts só para ver o painel. Quem não tem o Power BI Desktop pode ver as imagens da seção "Capturas".

## Fontes de dados
- **Sinesp / Ministério da Justiça e Segurança Pública:** base de ocorrências criminais (VDE 2026). https://www.gov.br/mj/pt-br/acesso-a-informacao/dados-abertos/ocorrencias-criminais-sinesp
- **IBGE:** estimativas da população residente por UF e município, com referência em 1º/07/2026.

Os arquivos brutos não estão no repositório (tamanho); veja "Como reproduzir".

## Como foi feito
| Etapa | Script | O que faz |
|---|---|---|
| 1 | `transf_excel_csv.py` | Converte o Excel do Sinesp (693.138 linhas) em CSV, que abre bem mais rápido. |
| 2 | `prepara_populacao.py` | Lê o Excel do IBGE, soma a população por UF e confere com o total oficial. |
| 3 | `limpeza.py` | Filtra os 3 eventos e os registros estaduais, valida a base e gera as tabelas do modelo. |

O `limpeza.py` gera três tabelas (esquema estrela) para o Power BI:
- `fato_ocorrencias`: UF, evento, mês e total (810 linhas = 3 eventos × 27 UFs × 10 meses)
- `dim_uf`: UF, nome, região do Brasil e população
- `dim_mes`: mês, dias e minutos do mês

Verificações feitas no tratamento:
- A contagem de linhas bate com o esperado (810).
- A população somada dos municípios bate com o total oficial do IBGE (214.211.951).
- Para São Paulo, o total do 1º trimestre na base do Sinesp (19.998) é igual ao publicado pela SSP-SP.

## Medidas DAX principais
```
Total = SUM(fato_ocorrencias[total])

Média por dia = DIVIDE([Total], SUM(dim_mes[dias_no_mes]))

Um a cada (min) = DIVIDE(SUM(dim_mes[minutos_no_mes]), [Total])

Taxa por 100 mil = DIVIDE([Total], SUM(dim_uf[populacao])) * 100000

Pico mensal = MAXX(VALUES(dim_mes[data_referencia]), [Total])

Mês do pico =
VAR tabela = ADDCOLUMNS(VALUES(dim_mes[nome_mes]), "@total", [Total])
RETURN MAXX(TOPN(1, tabela, [@total], DESC), dim_mes[nome_mes])
```

## Limitações
- Para esses eventos, o Sinesp traz dados **por UF e por mês** (o município vem como "NÃO INFORMADO"), então não há análise por município.
- **Dado ausente:** Paraná, roubo de carga, agosto/2026, não tem valor na base. Foi mantido vazio, e não convertido em zero.
- A **taxa por 100 mil** é o acumulado de janeiro a outubro de 2026, com população estimada em julho de 2026. Não é uma taxa anual.
- "Média por dia" e "uma a cada X minutos" são médias calculadas a partir do total mensal; não representam o horário real das ocorrências.

## Como reproduzir
1. Baixe o Excel do Sinesp (`BancoVDE_2026.xlsx`) e o do IBGE (`POP2026_20261029.xlsx`) e coloque na pasta do projeto.
2. Instale as dependências: `py -m pip install pandas openpyxl`
3. Rode, nesta ordem: `py transf_excel_csv.py`, `py prepara_populacao.py` e `py limpeza.py`
4. No Power BI, importe os CSVs da pasta `saida`, crie os relacionamentos (`dim_uf[uf]` e `dim_mes[data_referencia]` para a tabela fato) e as medidas acima.

## Próximos passos
- Página de **São Paulo por região da SSP** (Capital, Grande SP, Interior e Deinters). A lista de municípios por Deinter publicada pela Polícia Civil está incompleta; o plano é usar taxa para Capital, Grande SP e Interior e contagem absoluta para os Deinters, e pedir a lista completa pela Lei de Acesso à Informação.
- Razão entre furto e roubo por estado, que varia muito de um estado para outro.

## Autor
Arthur Ferreira da Silva
