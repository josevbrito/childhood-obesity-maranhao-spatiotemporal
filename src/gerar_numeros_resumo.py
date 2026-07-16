"""
3.4 — Gera os números-chave para o resumo do trabalho.
Lê as saídas dos scripts anteriores e consolida em um único arquivo de texto.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
PARQUET = Path(__file__).resolve().parents[1] / "data" / "processed" / "sisvan_ma_2014_2023.parquet"


def main():
    linhas = []
    linhas.append("=" * 60)
    linhas.append("NÚMEROS-CHAVE PARA O RESUMO — Trabalho 1")
    linhas.append("Excesso de peso infantojuvenil no Maranhão (2014–2023)")
    linhas.append("=" * 60)

    # --- Denominadores ---
    linhas.append("\n## Denominadores (acompanhamentos de crianças/adolescentes)")
    df = pd.read_parquet(PARQUET, columns=["ano", "classificacao_imc"])
    df = df[df["classificacao_imc"].notna()]
    total = len(df)
    por_ano = df.groupby("ano").size()
    linhas.append(f"Total 2014–2023: {total:,}")
    for ano, n in por_ano.items():
        linhas.append(f"  {ano}: {n:,}")
    del df

    # --- Tendência estadual ---
    linhas.append("\n## Prevalência estadual e tendência")
    tend = pd.read_csv(RESULTADOS / "tendencia_estadual.csv", sep=";")
    reg = pd.read_csv(RESULTADOS / "regressao_tendencia.csv", sep=";")

    prev_2014 = tend[tend["ano"] == 2014]["prev_pct"].values[0]
    prev_2023 = tend[tend["ano"] == 2023]["prev_pct"].values[0]
    prev_amp_2014 = tend[tend["ano"] == 2014]["prev_amplo_pct"].values[0]
    prev_amp_2023 = tend[tend["ano"] == 2023]["prev_amplo_pct"].values[0]

    linhas.append(f"Prevalência (conservador) 2014: {prev_2014:.1f}%")
    linhas.append(f"Prevalência (conservador) 2023: {prev_2023:.1f}%")
    linhas.append(f"Variação: {prev_2023 - prev_2014:+.1f} p.p.")
    linhas.append(f"Prevalência (amplo) 2014: {prev_amp_2014:.1f}%")
    linhas.append(f"Prevalência (amplo) 2023: {prev_amp_2023:.1f}%")
    linhas.append(f"Variação amplo: {prev_amp_2023 - prev_amp_2014:+.1f} p.p.")

    geral_reg = reg[reg["estrato"] == "Geral"].iloc[0]
    linhas.append(f"\nRegressão linear (geral):")
    linhas.append(f"  Coef. anual: {geral_reg['coef_anual_pp']:+.4f} p.p./ano")
    linhas.append(f"  IC95%: [{geral_reg['ic95_inf']:.4f} ; {geral_reg['ic95_sup']:.4f}]")
    linhas.append(f"  p-valor: {geral_reg['p_valor']}")

    # Salto 2020
    prev_2019 = tend[tend["ano"] == 2019]["prev_pct"].values[0]
    prev_2020 = tend[tend["ano"] == 2020]["prev_pct"].values[0]
    salto = prev_2020 - prev_2019
    linhas.append(f"\nSalto pandêmico (2019→2020): {prev_2019:.1f}% → {prev_2020:.1f}% "
                  f"(+{salto:.1f} p.p.)")

    # Estratos
    linhas.append("\nTendência por estrato:")
    for _, row in reg.iterrows():
        linhas.append(
            f"  {row['estrato']:<20s}: {row['prev_2014_pct']:.1f}% → "
            f"{row['prev_2023_pct']:.1f}% (coef={row['coef_anual_pp']:+.4f}, "
            f"p={row['p_valor']:.4f})")

    # --- Análise municipal ---
    linhas.append("\n## Análise municipal")
    rank = pd.read_csv(RESULTADOS / "ranking_municipios_2023.csv", sep=";")
    n_mun = len(rank)
    prev_est = tend[tend["ano"] == 2023]["prev_pct"].values[0]
    n_acima = (rank["prev_pct"] > prev_est).sum()
    linhas.append(f"Municípios com ≥100 acompanhamentos em 2023: {n_mun}")
    linhas.append(f"Prevalência estadual 2023: {prev_est:.1f}%")
    linhas.append(f"Municípios acima da média estadual: {n_acima}/{n_mun}")

    linhas.append(f"\nTop 5 municípios (maior prevalência 2023):")
    for _, row in rank.head(5).iterrows():
        linhas.append(f"  {row['no_municipio']}: {row['prev_pct']:.1f}% (n={int(row['n'])})")

    # Variação
    var_path = RESULTADOS / "variacao_municipal_2014_2023.csv"
    if var_path.exists():
        var = pd.read_csv(var_path, sep=";")
        n_aumento = (var["variacao_pp"] > 0).sum()
        n_reducao = (var["variacao_pp"] < 0).sum()
        mediana_var = var["variacao_pp"].median()
        linhas.append(f"\nVariação 2014→2023:")
        linhas.append(f"  Municípios com aumento: {n_aumento}")
        linhas.append(f"  Municípios com redução: {n_reducao}")
        linhas.append(f"  Variação mediana: {mediana_var:+.1f} p.p.")

    # --- Análise espacial ---
    linhas.append("\n## Análise espacial")
    clusters_path = RESULTADOS / "clusters_lisa.csv"
    if clusters_path.exists():
        clusters = pd.read_csv(clusters_path, sep=";")
        hh = clusters[clusters["cluster"] == "Alto-Alto"]
        ll = clusters[clusters["cluster"] == "Baixo-Baixo"]
        linhas.append(f"Clusters Alto-Alto (hotspots): {len(hh)} municípios")
        if not hh.empty:
            nomes = hh["name_muni"].tolist()
            linhas.append(f"  Municípios: {', '.join(nomes[:10])}"
                          f"{'...' if len(nomes) > 10 else ''}")
        linhas.append(f"Clusters Baixo-Baixo (coldspots): {len(ll)} municípios")
    else:
        linhas.append("Análise espacial não disponível (ver analise_espacial.py)")

    # --- Fim ---
    linhas.append("\n" + "=" * 60)
    linhas.append("Nota: estes números são para construir o resumo.")
    linhas.append("O resumo NÃO deve conter figuras/tabelas (regra do edital).")
    linhas.append("=" * 60)

    texto = "\n".join(linhas)
    print(texto)

    caminho = RESULTADOS / "numeros_para_resumo.txt"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    print(f"\nSalvo: {caminho}")


if __name__ == "__main__":
    main()
