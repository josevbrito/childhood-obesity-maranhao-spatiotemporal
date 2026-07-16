"""
Etapa 2 — Pipeline de filtragem e consolidação dos microdados SISVAN.

Lê os ZIPs de 2014 a 2023 (Brasil inteiro, ~15 GB cada), filtra o Maranhão,
mantém apenas colunas relevantes, cria classificação unificada de IMC para
crianças/adolescentes e salva em Parquet + CSV.

Estratégia de memória: processa UM zip por vez, salva Parquet parcial por ano
e ao final combina os Parquets parciais (muito mais leves que os CSVs brutos).
"""

from __future__ import annotations

import gc
import sys
import zipfile
import time
import traceback
from pathlib import Path

import pandas as pd

# === Caminhos ===
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
PARCIAIS_DIR = PROCESSED_DIR / "_parciais"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
PARCIAIS_DIR.mkdir(parents=True, exist_ok=True)

# === Colunas a ler (nomes REAIS do CSV) ===
COLUNAS_USAR = [
    "SG_UF",
    "CO_MUNICIPIO_IBGE",
    "NO_MUNICIPIO",
    "NU_COMPETENCIA",
    "SG_SEXO",
    "DS_FASE_VIDA",
    "DS_RACA_COR",
    "DS_POVO_COMUNIDADE",
    "DS_IMC",
    "CRI. IMC X IDADE",
    "ADO. IMC X IDADE",
    "CO_ESTADO_NUTRI_ADULTO",
    "CO_ESTADO_NUTRI_IDOSO",
    "CO_ESTADO_NUTRI_IMC_SEMGEST",
]

# Renomear para snake_case
RENOMEAR = {
    "SG_UF": "sg_uf",
    "CO_MUNICIPIO_IBGE": "co_municipio_ibge",
    "NO_MUNICIPIO": "no_municipio",
    "NU_COMPETENCIA": "nu_competencia",
    "SG_SEXO": "sg_sexo",
    "DS_FASE_VIDA": "ds_fase_vida",
    "DS_RACA_COR": "ds_raca_cor",
    "DS_POVO_COMUNIDADE": "ds_povo_comunidade",
    "DS_IMC": "ds_imc",
    "CRI. IMC X IDADE": "cri_imc_x_idade",
    "ADO. IMC X IDADE": "ado_imc_x_idade",
    "CO_ESTADO_NUTRI_ADULTO": "co_estado_nutri_adulto",
    "CO_ESTADO_NUTRI_IDOSO": "co_estado_nutri_idoso",
    "CO_ESTADO_NUTRI_IMC_SEMGEST": "co_estado_nutri_imc_semgest",
}

# Fases da vida consideradas "criança" (usam CRI. IMC X IDADE)
FASES_CRIANCA = {
    "MENOR DE 6 MESES",
    "ENTRE 6 MESES A 2 ANOS",
    "ENTRE 2 ANOS A 5 ANOS",
    "ENTRE 5 ANOS A 7 ANOS",
    "ENTRE 7 ANOS A 10 ANOS",
}

# Subgrupos para a regra de excesso de peso dependente da faixa etária.
# IMPORTANTE: o microdado SISVAN rotula a 1ª faixa de excesso (+1 a +2 escore-z)
# como "Risco de sobrepeso" para TODAS as crianças/adolescentes. Validado banda a
# banda contra os relatórios públicos do SISVAN 2023 (MA):
#   - Para CRIANÇA 0–5 anos o relatório oficial também chama essa faixa de
#     "Risco de sobrepeso" e NÃO a conta como excesso (excesso = Sobrepeso +
#     Obesidade).
#   - Para CRIANÇA 5–10 anos e ADOLESCENTE o relatório oficial chama essa mesma
#     faixa de "Sobrepeso" e a CONTA como excesso; nossas "Sobrepeso"/"Obesidade"
#     equivalem a "Obesidade"/"Obesidade grave" oficiais (deslocamento de um
#     rótulo). Logo, para esses grupos excesso = Risco de sobrepeso + Sobrepeso +
#     Obesidade.
FASES_CRIANCA_0_5 = {
    "MENOR DE 6 MESES",
    "ENTRE 6 MESES A 2 ANOS",
    "ENTRE 2 ANOS A 5 ANOS",
}
FASES_CRIANCA_5_10 = {
    "ENTRE 5 ANOS A 7 ANOS",
    "ENTRE 7 ANOS A 10 ANOS",
}


def calcular_excesso_peso(df: pd.DataFrame) -> pd.Series:
    """Excesso de peso (bool) com regra dependente da faixa etária.

    - 0–5 anos:        Sobrepeso + Obesidade  (NÃO inclui "Risco de sobrepeso")
    - 5–10 e adolesc.: Risco de sobrepeso + Sobrepeso + Obesidade

    Espera as colunas `ds_fase_vida` e `classificacao_imc`.
    """
    classif = df["classificacao_imc"]
    fase = df["ds_fase_vida"]
    eh_0_5 = fase.isin(FASES_CRIANCA_0_5)
    eh_5_10_ou_ado = fase.isin(FASES_CRIANCA_5_10) | (fase == "ADOLESCENTE")

    excesso = pd.Series(False, index=df.index)
    excesso.loc[eh_0_5] = classif.loc[eh_0_5].isin({"Sobrepeso", "Obesidade"})
    excesso.loc[eh_5_10_ou_ado] = classif.loc[eh_5_10_ou_ado].isin(
        {"Risco de sobrepeso", "Sobrepeso", "Obesidade"}
    )
    return excesso

CHUNKSIZE = 500_000


def listar_zips():
    """Retorna lista ordenada dos ZIPs de microdados em data/raw/."""
    zips = sorted(RAW_DIR.glob("sisvan_estado_nutricional_*.zip"))
    return [z for z in zips if "Zone.Identifier" not in z.name]


def tratar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Renomeia colunas, converte tipos, cria classificação unificada."""
    df = df.rename(columns=RENOMEAR)

    # Extrair ano da competência
    df["ano"] = df["nu_competencia"].astype(str).str[:4].astype(int)

    # Converter IMC: trocar vírgula por ponto
    df["ds_imc"] = (
        df["ds_imc"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )
    df["ds_imc"] = pd.to_numeric(df["ds_imc"], errors="coerce")

    # Classificação unificada de IMC para crianças/adolescentes
    eh_crianca = df["ds_fase_vida"].isin(FASES_CRIANCA)
    eh_adolescente = df["ds_fase_vida"] == "ADOLESCENTE"

    df["classificacao_imc"] = None
    df.loc[eh_crianca, "classificacao_imc"] = df.loc[eh_crianca, "cri_imc_x_idade"]
    df.loc[eh_adolescente, "classificacao_imc"] = df.loc[eh_adolescente, "ado_imc_x_idade"]

    # Excesso de peso (regra OFICIAL, dependente da faixa etária — ver
    # calcular_excesso_peso e a nota em FASES_CRIANCA_5_10)
    df["excesso_peso"] = calcular_excesso_peso(df)

    # Legado (DEFINIÇÃO ANTIGA, INCORRETA para 5–10 e adolescente): Sobrepeso +
    # Obesidade para todos. Mantido apenas para auditoria da divergência.
    df["excesso_peso_legado"] = df["classificacao_imc"].isin({"Sobrepeso", "Obesidade"})

    # Excesso de peso amplo: inclui Risco de sobrepeso em todas as faixas
    df["excesso_peso_amplo"] = df["classificacao_imc"].isin(
        {"Sobrepeso", "Obesidade", "Risco de sobrepeso"}
    )

    return df


def processar_e_salvar_zip(caminho_zip: Path) -> dict | None:
    """Lê um ZIP, filtra MA em chunks, trata e salva Parquet parcial.
    Retorna dict com estatísticas ou None se falhou."""
    ano_arquivo = caminho_zip.stem.split("_")[-1]
    parquet_parcial = PARCIAIS_DIR / f"sisvan_ma_{ano_arquivo}.parquet"

    # Pular se já processado (permite retomar execução interrompida)
    if parquet_parcial.exists():
        print(f"\n  [{ano_arquivo}] Parquet parcial já existe, pulando leitura do ZIP.")
        df = pd.read_parquet(parquet_parcial)
        stats = {
            "ano": ano_arquivo,
            "total_ma": len(df),
            "total_brasil": "?? (pré-processado)",
        }
        del df
        return stats

    print(f"\n{'='*60}", flush=True)
    print(f"Processando: {caminho_zip.name} (ano {ano_arquivo})", flush=True)
    print(f"{'='*60}", flush=True)

    try:
        with zipfile.ZipFile(caminho_zip, "r") as zf:
            csvs = [n for n in zf.namelist()
                    if n.endswith(".csv") and not n.startswith("__MACOSX")]
            if not csvs:
                print(f"  AVISO: nenhum CSV encontrado em {caminho_zip.name}",
                      flush=True)
                return None
            nome_csv = csvs[0]
            print(f"  Arquivo interno: {nome_csv}", flush=True)

            partes = []
            total_brasil = 0
            total_ma = 0

            with zf.open(nome_csv) as f:
                leitor = pd.read_csv(
                    f,
                    sep=";",
                    encoding="latin-1",
                    usecols=COLUNAS_USAR,
                    chunksize=CHUNKSIZE,
                    low_memory=False,
                    dtype={"CO_MUNICIPIO_IBGE": str, "NU_COMPETENCIA": str},
                )
                for i, chunk in enumerate(leitor):
                    total_brasil += len(chunk)
                    ma = chunk[chunk["SG_UF"] == "MA"]
                    if not ma.empty:
                        partes.append(ma)
                        total_ma += len(ma)
                    del chunk
                    if (i + 1) % 10 == 0:
                        print(f"    chunk {i+1}: {total_brasil:,} lidos, "
                              f"{total_ma:,} MA até agora", flush=True)

            print(f"  Total Brasil: {total_brasil:,} | Total MA: {total_ma:,}",
                  flush=True)

            if not partes:
                print(f"  AVISO: nenhum registro do MA em {ano_arquivo}", flush=True)
                return None

            # Concatenar só o MA deste ano, tratar e salvar
            df_ano = pd.concat(partes, ignore_index=True)
            del partes
            gc.collect()

            df_ano = tratar_dataframe(df_ano)

            print(f"  Salvando Parquet parcial: {parquet_parcial.name} "
                  f"({len(df_ano):,} linhas)", flush=True)
            df_ano.to_parquet(parquet_parcial, index=False, engine="pyarrow")

            stats = {
                "ano": ano_arquivo,
                "total_ma": total_ma,
                "total_brasil": total_brasil,
            }

            del df_ano
            gc.collect()
            return stats

    except (zipfile.BadZipFile, Exception) as e:
        print(f"  ERRO ao processar {caminho_zip.name}: {e}", flush=True)
        traceback.print_exc()
        return None


def combinar_parciais_e_gerar_resumo():
    """Lê os Parquets parciais, combina, salva consolidado e gera resumo."""
    parciais = sorted(PARCIAIS_DIR.glob("sisvan_ma_*.parquet"))
    print(f"\nCombinando {len(parciais)} Parquets parciais...", flush=True)

    # Ler todos os parciais — cada um tem só o MA de um ano (~centenas de milhares
    # de linhas), muito menor que o CSV bruto do Brasil inteiro
    dfs = [pd.read_parquet(p) for p in parciais]
    df = pd.concat(dfs, ignore_index=True)
    del dfs
    gc.collect()

    print(f"Total consolidado: {len(df):,} linhas", flush=True)

    # Salvar consolidado
    caminho_parquet = PROCESSED_DIR / "sisvan_ma_2014_2023.parquet"
    print(f"Salvando Parquet consolidado: {caminho_parquet}", flush=True)
    df.to_parquet(caminho_parquet, index=False, engine="pyarrow")

    caminho_csv = PROCESSED_DIR / "sisvan_ma_2014_2023.csv"
    print(f"Salvando CSV consolidado: {caminho_csv}", flush=True)
    df.to_csv(caminho_csv, index=False, sep=";", encoding="utf-8")

    # Gerar resumo
    resumo = gerar_resumo(df)
    caminho_resumo = PROCESSED_DIR / "resumo_tratamento.txt"
    with open(caminho_resumo, "w", encoding="utf-8") as f:
        f.write(resumo)

    print(f"\n{resumo}", flush=True)


def gerar_resumo(df: pd.DataFrame) -> str:
    """Gera resumo textual do tratamento."""
    linhas = []
    linhas.append("=" * 60)
    linhas.append("RESUMO DO TRATAMENTO — SISVAN MA 2014–2023")
    linhas.append("=" * 60)
    linhas.append(f"\nTotal de registros MA: {len(df):,}\n")

    # Linhas por ano
    linhas.append("--- Registros por ano ---")
    por_ano = df.groupby("ano").size().sort_index()
    for ano, n in por_ano.items():
        linhas.append(f"  {ano}: {n:>10,}")

    # Distribuição por fase da vida
    linhas.append("\n--- Distribuição por fase da vida ---")
    por_fase = df["ds_fase_vida"].value_counts().sort_index()
    for fase, n in por_fase.items():
        pct = 100 * n / len(df)
        linhas.append(f"  {fase:<30s}: {n:>10,} ({pct:5.1f}%)")

    # Crianças e adolescentes com classificação de IMC
    infantojuvenil = df[df["classificacao_imc"].notna()]
    total_ij = len(infantojuvenil)
    linhas.append(f"\n--- Crianças/adolescentes com classificação IMC: "
                  f"{total_ij:,} ---")

    # % ausentes na classificação (entre crianças+adolescentes)
    fases_alvo = FASES_CRIANCA | {"ADOLESCENTE"}
    total_alvo = len(df[df["ds_fase_vida"].isin(fases_alvo)])
    sem_classif = total_alvo - total_ij
    pct_ausente = 100 * sem_classif / total_alvo if total_alvo > 0 else 0
    linhas.append(f"  Total crianças+adolescentes: {total_alvo:,}")
    linhas.append(f"  Sem classificação IMC: {sem_classif:,} ({pct_ausente:.1f}%)")

    # Prevalência bruta de excesso de peso por ano (sanity check)
    linhas.append("\n--- Prevalência bruta de excesso de peso por ano "
                  "(sanity check) ---")
    linhas.append(f"  {'Ano':<6} {'N':>10} {'Excesso':>10} {'Prev%':>7}  "
                  f"{'Exc.Amplo':>10} {'Prev%':>7}")
    for ano in sorted(infantojuvenil["ano"].unique()):
        sub = infantojuvenil[infantojuvenil["ano"] == ano]
        n = len(sub)
        exc = sub["excesso_peso"].sum()
        exc_a = sub["excesso_peso_amplo"].sum()
        prev = 100 * exc / n if n else 0
        prev_a = 100 * exc_a / n if n else 0
        linhas.append(f"  {ano:<6} {n:>10,} {exc:>10,} {prev:>6.1f}%  "
                      f"{exc_a:>10,} {prev_a:>6.1f}%")

    return "\n".join(linhas)


def main():
    # Forçar flush imediato no stdout (evita buffer quando roda em background)
    sys.stdout.reconfigure(line_buffering=True)

    inicio = time.time()

    zips = listar_zips()
    print(f"ZIPs encontrados: {len(zips)}", flush=True)
    for z in zips:
        print(f"  {z.name}", flush=True)

    descartados = {}

    # FASE 1: processar cada ZIP individualmente e salvar Parquet parcial
    for caminho_zip in zips:
        ano = caminho_zip.stem.split("_")[-1]
        stats = processar_e_salvar_zip(caminho_zip)
        if stats is None:
            descartados[ano] = "ZIP vazio ou corrompido"
        else:
            print(f"  [{ano}] OK — {stats['total_ma']:,} registros MA", flush=True)
        gc.collect()

    # FASE 2: combinar parciais, salvar consolidado e gerar resumo
    combinar_parciais_e_gerar_resumo()

    elapsed = time.time() - inicio
    print(f"\nTempo total: {elapsed / 60:.1f} minutos", flush=True)

    if descartados:
        print("\nZIPs com problema:", flush=True)
        for ano, msg in sorted(descartados.items()):
            print(f"  {ano}: {msg}", flush=True)


if __name__ == "__main__":
    main()
