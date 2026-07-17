<div align="center">

# 🗺️ Excesso de Peso em Crianças e Adolescentes no Maranhão
### Uma análise espaço-temporal de 9,6 milhões de registros da Atenção Primária, 2014–2023

<p>
  <a href="README.md"><img alt="Português" src="https://img.shields.io/badge/lang-Portugu%C3%AAs-1F6FEB?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/lang-English-555555?style=for-the-badge"></a>
</p>

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Status" src="https://img.shields.io/badge/status-completo-success">
  <img alt="Registros" src="https://img.shields.io/badge/registros-9%2C609%2C650-informational">
  <img alt="Municípios" src="https://img.shields.io/badge/munic%C3%ADpios-217-informational">
  <img alt="Dados" src="https://img.shields.io/badge/dados-SISVAN%20%2F%20SUS-005A9C">
  <img alt="Reprodutível" src="https://img.shields.io/badge/semente-42%20%7C%209999%20perms-blueviolet">
</p>

**Estudo ecológico de série temporal · II EANAPS 2026 · Eixo 2 — Vigilância Alimentar e Nutricional**

<img src="resultados/mapa_lisa_2023_regionais.png" width="460" alt="Aglomerados LISA de excesso de peso infantil, Maranhão, 2023">

</div>

---

## O que é isto

Uma em cada cinco crianças e adolescentes acompanhados pela Atenção Primária no Maranhão tem
excesso de peso — e essa média esconde quase tudo o que importa. Este repositório contém o
pipeline completo e reprodutível de um estudo que pergunta **onde** e **em quem** a carga
realmente se concentra, usando todos os registros de IMC-por-idade que o Sistema de Vigilância
Alimentar e Nutricional (SISVAN) coletou no estado ao longo de uma década.

A resposta é que a média estadual é um mau guia para a ação: os adolescentes puxaram todo o
aumento enquanto as crianças melhoraram levemente, e a carga se agrupa em territórios
contíguos específicos, em vez de se espalhar de forma homogênea.

## Principais achados

|                        | 2014  | 2023            | Tendência                                                 |
| ---------------------- | ----- | --------------- | ---------------------------------------------------------- |
| **Geral**        | 19,3% | 20,2%           | **+0,24 p.p./ano** (IC95% 0,03–0,45; *p* = 0,030) |
| **Adolescentes** | 18,0% | **22,6%** | **+0,64 p.p./ano** (*p* < 0,001)                   |
| **Crianças**    | 20,2% | 18,6%           | −0,03 p.p./ano (*p* = 0,78, não significativo)         |
| **Feminino**     | 18,6% | 20,7%           | +0,34 p.p./ano (*p* = 0,004)                             |
| **Masculino**    | 21,4% | 19,4%           | +0,02 p.p./ano (*p* = 0,88, não significativo)          |

- **A inversão entre adolescentes.** Em 2014 os adolescentes eram o grupo *menos* afetado
  (18,0%); em 2023 passaram a ser o *mais* afetado (22,6%). As curvas se cruzam por volta de
  2017–2018 — visível no gráfico de tendência abaixo. As adolescentes do sexo feminino foram as
  que mais avançaram: 18,0% → 23,6% (*p* = 0,0001).
- **Salto pandêmico.** A prevalência subiu de 19,2% para 21,4% entre 2019 e 2020 (+2,2 p.p.),
  com recuo parcial depois. Leia com cautela: o volume de acompanhamentos caiu 40,3% naquele
  ano, o que torna o viés de seleção plausível.
- **O espaço não é aleatório.** Índice de Moran global = **0,27** (*z* = 6,04;
  pseudo-*p* = 0,0001) — municípios de alta prevalência fazem fronteira com outros de alta
  prevalência.
- **Os aglomerados são concretos.** O LISA identificou **25 municípios Alto-Alto** (e 24
  Baixo-Baixo), concentrados no centro-norte — no entorno de Bacabal e Pedreiras, e em
  Chapadinha, no nordeste. **104 dos 217** municípios estão acima da média estadual.
- **A maioria piorou.** 161 municípios aumentaram, 56 reduziram, variação mediana de
  **+1,7 p.p.**

## Figuras

<div align="center">

<img src="resultados/tendencia_estadual.png" width="720" alt="Tendência temporal estadual por faixa etária e sexo, 2014–2023">

*Tendência estadual, 2014–2023. Note o cruzamento das curvas de adolescentes (laranja) e
crianças (azul) por volta de 2017–2018, e a descontinuidade de 2020. As definições
conservadora e ampla estão ambas plotadas.*

<br>

| Prevalência, 2023 | Aglomerados LISA, 2023 |
|:---:|:---:|
| <img src="resultados/mapa_prevalencia_2023.png" width="330" alt="Coroplético da prevalência de excesso de peso por município, 2023"> | <img src="resultados/mapa_lisa_2023.png" width="330" alt="Mapa de aglomerados LISA por município, 2023"> |
| Coroplético municipal | Aglomerados Alto-Alto / Baixo-Baixo |

<br>

<img src="resultados/mapa_prevalencia_2023_regionais.png" width="430" alt="Prevalência municipal com sobreposição das regionais de saúde, 2023">

*Cada mapa também é gerado com as sobreposições de regionais e macrorregiões de saúde — veja
[`resultados/`](resultados/).*

</div>

## ⚠️ Uma armadilha metodológica que vale conhecer

**Este é o detalhe mais importante do repositório.** Os *relatórios* públicos do SISVAN e os
seus *microdados* não usam os mesmos rótulos, e essa divergência corta silenciosamente a
prevalência medida pela metade.

Os microdados aplicam um único esquema de rótulos (`Risco de sobrepeso, Sobrepeso, Obesidade`)
para todas as crianças e adolescentes. Os relatórios oficiais usam esquemas por faixa etária.
Para 5–10 anos e adolescentes, os rótulos estão **deslocados em uma faixa**:

| Rótulo do microdado   | Significado oficial (5–10 anos e adolescentes)   |
| ---------------------- | ------------------------------------------------- |
| `Risco de sobrepeso` | **Sobrepeso** ← conta como excesso de peso |
| `Sobrepeso`          | Obesidade                                         |
| `Obesidade`          | Obesidade grave                                   |

Definir excesso de peso como `Sobrepeso + Obesidade` para todos — a leitura intuitiva — só é
correto **para 0–5 anos**. Para o restante, descarta a maior faixa de excesso. O custo não é
sutil: a prevalência de adolescentes em 2023 sai **7,0% em vez de 22,6%**, e a geral,
**10,4% em vez de 20,2%**.

Por isso o pipeline aplica uma **regra dependente da faixa etária** em
[`calcular_excesso_peso`](src/tratar_microdados.py):

- **0–5 anos** → `Sobrepeso + Obesidade`
- **5–10 anos e adolescentes** → `Risco de sobrepeso + Sobrepeso + Obesidade`

As duas definições foram validadas faixa a faixa contra os relatórios oficiais do SISVAN de
2023 para o Maranhão, batendo exatamente. O
[`corrigir_excesso_peso.py`](src/corrigir_excesso_peso.py) traz um portão de validação que
**aborta** em vez de gravar números que se afastem dos alvos oficiais. Uma coluna secundária
`excesso_peso_amplo`, que também conta `Risco de sobrepeso` na faixa 0–5, é reportada em
paralelo como análise de sensibilidade.

## Métodos

- **Delineamento** — Estudo ecológico de série temporal com dados secundários.
- **Fonte** — Microdados de estado nutricional do SISVAN, 2014–2023, nos 217 municípios do
  Maranhão; **9.609.650** acompanhamentos de crianças/adolescentes com classificação de IMC.
- **Desfecho** — Excesso de peso (sobrepeso + obesidade) pelo IMC-por-idade, com os pontos de
  corte do SISVAN por faixa etária (ver a armadilha acima).
- **Tendência** — Prevalências anuais e regressão linear (MQO) sobre o ano, no geral e
  estratificada por faixa etária e sexo.
- **Espacial** — Moran global e LISA sobre a prevalência municipal de 2023. Contiguidade
  Queen, pesos padronizados por linha, **9.999 permutações**, semente `numpy` **42**.
- **Regra de denominador** — Município-ano com menos de **100** acompanhamentos é excluído das
  análises municipal e espacial, para manter o ruído de denominador pequeno fora dos mapas.

## Pipeline

```
data/raw/*.zip                     10 ZIPs nacionais do SISVAN (~25 GB, não versionados)
      │
      ├─ 1. inspecionar_zips.py        detecta encoding/separador, perfila colunas
      │
      ├─ 2. tratar_microdados.py       lê ZIPs em streaming → filtra MA → regra de excesso
      │                                por faixa → Parquet parcial por ano → consolida
      │        └─► data/processed/sisvan_ma_2014_2023.parquet   (~19 M linhas, só MA)
      │
      ├─ 3. corrigir_excesso_peso.py   migração one-time + portão de validação contra os
      │                                relatórios oficiais (mantido como registro histórico;
      │                                rodar a etapa 2 do zero já produz a coluna corrigida)
      │
      ├─ 4. analise_temporal.py    ──► tendencia_estadual.{csv,png}, regressao_tendencia.csv
      ├─ 5. analise_municipal.py   ──► prevalencia_municipal.csv, ranking_municipios_2023.csv,
      │                                variacao_municipal_2014_2023.csv
      ├─ 6. analise_espacial.py    ──► 6 mapas (3 de prevalência + 3 LISA, um por camada),
      │                                clusters_lisa.csv, estatisticas_espaciais.txt
      └─ 7. gerar_numeros_resumo.py ─► numeros_para_resumo.txt  (todos os números do resumo)
```

## Como reproduzir

```bash
git clone https://github.com/josevbrito/childhood-obesity-maranhao-spatiotemporal.git
cd childhood-obesity-maranhao-spatiotemporal

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Baixe antes os 10 ZIPs do SISVAN para data/raw/ — veja data/README.md
python src/tratar_microdados.py     # horas; exige ~40 GB de disco livre

python src/analise_temporal.py
python src/analise_municipal.py
python src/analise_espacial.py
python src/gerar_numeros_resumo.py
```

**Todas as saídas em [`resultados/`](resultados/) já estão versionadas**, então dá para
inspecionar, conferir ou replotar os achados sem tocar nos 25 GB de dados brutos.

## Estrutura do repositório

```
├── src/                  # pipeline de análise, na ordem de execução acima
├── resultados/           # todas as saídas: CSVs, mapas, gráficos, estatísticas ✅ versionado
├── resumo/               # resumo submetido (LaTeX + PDF), cego e identificado
├── shared/               # tabela-mestre de municípios e de-para de regiões ✅ versionado
│                         # (ver shared/README.md — a malha geobr de 35 MB é opcional)
└── data/                 # SISVAN bruto + processado — não versionado (ver data/README.md)
```

## Limitações

- O SISVAN cobre a população **acompanhada na Atenção Primária**, majoritariamente de baixa
  renda (em boa parte pela condicionalidade do Bolsa Família). Não é amostra probabilística do
  estado — portanto estas não são prevalências populacionais.
- O número de 2020 provavelmente está inflado por viés de seleção: o volume caiu 40,3%.
- Delineamento ecológico: as associações valem para territórios, não para indivíduos.
- Município-ano com menos de 100 acompanhamentos é excluído, então os municípios com menor
  volume ficam ausentes dos mapas em alguns anos.

## Fonte dos dados

- **Microdados** — SISVAN / Ministério da Saúde, via [https://opendatasus.saude.gov.br/](https://opendatasus.saude.gov.br/)
- **Validação** — Relatórios públicos do SISVAN, [https://sisaps.saude.gov.br/sisvan/relatoriopublico/index](https://sisaps.saude.gov.br/sisvan/relatoriopublico/index)
- **Limites e regiões de saúde** — Tabela-mestre da SES-MA; malha municipal geobr (fallback opcional)

Utiliza exclusivamente dados secundários públicos, agregados e não identificáveis.

## Repositório irmão

📈 [**childhood-obesity-maranhao-forecasting**](https://github.com/josevbrito/childhood-obesity-maranhao-forecasting)
— parte do mesmo Parquet e projeta a prevalência para 2024–2026 com ARIMA e Prophet.

---

<div align="center">

**José Victor Brito Costa**
Secretaria de Estado da Saúde do Maranhão (SES-MA) · Universidade Federal do Maranhão (UFMA)

Submetido ao **II EANAPS** — Eixo 2, Vigilância Alimentar e Nutricional
Resumo completo em [`resumo/`](resumo/)

</div>
