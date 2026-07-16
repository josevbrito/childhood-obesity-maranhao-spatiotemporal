"""
3.2 — Prevalência de excesso de peso por município × ano
no Maranhão (2014–2023).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

PARQUET = Path(__file__).resolve().parents[1] / "data" / "processed" / "sisvan_ma_2014_2023.parquet"
RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
RESULTADOS.mkdir(parents=True, exist_ok=True)

# Denominador mínimo para considerar um município num dado ano
DENOM_MINIMO = 100


def carregar_infantojuvenil() -> pd.DataFrame:
    cols = ["ano", "co_municipio_ibge", "no_municipio",
            "classificacao_imc", "excesso_peso", "excesso_peso_amplo"]
    df = pd.read_parquet(PARQUET, columns=cols)
    return df[df["classificacao_imc"].notna()].copy()


def main():
    print("Carregando dados...", flush=True)
    df = carregar_infantojuvenil()

    # --- Prevalência por município × ano ---
    mun_ano = df.groupby(["ano", "co_municipio_ibge", "no_municipio"]).agg(
        n=("excesso_peso", "size"),
        excesso=("excesso_peso", "sum"),
        excesso_amplo=("excesso_peso_amplo", "sum"),
    ).reset_index()
    mun_ano["prev_pct"] = 100 * mun_ano["excesso"] / mun_ano["n"]
    mun_ano["prev_amplo_pct"] = 100 * mun_ano["excesso_amplo"] / mun_ano["n"]

    csv_prev = RESULTADOS / "prevalencia_municipal.csv"
    mun_ano.to_csv(csv_prev, index=False, sep=";")
    print(f"Salvo: {csv_prev}")
    print(f"  Municípios × anos: {len(mun_ano)}")

    # --- Ranking 2023 com filtro de denominador ---
    mun_2023 = mun_ano[
        (mun_ano["ano"] == 2023) & (mun_ano["n"] >= DENOM_MINIMO)
    ].sort_values("prev_pct", ascending=False).reset_index(drop=True)
    mun_2023.index += 1
    mun_2023.index.name = "ranking"

    csv_rank = RESULTADOS / "ranking_municipios_2023.csv"
    mun_2023.to_csv(csv_rank, sep=";")
    print(f"\nSalvo: {csv_rank}")
    print(f"  Municípios com ≥{DENOM_MINIMO} acompanhamentos em 2023: {len(mun_2023)}")

    total_mun_2023 = mun_ano[mun_ano["ano"] == 2023]["co_municipio_ibge"].nunique()
    excluidos = total_mun_2023 - len(mun_2023)
    print(f"  Excluídos por denominador insuficiente: {excluidos}")

    # Top 10 e bottom 10
    print("\n=== Top 10 municípios — maior prevalência em 2023 ===")
    print(mun_2023[["no_municipio", "n", "prev_pct", "prev_amplo_pct"]].head(10).to_string())

    print("\n=== Bottom 10 municípios — menor prevalência em 2023 ===")
    print(mun_2023[["no_municipio", "n", "prev_pct", "prev_amplo_pct"]].tail(10).to_string())

    # --- Variação 2014→2023 ---
    anos_extremos = mun_ano[mun_ano["ano"].isin([2014, 2023])].copy()
    # Filtrar municípios presentes em ambos os anos com denominador mínimo
    anos_extremos = anos_extremos[anos_extremos["n"] >= DENOM_MINIMO]
    pivot = anos_extremos.pivot_table(
        index=["co_municipio_ibge", "no_municipio"],
        columns="ano",
        values="prev_pct",
    ).dropna()

    if not pivot.empty:
        pivot.columns = [f"prev_{int(c)}" for c in pivot.columns]
        pivot = pivot.reset_index()
        pivot["variacao_pp"] = pivot["prev_2023"] - pivot["prev_2014"]
        pivot = pivot.sort_values("variacao_pp", ascending=False)

        print(f"\n=== Variação 2014→2023 (municípios com ≥{DENOM_MINIMO} em ambos os anos: {len(pivot)}) ===")
        print("\nMaior aumento:")
        print(pivot[["no_municipio", "prev_2014", "prev_2023", "variacao_pp"]].head(10).to_string(index=False))
        print("\nMaior redução:")
        print(pivot[["no_municipio", "prev_2014", "prev_2023", "variacao_pp"]].tail(10).to_string(index=False))

        csv_var = RESULTADOS / "variacao_municipal_2014_2023.csv"
        pivot.to_csv(csv_var, index=False, sep=";")
        print(f"\nSalvo: {csv_var}")

        # Estatísticas gerais
        n_alta = (pivot["variacao_pp"] > 0).sum()
        n_queda = (pivot["variacao_pp"] < 0).sum()
        n_estavel = (pivot["variacao_pp"] == 0).sum()
        print(f"\n  Municípios com aumento: {n_alta}")
        print(f"  Municípios com redução: {n_queda}")
        print(f"  Municípios estáveis: {n_estavel}")
        print(f"  Variação mediana: {pivot['variacao_pp'].median():.2f} p.p.")

    # Prevalência estadual em 2023 (para referência)
    prev_est_2023 = 100 * df[df["ano"] == 2023]["excesso_peso"].sum() / len(df[df["ano"] == 2023])
    print(f"\n  Prevalência estadual 2023: {prev_est_2023:.2f}%")
    n_acima_media = (mun_2023["prev_pct"] > prev_est_2023).sum()
    print(f"  Municípios acima da média estadual em 2023: {n_acima_media}/{len(mun_2023)}")


if __name__ == "__main__":
    main()
