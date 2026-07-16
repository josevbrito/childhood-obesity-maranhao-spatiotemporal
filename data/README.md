# Data / Dados

**EN** — This directory is intentionally empty in version control. The SISVAN raw
microdata (~25 GB across 2014–2023) is public but far too large to distribute here.
The pipeline recreates everything in this folder from the official source.

**PT** — Este diretório é intencionalmente vazio no controle de versão. Os microdados
brutos do SISVAN (~25 GB de 2014 a 2023) são públicos, mas grandes demais para
distribuir aqui. O pipeline recria todo o conteúdo desta pasta a partir da fonte oficial.

## `raw/` — SISVAN microdata / microdados do SISVAN

**EN** — Download one ZIP per year (2014–2023) of *Estado Nutricional* microdata from
the Ministry of Health open-data portal and place them here, named
`sisvan_estado_nutricional_<ANO>.zip`.

**PT** — Baixe um ZIP por ano (2014–2023) dos microdados de *Estado Nutricional* no
portal de dados abertos do Ministério da Saúde e coloque-os aqui, nomeados como
`sisvan_estado_nutricional_<ANO>.zip`.

- Source / Fonte: <https://opendatasus.saude.gov.br/> · SISVAN — Estado Nutricional
- Public reports for validation / Relatórios públicos para validação:
  <https://sisaps.saude.gov.br/sisvan/relatoriopublico/index>

```
data/raw/
├── sisvan_estado_nutricional_2014.zip
├── sisvan_estado_nutricional_2015.zip
├── ...
└── sisvan_estado_nutricional_2023.zip
```

Each ZIP holds a nationwide CSV (~15 GB uncompressed). / Cada ZIP contém um CSV de
abrangência nacional (~15 GB descompactado).

## `processed/` — generated / gerado

**EN** — Produced by `src/tratar_microdados.py`, which streams one ZIP at a time,
filters Maranhão, keeps only the needed columns and writes a per-year partial Parquet
before consolidating. Output: `sisvan_ma_2014_2023.parquet` (~19 M rows, MA only).

**PT** — Produzido por `src/tratar_microdados.py`, que processa um ZIP por vez, filtra o
Maranhão, mantém apenas as colunas necessárias e grava um Parquet parcial por ano antes
de consolidar. Saída: `sisvan_ma_2014_2023.parquet` (~19 M linhas, apenas MA).

> **EN** — Peak memory is bounded by design (chunked reads, one year at a time), but a
> full run still takes hours and needs ~40 GB of free disk for the raw ZIPs.
>
> **PT** — O pico de memória é limitado por construção (leitura em chunks, um ano por
> vez), mas uma execução completa leva horas e exige ~40 GB de disco livre para os ZIPs.
