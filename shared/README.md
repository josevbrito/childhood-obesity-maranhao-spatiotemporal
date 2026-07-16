# Shared reference data / Dados de referência

## `tb_municipios_202606081038.csv` — versioned / versionado ✅

**EN** — Master table of the 217 municipalities of Maranhão: IBGE codes (6 and 7 digit),
name, health region (`mun_regional`), health macro-region (`mun_macroreg`) and polygon
geometry. This is the primary geometry source for the choropleth and LISA maps, and the
de-para that assigns each municipality to its SES-MA health region.

**PT** — Tabela-mestre dos 217 municípios do Maranhão: códigos IBGE (6 e 7 dígitos),
nome, região de saúde (`mun_regional`), macrorregião de saúde (`mun_macroreg`) e
geometria de polígono. É a fonte primária de geometria dos mapas coropléticos e LISA, e
o de-para que liga cada município à sua região de saúde da SES-MA.

## `regionais-de-saude.txt` — versioned / versionado ✅

**EN** — Plain-text listing of the 18 health regions and 3 health macro-regions, used to
cross-check the de-para above.

**PT** — Listagem em texto das 18 regiões de saúde e 3 macrorregiões, usada para conferir
o de-para acima.

## `br_geobr_mapas_municipio.csv` — **not versioned / não versionado** ⚠️

**EN** — 35 MB nationwide municipal mesh (`id_municipio, sigla_uf, geometria` as WKT).
It is **optional**: `analise_espacial.py` uses it only as a *fallback* to repair
polygons in `tb_municipios` that come through truncated (fewer than 10 vertices). If the
file is absent the script degrades gracefully — maps still render, but a few
municipalities keep their coarse outline.

**PT** — Malha municipal nacional de 35 MB (`id_municipio, sigla_uf, geometria` em WKT).
É **opcional**: `analise_espacial.py` a usa apenas como *fallback* para corrigir
polígonos de `tb_municipios` que vêm truncados (menos de 10 vértices). Se o arquivo não
existir, o script degrada de forma controlada — os mapas ainda são gerados, mas alguns
municípios ficam com contorno grosseiro.

### How to regenerate / Como regerar

**EN** — Any source giving `id_municipio, sigla_uf, geometria` (WKT) works. Two options:

**PT** — Qualquer fonte que forneça `id_municipio, sigla_uf, geometria` (WKT) serve. Duas opções:

**1. Base dos Dados** — table `br_geobr_mapas.municipio` / tabela `br_geobr_mapas.municipio`:

```python
import basedosdados as bd

df = bd.read_table(
    dataset_id="br_geobr_mapas",
    table_id="municipio",
    billing_project_id="<seu-projeto-gcp>",
)
df.to_csv("shared/br_geobr_mapas_municipio.csv", index=False)
```

**2. geobr** — build an equivalent CSV directly / gere um CSV equivalente direto:

```python
import geobr

gdf = geobr.read_municipality(code_muni="all", year=2020)
out = gdf.rename(columns={"code_muni": "id_municipio", "abbrev_state": "sigla_uf"})
out["geometria"] = out.geometry.to_wkt()
out[["id_municipio", "sigla_uf", "geometria"]].to_csv(
    "shared/br_geobr_mapas_municipio.csv", index=False
)
```
