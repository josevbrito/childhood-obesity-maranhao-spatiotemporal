"""
3.1 — Análise de tendência temporal estadual do excesso de peso
em crianças e adolescentes no Maranhão (2014–2023).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import statsmodels.api as sm

PARQUET = Path(__file__).resolve().parents[1] / "data" / "processed" / "sisvan_ma_2014_2023.parquet"
RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
RESULTADOS.mkdir(parents=True, exist_ok=True)

FASES_CRIANCA = {
    "MENOR DE 6 MESES", "ENTRE 6 MESES A 2 ANOS",
    "ENTRE 2 ANOS A 5 ANOS", "ENTRE 5 ANOS A 7 ANOS",
    "ENTRE 7 ANOS A 10 ANOS",
}


def carregar_infantojuvenil() -> pd.DataFrame:
    """Carrega só crianças/adolescentes com classificação de IMC."""
    cols = ["ano", "ds_fase_vida", "sg_sexo", "classificacao_imc",
            "excesso_peso", "excesso_peso_amplo"]
    df = pd.read_parquet(PARQUET, columns=cols)
    return df[df["classificacao_imc"].notna()].copy()


def calc_prevalencia(df: pd.DataFrame, grupo: list[str]) -> pd.DataFrame:
    """Calcula prevalência agrupada por `grupo`."""
    agg = df.groupby(grupo).agg(
        n=("excesso_peso", "size"),
        excesso=("excesso_peso", "sum"),
        excesso_amplo=("excesso_peso_amplo", "sum"),
    ).reset_index()
    agg["prev_pct"] = 100 * agg["excesso"] / agg["n"]
    agg["prev_amplo_pct"] = 100 * agg["excesso_amplo"] / agg["n"]
    return agg


def regressao_tendencia(serie: pd.DataFrame, label: str) -> dict:
    """Regressão linear prev_pct ~ ano. Retorna dict com resultados."""
    X = sm.add_constant(serie["ano"].values)
    y = serie["prev_pct"].values
    modelo = sm.OLS(y, X).fit()
    coef = modelo.params[1]
    ic = modelo.conf_int()[1]
    p = modelo.pvalues[1]
    var_total = serie["prev_pct"].iloc[-1] - serie["prev_pct"].iloc[0]
    return {
        "estrato": label,
        "coef_anual_pp": round(coef, 4),
        "ic95_inf": round(ic[0], 4),
        "ic95_sup": round(ic[1], 4),
        "p_valor": round(p, 6),
        "prev_2014_pct": round(serie["prev_pct"].iloc[0], 2),
        "prev_2023_pct": round(serie["prev_pct"].iloc[-1], 2),
        "variacao_pp": round(var_total, 2),
    }


def classificar_fase(ds_fase_vida: str) -> str:
    if ds_fase_vida in FASES_CRIANCA:
        return "Criança"
    if ds_fase_vida == "ADOLESCENTE":
        return "Adolescente"
    return "Outro"


def main():
    print("Carregando dados...", flush=True)
    df = carregar_infantojuvenil()
    df["grupo_fase"] = df["ds_fase_vida"].map(classificar_fase)

    # --- Prevalência geral por ano ---
    geral = calc_prevalencia(df, ["ano"])
    print("\n=== Prevalência estadual por ano ===")
    print(geral[["ano", "n", "excesso", "prev_pct", "excesso_amplo", "prev_amplo_pct"]].to_string(index=False))

    # --- Estratificações ---
    por_fase = calc_prevalencia(df, ["ano", "grupo_fase"])
    por_sexo = calc_prevalencia(df, ["ano", "sg_sexo"])
    por_fase_sexo = calc_prevalencia(df, ["ano", "grupo_fase", "sg_sexo"])

    # --- Regressões ---
    resultados_reg = []

    # Geral
    resultados_reg.append(regressao_tendencia(geral, "Geral"))

    # Por fase
    for fase in ["Criança", "Adolescente"]:
        sub = por_fase[por_fase["grupo_fase"] == fase].sort_values("ano").reset_index(drop=True)
        resultados_reg.append(regressao_tendencia(sub, fase))

    # Por sexo
    for sexo in ["F", "M"]:
        sub = por_sexo[por_sexo["sg_sexo"] == sexo].sort_values("ano").reset_index(drop=True)
        label = "Feminino" if sexo == "F" else "Masculino"
        resultados_reg.append(regressao_tendencia(sub, label))

    # Por fase × sexo
    for fase in ["Criança", "Adolescente"]:
        for sexo in ["F", "M"]:
            sub = por_fase_sexo[
                (por_fase_sexo["grupo_fase"] == fase) & (por_fase_sexo["sg_sexo"] == sexo)
            ].sort_values("ano").reset_index(drop=True)
            label_sexo = "Fem" if sexo == "F" else "Masc"
            resultados_reg.append(regressao_tendencia(sub, f"{fase} {label_sexo}"))

    df_reg = pd.DataFrame(resultados_reg)
    print("\n=== Tendência (regressão linear) ===")
    print(df_reg.to_string(index=False))

    # Salto de 2020
    prev_2019 = geral[geral["ano"] == 2019]["prev_pct"].values[0]
    prev_2020 = geral[geral["ano"] == 2020]["prev_pct"].values[0]
    salto = prev_2020 - prev_2019
    print(f"\nSalto 2019→2020 (pandemia): {prev_2019:.2f}% → {prev_2020:.2f}% "
          f"(+{salto:.2f} p.p.)")

    # --- Salvar CSV ---
    tendencia = geral.merge(por_fase.pivot_table(
        index="ano", columns="grupo_fase", values="prev_pct"
    ).reset_index(), on="ano", how="left")
    tendencia = tendencia.merge(por_sexo.pivot_table(
        index="ano", columns="sg_sexo", values="prev_pct"
    ).rename(columns={"F": "Feminino", "M": "Masculino"}).reset_index(),
        on="ano", how="left")

    csv_path = RESULTADOS / "tendencia_estadual.csv"
    tendencia.to_csv(csv_path, index=False, sep=";")
    print(f"\nSalvo: {csv_path}")

    reg_path = RESULTADOS / "regressao_tendencia.csv"
    df_reg.to_csv(reg_path, index=False, sep=";")
    print(f"Salvo: {reg_path}")

    # --- Gráfico ---
    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(geral["ano"], geral["prev_pct"], "ko-", linewidth=2,
            markersize=7, label="Geral (conservador)", zorder=5)
    ax.plot(geral["ano"], geral["prev_amplo_pct"], "k--", linewidth=1.5,
            alpha=0.5, label="Geral (amplo)")

    cores_fase = {"Criança": "#2196F3", "Adolescente": "#FF9800"}
    for fase in ["Criança", "Adolescente"]:
        sub = por_fase[por_fase["grupo_fase"] == fase]
        ax.plot(sub["ano"], sub["prev_pct"], "o-", color=cores_fase[fase],
                linewidth=1.5, markersize=5, label=fase)

    cores_sexo = {"F": "#E91E63", "M": "#3F51B5"}
    for sexo, label in [("F", "Feminino"), ("M", "Masculino")]:
        sub = por_sexo[por_sexo["sg_sexo"] == sexo]
        ax.plot(sub["ano"], sub["prev_pct"], "s--", color=cores_sexo[sexo],
                linewidth=1, markersize=4, alpha=0.7, label=label)

    # Marcar 2020
    ax.axvline(2020, color="red", linestyle=":", alpha=0.4, label="Pandemia (2020)")

    ax.set_xlabel("Ano", fontsize=12)
    ax.set_ylabel("Prevalência de excesso de peso (%)", fontsize=12)
    ax.set_title("Tendência temporal do excesso de peso em crianças e adolescentes\n"
                 "Maranhão, 2014–2023 (SISVAN)", fontsize=13, fontweight="bold")
    ax.legend(fontsize=9, loc="upper left")
    ax.set_xticks(range(2014, 2024))
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    png_path = RESULTADOS / "tendencia_estadual.png"
    fig.savefig(png_path, dpi=150)
    plt.close(fig)
    print(f"Salvo: {png_path}")


if __name__ == "__main__":
    main()
