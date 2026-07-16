"""
Migração one-time: recomputa a coluna `excesso_peso` aplicando a regra OFICIAL
dependente da faixa etária, nos Parquets parciais e no consolidado.

Motivação: a definição antiga (Sobrepeso + Obesidade para TODOS) subestimava o
excesso em crianças de 5–10 anos e adolescentes, porque o microdado SISVAN rotula
a 1ª faixa de excesso como "Risco de sobrepeso" — que, para essas faixas, é o
"Sobrepeso" oficial. Ver nota em tratar_microdados.calcular_excesso_peso.

NÃO relê os ZIPs brutos (~25 GB): as colunas de classificação já estão no Parquet,
então recomputar a coluna derivada é equivalente ao que o pipeline produziria.

Frugal em memória: processa um Parquet parcial por vez e combina o consolidado em
streaming (pyarrow ParquetWriter), nunca segurando 19 M linhas + cópia Arrow.

Gate de validação: compara a prevalência de 2023 (MA) com os relatórios públicos
do SISVAN. Se algum alvo não bater dentro da tolerância, ABORTA sem escrever nada.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from tratar_microdados import (
    calcular_excesso_peso,
    FASES_CRIANCA_0_5,
    FASES_CRIANCA_5_10,
)

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
PARQUET = PROCESSED_DIR / "sisvan_ma_2014_2023.parquet"
CSV_CONSOLIDADO = PROCESSED_DIR / "sisvan_ma_2014_2023.csv"
PARCIAIS_DIR = PROCESSED_DIR / "_parciais"

# Alvos oficiais (relatórios públicos SISVAN 2023, MA) e tolerância em p.p.
ALVOS_2023 = {
    "0-5": 14.66,
    "5-10": 22.82,
    "adolescente": 22.59,
    "total": 20.16,
}
TOLERANCIA_PP = 0.5


def prevalencia_2023(df: pd.DataFrame) -> dict:
    """Prevalência de excesso (coluna `excesso_peso` já recomputada), ano 2023."""
    d = df[(df["ano"] == 2023) & df["classificacao_imc"].notna()]
    g05 = d[d["ds_fase_vida"].isin(FASES_CRIANCA_0_5)]
    g510 = d[d["ds_fase_vida"].isin(FASES_CRIANCA_5_10)]
    ado = d[d["ds_fase_vida"] == "ADOLESCENTE"]
    pct = lambda s: 100 * s["excesso_peso"].mean()
    return {"0-5": pct(g05), "5-10": pct(g510),
            "adolescente": pct(ado), "total": pct(d)}


def validar(prev: dict) -> bool:
    print("\n--- Gate de validação (2023, MA) ---", flush=True)
    ok = True
    for k, alvo in ALVOS_2023.items():
        diff = abs(prev[k] - alvo)
        marca = "OK" if diff <= TOLERANCIA_PP else "FALHOU"
        if diff > TOLERANCIA_PP:
            ok = False
        print(f"  {k:<12} obtido={prev[k]:6.2f}%  alvo={alvo:6.2f}%  "
              f"|dif|={diff:.2f} pp  [{marca}]", flush=True)
    return ok


def gate() -> bool:
    """Leitura leve (3 colunas) do consolidado para validar antes de escrever."""
    print("Gate: lendo colunas mínimas do consolidado...", flush=True)
    df = pd.read_parquet(
        PARQUET, columns=["ano", "ds_fase_vida", "classificacao_imc"]
    )
    legado_total = 100 * df[(df["ano"] == 2023) & df["classificacao_imc"].notna()][
        "classificacao_imc"].isin({"Sobrepeso", "Obesidade"}).mean()
    df["excesso_peso"] = calcular_excesso_peso(df)
    prev = prevalencia_2023(df)
    print(f"\nPrevalência TOTAL infantojuvenil 2023:")
    print(f"  ANTES (legado):   {legado_total:.2f}%")
    print(f"  DEPOIS (correto): {prev['total']:.2f}%")
    return validar(prev)


def processar_parcial(p: Path) -> None:
    df = pd.read_parquet(p)
    if "excesso_peso_legado" not in df.columns:
        df["excesso_peso_legado"] = df["excesso_peso"]
    df["excesso_peso"] = calcular_excesso_peso(df)
    df.to_parquet(p, index=False, engine="pyarrow")
    del df


def combinar_streaming(parciais: list[Path]) -> None:
    """Reescreve consolidado (Parquet) e CSV lendo um parcial por vez."""
    writer = None
    primeiro_csv = True
    if CSV_CONSOLIDADO.exists():
        CSV_CONSOLIDADO.unlink()
    for p in parciais:
        tabela = pq.read_table(p)
        if writer is None:
            writer = pq.ParquetWriter(PARQUET, tabela.schema)
        writer.write_table(tabela)
        # CSV em append (frugal)
        tabela.to_pandas().to_csv(
            CSV_CONSOLIDADO, mode="w" if primeiro_csv else "a",
            header=primeiro_csv, index=False, sep=";", encoding="utf-8",
        )
        primeiro_csv = False
        del tabela
    if writer is not None:
        writer.close()


def main():
    sys.stdout.reconfigure(line_buffering=True)

    if not gate():
        print("\nABORTADO: validação falhou. Nada foi gravado.", flush=True)
        sys.exit(1)

    parciais = sorted(PARCIAIS_DIR.glob("sisvan_ma_*.parquet"))
    print(f"\nProcessando {len(parciais)} parciais...", flush=True)
    for p in parciais:
        processar_parcial(p)
        print(f"  {p.name} OK", flush=True)

    print("\nCombinando em streaming (Parquet + CSV)...", flush=True)
    combinar_streaming(parciais)
    print(f"Consolidado regravado: {PARQUET}", flush=True)
    print(f"CSV regravado: {CSV_CONSOLIDADO}", flush=True)

    # Conferência final no consolidado já gravado
    df = pd.read_parquet(
        PARQUET, columns=["ano", "ds_fase_vida", "classificacao_imc",
                          "excesso_peso", "excesso_peso_legado"]
    )
    prev = prevalencia_2023(df)
    print("\n--- Conferência pós-gravação ---")
    for k in ALVOS_2023:
        print(f"  {k:<12} {prev[k]:.2f}%")
    print("\nMigração concluída com sucesso.", flush=True)


if __name__ == "__main__":
    main()
