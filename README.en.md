<div align="center">

# 🗺️ Childhood & Adolescent Excess Weight in Maranhão
### A space–time analysis of 9.6 million primary-care records, 2014–2023

<p>
  <a href="README.md"><img alt="Português" src="https://img.shields.io/badge/lang-Portugu%C3%AAs-555555?style=for-the-badge"></a>
  <a href="README.en.md"><img alt="English" src="https://img.shields.io/badge/lang-English-1F6FEB?style=for-the-badge"></a>
</p>

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Status" src="https://img.shields.io/badge/status-complete-success">
  <img alt="Records" src="https://img.shields.io/badge/records-9%2C609%2C650-informational">
  <img alt="Municipalities" src="https://img.shields.io/badge/municipalities-217-informational">
  <img alt="Data" src="https://img.shields.io/badge/data-SISVAN%20%2F%20SUS-005A9C">
  <img alt="Reproducible" src="https://img.shields.io/badge/seed-42%20%7C%209999%20perms-blueviolet">
</p>

**Ecological time-series study · II EANAPS 2026 · Axis 2 — Food and Nutrition Surveillance**

<img src="resultados/mapa_lisa_2023_regionais.png" width="460" alt="LISA clusters of childhood excess weight, Maranhão, 2023">

</div>

---

## What this is

One in five children and adolescents followed by primary care in Maranhão (Brazil) carries
excess weight — and that average hides almost everything that matters. This repository holds
the full, reproducible pipeline behind a study that asks **where** and **in whom** the burden
actually concentrates, using every BMI-for-age record the Brazilian Food and Nutrition
Surveillance System (SISVAN) collected in the state over a decade.

The answer is that the state mean is a poor guide to action: adolescents drove the entire
increase while children slightly improved, and the burden clusters in specific, contiguous
territories rather than spreading evenly.

## Headline findings

| | 2014 | 2023 | Trend |
|---|---|---|---|
| **Overall** | 19.3% | 20.2% | **+0.24 pp/year** (95% CI 0.03–0.45; *p* = 0.030) |
| **Adolescents** | 18.0% | **22.6%** | **+0.64 pp/year** (*p* < 0.001) |
| **Children** | 20.2% | 18.6% | −0.03 pp/year (*p* = 0.78, not significant) |
| **Female** | 18.6% | 20.7% | +0.34 pp/year (*p* = 0.004) |
| **Male** | 21.4% | 19.4% | +0.02 pp/year (*p* = 0.88, not significant) |

- **The adolescent crossover.** In 2014 adolescents were the *least* affected group (18.0%);
  by 2023 they were the *most* affected (22.6%). The lines cross around 2017–2018 — visible in
  the trend chart below. Adolescent girls moved furthest: 18.0% → 23.6% (*p* = 0.0001).
- **A pandemic jump.** Prevalence rose 19.2% → 21.4% between 2019 and 2020 (+2.2 pp), then
  partially receded. Read with care: the volume of records fell 40.3% that year, so selection
  bias is plausible.
- **Space is not random.** Global Moran's *I* = **0.27** (*z* = 6.04; pseudo-*p* = 0.0001),
  meaning high-prevalence municipalities sit next to other high-prevalence municipalities.
- **Hotspots are concrete.** LISA found **25 High-High** municipalities (and 24 Low-Low),
  concentrated in the centre-north — around Bacabal and Pedreiras, and in Chapadinha to the
  northeast. **104 of 217** municipalities sit above the state mean.
- **Most municipalities got worse.** 161 rose, 56 fell, median change **+1.7 pp**.

## Figures

<div align="center">

<img src="resultados/tendencia_estadual.png" width="720" alt="State-level temporal trend by age group and sex, 2014–2023">

*State trend, 2014–2023. Note the adolescent (orange) and child (blue) lines crossing around
2017–2018, and the 2020 discontinuity. Both the conservative and broad definitions are plotted.*

<br>

| Prevalence, 2023 | LISA clusters, 2023 |
|:---:|:---:|
| <img src="resultados/mapa_prevalencia_2023.png" width="330" alt="Choropleth of excess weight prevalence by municipality, 2023"> | <img src="resultados/mapa_lisa_2023.png" width="330" alt="LISA cluster map by municipality, 2023"> |
| Municipal choropleth | High-High / Low-Low clusters |

<br>

<img src="resultados/mapa_prevalencia_2023_regionais.png" width="430" alt="Municipal prevalence with health-region overlay, 2023">

*Each map is also rendered with health-region and health-macro-region overlays — see
[`resultados/`](resultados/).*

</div>

## ⚠️ A methodological trap worth knowing about

**This is the single most important detail in the repository.** SISVAN's public *reports* and
its *microdata* do not use the same labels, and the mismatch silently halves the measured
prevalence.

The microdata files apply one label scheme (`Risco de sobrepeso, Sobrepeso, Obesidade`) to all
children and adolescents. The official reports use age-specific schemes. For ages 5–10 and
adolescents the labels are **shifted by one band**:

| Microdata label | Official meaning (ages 5–10 & adolescents) |
|---|---|
| `Risco de sobrepeso` | **Overweight** ← counts as excess weight |
| `Sobrepeso` | Obesity |
| `Obesidade` | Severe obesity |

Defining excess weight as `Sobrepeso + Obesidade` for everyone — the intuitive reading — is
correct **only for ages 0–5**. For everyone else it discards the largest excess-weight band.
The cost is not subtle: adolescent prevalence for 2023 comes out at **7.0% instead of 22.6%**,
and the overall figure at **10.4% instead of 20.2%**.

This pipeline therefore applies an **age-dependent rule** in
[`calcular_excesso_peso`](src/tratar_microdados.py):

- **Ages 0–5** → `Sobrepeso + Obesidade`
- **Ages 5–10 and adolescents** → `Risco de sobrepeso + Sobrepeso + Obesidade`

Both definitions are validated band-by-band against the official 2023 SISVAN reports for
Maranhão, matching exactly. [`corrigir_excesso_peso.py`](src/corrigir_excesso_peso.py) carries
a hard validation gate that aborts rather than write numbers that drift from the official
targets. A secondary `excesso_peso_amplo` (broad) column, which also counts `Risco de
sobrepeso` for ages 0–5, is reported alongside as a sensitivity analysis.

## Methods

- **Design** — Ecological time-series study of secondary data.
- **Source** — SISVAN nutritional-status microdata, 2014–2023, all 217 municipalities of
  Maranhão; **9,609,650** child/adolescent follow-ups with a valid BMI-for-age classification.
- **Outcome** — Excess weight (overweight + obesity) by BMI-for-age, using SISVAN's
  age-specific cut-offs (see the trap above).
- **Trend** — Annual prevalence plus ordinary-least-squares linear regression on year,
  overall and stratified by age group and sex.
- **Spatial** — Global Moran's *I* and LISA on 2023 municipal prevalence. Queen contiguity,
  row-standardised weights, **9,999 permutations**, `numpy` seed **42**.
- **Denominator rule** — Municipality-years with fewer than **100** follow-ups are excluded
  from municipal and spatial analyses to keep small-denominator noise out of the maps.

## Pipeline

```
data/raw/*.zip                     10 nationwide SISVAN ZIPs (~25 GB, not versioned)
      │
      ├─ 1. inspecionar_zips.py        detect encoding/separator, profile columns
      │
      ├─ 2. tratar_microdados.py       stream ZIPs → filter MA → age-dependent excess-weight
      │                                rule → per-year partial Parquet → consolidate
      │        └─► data/processed/sisvan_ma_2014_2023.parquet   (~19 M rows, MA only)
      │
      ├─ 3. corrigir_excesso_peso.py   one-off migration + validation gate vs official
      │                                reports (kept as a historical record; a fresh run of
      │                                step 2 already produces the corrected column)
      │
      ├─ 4. analise_temporal.py    ──► tendencia_estadual.{csv,png}, regressao_tendencia.csv
      ├─ 5. analise_municipal.py   ──► prevalencia_municipal.csv, ranking_municipios_2023.csv,
      │                                variacao_municipal_2014_2023.csv
      ├─ 6. analise_espacial.py    ──► 6 maps (3 prevalence + 3 LISA, one per boundary layer),
      │                                clusters_lisa.csv, estatisticas_espaciais.txt
      └─ 7. gerar_numeros_resumo.py ─► numeros_para_resumo.txt  (every figure cited in the abstract)
```

## Reproduce it

```bash
git clone https://github.com/josevbrito/childhood-obesity-maranhao-spatiotemporal.git
cd childhood-obesity-maranhao-spatiotemporal

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Fetch the 10 SISVAN ZIPs into data/raw/ first — see data/README.md
python src/tratar_microdados.py     # hours; ~40 GB free disk needed

python src/analise_temporal.py
python src/analise_municipal.py
python src/analise_espacial.py
python src/gerar_numeros_resumo.py
```

**Every output in [`resultados/`](resultados/) is already committed**, so you can inspect,
verify or plot the findings without touching the 25 GB of raw data.

## Repository layout

```
├── src/                  # analysis pipeline, numbered in execution order above
├── resultados/           # all outputs: CSVs, maps, charts, statistics ✅ versioned
├── resumo/               # submitted abstract (LaTeX + PDF), blinded and identified
├── shared/               # municipal master table & health-region de-para ✅ versioned
│                         # (see shared/README.md — the 35 MB geobr mesh is optional)
└── data/                 # raw + processed SISVAN — not versioned (see data/README.md)
```

## Limitations

- SISVAN covers the population **followed by primary care**, skewed toward lower-income
  families (largely Bolsa Família conditionality). It is not a probabilistic sample of the
  state, so these are not population prevalences.
- The 2020 figure is likely inflated by selection bias — record volume dropped 40.3%.
- Ecological design: associations hold for territories, not individuals.
- Municipality-years under 100 follow-ups are excluded, so the sparsest municipalities are
  absent from the maps in some years.

## Data source

- **Microdata** — SISVAN / Ministry of Health, via <https://opendatasus.saude.gov.br/>
- **Validation** — SISVAN public reports, <https://sisaps.saude.gov.br/sisvan/relatoriopublico/index>
- **Boundaries & health regions** — SES-MA master table; geobr municipal mesh (optional fallback)

Only public, aggregated, non-identifiable secondary data is used.

## Companion repository

📈 [**childhood-obesity-maranhao-forecasting**](https://github.com/josevbrito/childhood-obesity-maranhao-forecasting)
— takes the same Parquet forward and projects prevalence to 2024–2026 with ARIMA and Prophet.

---

<div align="center">

**José Victor Brito Costa**
Maranhão State Health Department (SES-MA) · Federal University of Maranhão (UFMA)

Submitted to **II EANAPS** — Axis 2, Food and Nutrition Surveillance
Full abstract in [`resumo/`](resumo/)

</div>
