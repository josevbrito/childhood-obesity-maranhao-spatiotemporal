"""
3.3 — Análise espacial: mapa coroplético e autocorrelação espacial
da prevalência de excesso de peso nos municípios do MA (2023).
Gera 6 mapas: 3 de prevalência e 3 de LISA, cada um com uma camada
de divisão (municípios, regionais de saúde, macrorregiões de saúde).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
np.random.seed(42)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import pandas as pd

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
RESULTADOS.mkdir(parents=True, exist_ok=True)

# Tabela-mestre de municípios, regionais, macrorregiões e geometrias
SHARED = Path(__file__).resolve().parents[1] / "shared"
TB_MUNICIPIOS = SHARED / "tb_municipios_202606081038.csv"
GEOBR_MUNICIPIOS = SHARED / "br_geobr_mapas_municipio.csv"

DENOM_MINIMO = 100


def carregar_prevalencia_2023() -> pd.DataFrame:
    """Lê o ranking de municípios gerado pela análise municipal."""
    csv_path = RESULTADOS / "prevalencia_municipal.csv"
    df = pd.read_csv(csv_path, sep=";")
    df_2023 = df[(df["ano"] == 2023) & (df["n"] >= DENOM_MINIMO)].copy()
    return df_2023


def _parse_geom_tb(row):
    """Converte coordenadas JSON da tabela-mestre em geometria Shapely."""
    import json
    from shapely.geometry import Polygon, MultiPolygon
    try:
        coords = json.loads(row["features_geometry_coordinatesa"])
        tipo = row["features_geometry_typea"]
        if tipo == "Polygon":
            return Polygon(coords[0])
        if tipo == "MultiPolygon":
            return MultiPolygon([Polygon(p[0]) for p in coords])
    except Exception:
        pass
    return None


def _carregar_geobr_ma():
    """Carrega geometrias do geobr CSV filtradas para MA (IBGE7 → geometria)."""
    from shapely import wkt
    if not GEOBR_MUNICIPIOS.exists():
        return {}
    df = pd.read_csv(GEOBR_MUNICIPIOS)
    df = df[df["sigla_uf"] == "MA"]
    mapa = {}
    for _, row in df.iterrows():
        try:
            geom = wkt.loads(row["geometria"])
            mapa[str(row["id_municipio"])] = geom
        except Exception:
            pass
    return mapa


# Limiar: polígonos com menos pontos que isso são considerados truncados.
_PONTOS_MINIMO = 10


def obter_malha_ma():
    """Constrói GeoDataFrame dos municípios do MA a partir da tabela-mestre.

    Geometrias primárias vêm de tb_municipios. Polígonos truncados (poucos
    vértices) são substituídos pela geometria equivalente do geobr.
    """
    import geopandas as gpd

    if not TB_MUNICIPIOS.exists():
        print(f"ERRO: tabela de municípios não encontrada: {TB_MUNICIPIOS}",
              flush=True)
        return None

    print(f"Carregando malha municipal de {TB_MUNICIPIOS.name}...", flush=True)
    df = pd.read_csv(TB_MUNICIPIOS)

    geometrias = [_parse_geom_tb(row) for _, row in df.iterrows()]

    gdf = gpd.GeoDataFrame(df, geometry=geometrias, crs="EPSG:4326")

    # Padronizar nomes de colunas
    gdf = gdf.rename(columns={
        "mun_ibge6": "code_muni_6d",
        "mun_ibge7": "code_muni",
        "mun_municipio": "name_muni",
        "mun_regional": "regiao_saude",
        "mun_macroreg": "macrorregiao_saude",
    })
    gdf["code_muni_6d"] = gdf["code_muni_6d"].astype(str)
    gdf["code_muni"] = gdf["code_muni"].astype(str)

    # Identificar polígonos truncados (poucos vértices) e corrigir com geobr
    def _n_vertices(geom):
        if geom is None:
            return 0
        if hasattr(geom, "geoms"):
            return sum(len(g.exterior.coords) for g in geom.geoms)
        return len(geom.exterior.coords)

    truncados = gdf[gdf.geometry.apply(_n_vertices) < _PONTOS_MINIMO]
    if not truncados.empty:
        geobr_map = _carregar_geobr_ma()
        n_corrigidos = 0
        for idx, row in truncados.iterrows():
            geom_correta = geobr_map.get(row["code_muni"])
            if geom_correta is not None:
                gdf.at[idx, "geometry"] = geom_correta
                n_corrigidos += 1
        nomes = truncados["name_muni"].tolist()
        print(f"Polígonos truncados: {len(truncados)} | "
              f"Corrigidos via geobr: {n_corrigidos}", flush=True)
        print(f"  → {', '.join(nomes)}", flush=True)

    n_validos = gdf.geometry.notna().sum()
    print(f"Municípios com geometria: {n_validos}/{len(gdf)}", flush=True)

    return gdf


def _limpar_fragmentos(gdf_dissolvido):
    """Remove fragmentos costeiros/ilhas pequenas de geometrias dissolvidas.

    Mantém apenas polígonos com mais de 1% da área total de cada grupo,
    evitando que ilhas litorâneas gerem bordas falsas nos mapas.
    """
    from shapely.geometry import MultiPolygon

    for i, row in gdf_dissolvido.iterrows():
        geom = row.geometry
        if not hasattr(geom, "geoms"):
            continue
        area_total = sum(g.area for g in geom.geoms)
        grandes = [g for g in geom.geoms if g.area > area_total * 0.01]
        if len(grandes) == 1:
            gdf_dissolvido.at[i, "geometry"] = grandes[0]
        elif grandes:
            gdf_dissolvido.at[i, "geometry"] = MultiPolygon(grandes)

    return gdf_dissolvido


def dissolver_limites(gdf):
    """Dissolve geometrias por regional e macrorregião de saúde.

    Retorna (limites_regioes, limites_macro).
    """
    limites_regioes = gdf.dissolve(by="regiao_saude").reset_index()
    limites_regioes = _limpar_fragmentos(limites_regioes)

    limites_macro = gdf.dissolve(by="macrorregiao_saude").reset_index()
    limites_macro = _limpar_fragmentos(limites_macro)

    n_regioes = gdf["regiao_saude"].nunique()
    n_macro = gdf["macrorregiao_saude"].nunique()
    print(f"Regiões de saúde: {n_regioes} | Macrorregiões: {n_macro}", flush=True)

    return limites_regioes, limites_macro


def _sobrepor_regionais(ax, limites_regioes):
    """Sobrepõe limites de regiões de saúde com rótulos."""
    if limites_regioes is None:
        return
    limites_regioes.boundary.plot(
        ax=ax, linewidth=1.5, edgecolor="0.2",
        linestyle="--", alpha=0.8,
    )
    for _, row in limites_regioes.iterrows():
        centroid = row.geometry.representative_point()
        txt = ax.annotate(
            row["regiao_saude"],
            xy=(centroid.x, centroid.y),
            fontsize=6, fontweight="bold", ha="center", va="center",
            color="black",
        )
        txt.set_path_effects([
            pe.withStroke(linewidth=2.0, foreground="white"),
        ])


def _sobrepor_macrorregionais(ax, limites_macro):
    """Sobrepõe limites de macrorregiões de saúde com rótulos."""
    if limites_macro is None:
        return
    limites_macro.boundary.plot(
        ax=ax, linewidth=2.2, edgecolor="black", alpha=0.85,
    )
    for _, row in limites_macro.iterrows():
        centroid = row.geometry.representative_point()
        txt = ax.annotate(
            row["macrorregiao_saude"],
            xy=(centroid.x, centroid.y),
            fontsize=9, fontweight="bold", ha="center", va="center",
            color="black",
        )
        txt.set_path_effects([
            pe.withStroke(linewidth=2.5, foreground="white"),
        ])


def mapa_coropletico(gdf, coluna: str, titulo: str, arquivo: str,
                     cmap: str = "YlOrRd", legenda_label: str = "",
                     sobrepor_fn=None):
    """Gera e salva um mapa coroplético.

    sobrepor_fn: callable(ax) opcional que desenha limites sobre o mapa.
    """
    fig, ax = plt.subplots(figsize=(10, 12))
    gdf.plot(
        column=coluna,
        cmap=cmap,
        linewidth=0.3,
        edgecolor="0.5",
        legend=True,
        legend_kwds={"label": legenda_label, "shrink": 0.6},
        missing_kwds={"color": "lightgrey", "label": "Sem dados"},
        ax=ax,
    )
    if sobrepor_fn is not None:
        sobrepor_fn(ax)
    ax.set_title(titulo, fontsize=13, fontweight="bold")
    ax.axis("off")
    fig.tight_layout()
    caminho = RESULTADOS / arquivo
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Salvo: {caminho}", flush=True)


def _mapa_lisa(gdf_valido, titulo: str, arquivo: str, sobrepor_fn=None):
    """Gera e salva um mapa LISA."""
    cores_cluster = {
        "Alto-Alto": "#d7191c",
        "Baixo-Baixo": "#2c7bb6",
        "Alto-Baixo": "#fdae61",
        "Baixo-Alto": "#abd9e9",
        "Não significativo": "#f0f0f0",
    }
    from matplotlib.patches import Patch
    fig, ax = plt.subplots(figsize=(10, 12))
    for cluster, cor in cores_cluster.items():
        sub = gdf_valido[gdf_valido["cluster"] == cluster]
        if not sub.empty:
            sub.plot(ax=ax, color=cor, edgecolor="0.5", linewidth=0.3)
    if sobrepor_fn is not None:
        sobrepor_fn(ax)
    ax.set_title(titulo, fontsize=13, fontweight="bold")
    legend_handles = [Patch(facecolor=cor, edgecolor="0.5", label=cl)
                      for cl, cor in cores_cluster.items()
                      if not gdf_valido[gdf_valido["cluster"] == cl].empty]
    ax.legend(handles=legend_handles, fontsize=9, loc="lower left")
    ax.axis("off")
    fig.tight_layout()
    caminho = RESULTADOS / arquivo
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Salvo: {caminho}", flush=True)


def analise_moran(gdf, coluna: str, limites_regioes=None, limites_macro=None):
    """Calcula I de Moran global e LISA (clusters locais)."""
    try:
        from libpysal.weights import Queen
        from esda.moran import Moran, Moran_Local
    except ImportError as e:
        print(f"AVISO: libs de autocorrelação não disponíveis: {e}", flush=True)
        return None

    # Remover municípios sem dados
    gdf_valido = gdf[gdf[coluna].notna()].copy()
    if len(gdf_valido) < 10:
        print("AVISO: poucos municípios para análise espacial.", flush=True)
        return None

    print(f"Calculando autocorrelação espacial ({len(gdf_valido)} municípios)...",
          flush=True)

    w = Queen.from_dataframe(gdf_valido)
    w.transform = "r"

    y = gdf_valido[coluna].values

    # Moran global (semente fixa via np.random.seed(42) no início do módulo)
    np.random.seed(42)
    moran = Moran(y, w, permutations=9999)
    print(f"\n=== I de Moran global (seed=42, perm=9999) ===")
    print(f"  I = {moran.I:.4f}")
    print(f"  p-valor = {moran.p_sim:.6f}")
    print(f"  z-score = {moran.z_sim:.4f}")

    # LISA (semente re-fixada para reprodutibilidade)
    np.random.seed(42)
    lisa = Moran_Local(y, w, permutations=9999)
    gdf_valido = gdf_valido.copy()
    gdf_valido["lisa_q"] = lisa.q  # quadrante: 1=HH, 2=LH, 3=LL, 4=HL
    gdf_valido["lisa_p"] = lisa.p_sim
    gdf_valido["lisa_sig"] = gdf_valido["lisa_p"] < 0.05

    # Classificar clusters significativos
    labels_q = {1: "Alto-Alto", 2: "Baixo-Alto", 3: "Baixo-Baixo", 4: "Alto-Baixo"}
    gdf_valido["cluster"] = "Não significativo"
    sig = gdf_valido["lisa_sig"]
    gdf_valido.loc[sig, "cluster"] = gdf_valido.loc[sig, "lisa_q"].map(labels_q)

    print("\n=== Clusters LISA (p < 0.05) ===")
    print(gdf_valido[gdf_valido["lisa_sig"]].groupby("cluster").size().to_string())

    # Salvar CSV de clusters
    clusters_df = gdf_valido[["code_muni", "name_muni", coluna, "cluster",
                               "lisa_q", "lisa_p"]].copy()
    clusters_df = clusters_df.sort_values("lisa_p")
    csv_path = RESULTADOS / "clusters_lisa.csv"
    clusters_df.to_csv(csv_path, index=False, sep=";")
    print(f"\nSalvo: {csv_path}")

    # Municípios prioritários (Alto-Alto)
    hh = gdf_valido[gdf_valido["cluster"] == "Alto-Alto"]
    if not hh.empty:
        print(f"\n=== Municípios em cluster Alto-Alto ({len(hh)}) ===")
        print(hh[["name_muni", coluna, "lisa_p"]].to_string(index=False))

    # --- Relatório textual de autocorrelação espacial ---
    _escrever_estatisticas_espaciais(gdf_valido, coluna, moran)

    # 3 mapas LISA: municípios, regionais, macrorregiões
    titulo_base = ("Clusters LISA — Excesso de peso infantojuvenil\n"
                   "Maranhão, 2023")

    _mapa_lisa(gdf_valido, titulo_base,
               "mapa_lisa_2023.png")
    _mapa_lisa(gdf_valido, titulo_base + " — Regionais de saúde",
               "mapa_lisa_2023_regionais.png",
               sobrepor_fn=lambda ax: _sobrepor_regionais(ax, limites_regioes))
    _mapa_lisa(gdf_valido, titulo_base + " — Macrorregiões de saúde",
               "mapa_lisa_2023_macrorregionais.png",
               sobrepor_fn=lambda ax: _sobrepor_macrorregionais(ax, limites_macro))

    # Propagar clusters de volta ao GeoDataFrame original
    if "cluster" not in gdf.columns:
        gdf["cluster"] = "Não significativo"
    gdf.loc[gdf_valido.index, "cluster"] = gdf_valido["cluster"]

    return {
        "moran_I": round(moran.I, 4),
        "moran_p": round(moran.p_sim, 6),
        "n_alto_alto": len(hh),
        "municipios_alto_alto": hh["name_muni"].tolist() if not hh.empty else [],
    }


def _escrever_estatisticas_espaciais(gdf_valido, coluna, moran):
    """Gera estatisticas_espaciais.txt com Moran global e clusters LISA."""
    cont = gdf_valido[gdf_valido["lisa_sig"]].groupby("cluster").size()
    hh = (gdf_valido[gdf_valido["cluster"] == "Alto-Alto"]
          .sort_values("lisa_p"))
    ll = (gdf_valido[gdf_valido["cluster"] == "Baixo-Baixo"]
          .sort_values("lisa_p"))

    linhas = []
    linhas.append("=" * 60)
    linhas.append("ESTATÍSTICAS DE AUTOCORRELAÇÃO ESPACIAL — Trabalho 1")
    linhas.append("Prevalência de excesso de peso infantojuvenil, MA, 2023")
    linhas.append("(Resultado reprodutível: seed=42, permutações=9999)")
    linhas.append("=" * 60)
    linhas.append("")
    linhas.append(f"Municípios incluídos: {len(gdf_valido)} (n >= 100 acomp.)")
    linhas.append("Matriz de vizinhança: Queen (contiguidade)")
    linhas.append("Transformação dos pesos: por linha (row-standardized)")
    linhas.append("Semente aleatória (numpy): 42")
    linhas.append("Nº de permutações: 9999")
    linhas.append("")
    linhas.append("--- Moran I global ---")
    linhas.append(f"  I = {moran.I:.4f}")
    linhas.append(f"  E[I] = {moran.EI:.6f}")
    linhas.append(f"  z-score = {moran.z_sim:.4f}")
    linhas.append(f"  p-valor (pseudo) = {moran.p_sim:.6f}")
    linhas.append("")
    linhas.append("--- Clusters LISA (p < 0,05) ---")
    for rotulo in ["Alto-Alto", "Alto-Baixo", "Baixo-Alto", "Baixo-Baixo"]:
        linhas.append(f"  {rotulo}: {int(cont.get(rotulo, 0))} municípios")
    linhas.append("")
    linhas.append(f"--- Municípios Alto-Alto ({len(hh)}) ---")
    for _, r in hh.iterrows():
        linhas.append(f"  {r['name_muni']}: {r[coluna]:.2f}% (p={r['lisa_p']:.4f})")
    linhas.append("")
    linhas.append(f"--- Municípios Baixo-Baixo ({len(ll)}) ---")
    for _, r in ll.iterrows():
        linhas.append(f"  {r['name_muni']}: {r[coluna]:.2f}% (p={r['lisa_p']:.4f})")
    linhas.append("=" * 60)

    txt_path = RESULTADOS / "estatisticas_espaciais.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    print(f"Salvo: {txt_path}", flush=True)


def estatisticas_regionais(gdf, coluna: str = "prev_pct"):
    """Calcula e salva estatísticas de prevalência por região e macrorregião."""
    if "regiao_saude" not in gdf.columns:
        print("AVISO: coluna regiao_saude ausente, pulando estatísticas regionais.",
              flush=True)
        return

    gdf_valido = gdf[gdf[coluna].notna()].copy()

    # --- Por macrorregião ---
    macro_stats = (
        gdf_valido.groupby("macrorregiao_saude")
        .agg(
            n_municipios=(coluna, "count"),
            prev_media=(coluna, "mean"),
            prev_mediana=(coluna, "median"),
            prev_min=(coluna, "min"),
            prev_max=(coluna, "max"),
            prev_dp=(coluna, "std"),
        )
        .round(2)
        .sort_values("prev_media", ascending=False)
    )

    # Contar clusters Alto-Alto por macrorregião
    if "cluster" in gdf_valido.columns:
        hh_macro = (
            gdf_valido[gdf_valido["cluster"] == "Alto-Alto"]
            .groupby("macrorregiao_saude")
            .size()
            .rename("n_alto_alto")
        )
        bb_macro = (
            gdf_valido[gdf_valido["cluster"] == "Baixo-Baixo"]
            .groupby("macrorregiao_saude")
            .size()
            .rename("n_baixo_baixo")
        )
        macro_stats = macro_stats.join(hh_macro).join(bb_macro).fillna(0)
        macro_stats[["n_alto_alto", "n_baixo_baixo"]] = (
            macro_stats[["n_alto_alto", "n_baixo_baixo"]].astype(int)
        )

    # --- Por região de saúde ---
    reg_stats = (
        gdf_valido.groupby(["macrorregiao_saude", "regiao_saude"])
        .agg(
            n_municipios=(coluna, "count"),
            prev_media=(coluna, "mean"),
            prev_mediana=(coluna, "median"),
            prev_dp=(coluna, "std"),
        )
        .round(2)
        .sort_values("prev_media", ascending=False)
    )

    if "cluster" in gdf_valido.columns:
        hh_reg = (
            gdf_valido[gdf_valido["cluster"] == "Alto-Alto"]
            .groupby(["macrorregiao_saude", "regiao_saude"])
            .size()
            .rename("n_alto_alto")
        )
        reg_stats = reg_stats.join(hh_reg).fillna(0)
        reg_stats["n_alto_alto"] = reg_stats["n_alto_alto"].astype(int)

    # Salvar CSVs
    macro_csv = RESULTADOS / "prevalencia_macrorregiao.csv"
    macro_stats.to_csv(macro_csv, sep=";")
    print(f"Salvo: {macro_csv}")

    reg_csv = RESULTADOS / "prevalencia_regiao_saude.csv"
    reg_stats.to_csv(reg_csv, sep=";")
    print(f"Salvo: {reg_csv}")

    # Imprimir resumo
    print("\n=== Prevalência por macrorregião de saúde ===")
    print(macro_stats.to_string())
    print("\n=== Top 5 regiões de saúde (maior prevalência média) ===")
    print(reg_stats.head(5).to_string())
    print(f"\n=== Bottom 5 regiões de saúde (menor prevalência média) ===")
    print(reg_stats.tail(5).to_string())

    # Salvar resumo textual
    txt_path = RESULTADOS / "estatisticas_regionais.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("ESTATÍSTICAS POR REGIÃO E MACRORREGIÃO DE SAÚDE\n")
        f.write("Prevalência de excesso de peso infantojuvenil, MA, 2023\n")
        f.write("=" * 60 + "\n\n")
        f.write("--- Por macrorregião ---\n")
        f.write(macro_stats.to_string() + "\n\n")
        f.write("--- Por região de saúde (ordenado por prev. média) ---\n")
        f.write(reg_stats.to_string() + "\n")
        f.write("\n" + "=" * 60 + "\n")
    print(f"Salvo: {txt_path}")


def main():
    print("Carregando prevalência municipal 2023...", flush=True)
    prev_2023 = carregar_prevalencia_2023()

    # Obter malha a partir da tabela compartilhada
    malha = obter_malha_ma()
    if malha is None:
        print("Malha não disponível. Pulando mapas e análise espacial.", flush=True)
        return

    # Merge prevalência com geometria (chave: código IBGE 6 dígitos)
    prev_2023["co_municipio_ibge"] = prev_2023["co_municipio_ibge"].astype(str)
    gdf = malha.merge(
        prev_2023[["co_municipio_ibge", "prev_pct", "prev_amplo_pct", "n"]],
        left_on="code_muni_6d",
        right_on="co_municipio_ibge",
        how="left",
    )
    n_com_dados = gdf["prev_pct"].notna().sum()
    n_sem_dados = gdf["prev_pct"].isna().sum()
    print(f"Municípios com dados: {n_com_dados} | Sem dados: {n_sem_dados}")

    # Dissolver limites regionais e macrorregionais
    limites_regioes, limites_macro = dissolver_limites(gdf)

    # 3 mapas coropléticos: municípios, regionais, macrorregiões
    titulo_base = ("Prevalência de excesso de peso em crianças e adolescentes\n"
                   "Maranhão, 2023 (SISVAN)")
    kwargs_prev = dict(coluna="prev_pct", cmap="YlOrRd",
                       legenda_label="Prevalência (%)")

    mapa_coropletico(gdf, titulo=titulo_base,
                     arquivo="mapa_prevalencia_2023.png", **kwargs_prev)
    mapa_coropletico(gdf, titulo=titulo_base + " — Regionais de saúde",
                     arquivo="mapa_prevalencia_2023_regionais.png",
                     sobrepor_fn=lambda ax: _sobrepor_regionais(ax, limites_regioes),
                     **kwargs_prev)
    mapa_coropletico(gdf, titulo=titulo_base + " — Macrorregiões de saúde",
                     arquivo="mapa_prevalencia_2023_macrorregionais.png",
                     sobrepor_fn=lambda ax: _sobrepor_macrorregionais(ax, limites_macro),
                     **kwargs_prev)

    # Autocorrelação espacial (gera 3 mapas LISA internamente)
    resultado_moran = analise_moran(gdf, "prev_pct",
                                    limites_regioes=limites_regioes,
                                    limites_macro=limites_macro)
    if resultado_moran:
        print(f"\nResumo Moran: I={resultado_moran['moran_I']}, "
              f"p={resultado_moran['moran_p']}, "
              f"clusters Alto-Alto={resultado_moran['n_alto_alto']}")

    # Estatísticas por região e macrorregião
    estatisticas_regionais(gdf, "prev_pct")


if __name__ == "__main__":
    main()
