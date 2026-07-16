"""
Etapa 1 — Inspeção do ZIP de microdados do SISVAN (2023).

Abre o ZIP sem extrair tudo, detecta separador/encoding,
lê ~1000 linhas e imprime informações sobre as colunas.
"""

import zipfile
import io
import csv
import pandas as pd
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
ZIP_ALVO = RAW_DIR / "sisvan_estado_nutricional_2023.zip"


def detectar_encoding_e_separador(conteudo_bytes: bytes):
    """Tenta decodificar com latin-1 e utf-8; detecta separador."""
    for enc in ("utf-8", "latin-1"):
        try:
            texto = conteudo_bytes.decode(enc)
            primeira_linha = texto.split("\n", 1)[0]
            # Detectar separador
            for sep in (";", ",", "\t"):
                if sep in primeira_linha:
                    return enc, sep
            return enc, ","
        except UnicodeDecodeError:
            continue
    raise ValueError("Não foi possível decodificar o arquivo.")


def inspecionar():
    print(f"=== Inspecionando: {ZIP_ALVO.name} ===\n")

    with zipfile.ZipFile(ZIP_ALVO, "r") as zf:
        # 1. Listar arquivos internos
        nomes = zf.namelist()
        print(f"Arquivos dentro do ZIP ({len(nomes)}):")
        for n in nomes:
            info = zf.getinfo(n)
            tamanho_mb = info.file_size / (1024 * 1024)
            print(f"  {n}  ({tamanho_mb:.1f} MB descomprimido)")

        # Pegar o arquivo CSV/dados (ignorar diretórios e lixo)
        arquivo_dados = [
            n for n in nomes
            if not n.endswith("/") and not n.startswith("__MACOSX")
        ]
        if not arquivo_dados:
            print("Nenhum arquivo de dados encontrado!")
            return
        nome_csv = arquivo_dados[0]
        print(f"\nArquivo de dados selecionado: {nome_csv}\n")

        # 2. Ler os primeiros ~200 KB para detectar encoding e separador
        with zf.open(nome_csv) as f:
            amostra = f.read(200_000)

        encoding, separador = detectar_encoding_e_separador(amostra)
        print(f"Encoding detectado: {encoding}")
        print(f"Separador detectado: '{separador}'\n")

        # 3. Ler ~1000 linhas com pandas
        with zf.open(nome_csv) as f:
            df = pd.read_csv(
                f,
                sep=separador,
                encoding=encoding,
                nrows=1000,
                low_memory=False,
            )

        # 4. Nomes de coluna
        print(f"Total de colunas: {len(df.columns)}")
        print("Colunas:")
        for i, col in enumerate(df.columns):
            print(f"  [{i:2d}] {col}  (dtype: {df[col].dtype})")

        # 5. Identificar coluna de UF
        print("\n--- Identificação da UF ---")
        possiveis_uf = [c for c in df.columns if "uf" in c.lower() or "estado" in c.lower()]
        if possiveis_uf:
            for col_uf in possiveis_uf:
                vals = df[col_uf].dropna().unique()
                print(f"Coluna '{col_uf}': {len(vals)} valores distintos")
                if len(vals) <= 30:
                    print(f"  Valores: {sorted(vals)}")
        else:
            print("Nenhuma coluna com 'UF' ou 'estado' no nome.")
            # Verificar código de município
            possiveis_mun = [c for c in df.columns if "munic" in c.lower() or "co_mun" in c.lower() or "ibge" in c.lower()]
            if possiveis_mun:
                for col_mun in possiveis_mun:
                    amostra_vals = df[col_mun].dropna().head(10).tolist()
                    print(f"Coluna '{col_mun}' (primeiros 10): {amostra_vals}")

        # 6. Colunas de classificação nutricional
        print("\n--- Colunas de classificação nutricional ---")
        palavras_chave = [
            "imc", "nutri", "classif", "diagn", "peso", "altura",
            "sobrepeso", "obesid", "eutro", "magreza", "estado_nutri"
        ]
        colunas_nutri = [
            c for c in df.columns
            if any(p in c.lower() for p in palavras_chave)
        ]
        if colunas_nutri:
            for col in colunas_nutri:
                vals = df[col].dropna().unique()
                n_uniq = len(vals)
                print(f"\n  '{col}' — {n_uniq} valores distintos, dtype={df[col].dtype}")
                if n_uniq <= 20:
                    print(f"    Valores: {sorted(vals, key=str)}")
        else:
            print("  Nenhuma coluna encontrada com palavras-chave de nutrição.")

        # 7. Colunas de fase da vida / idade / sexo / raça
        print("\n--- Outras colunas relevantes ---")
        for termo in ["fase", "idade", "sexo", "raca", "cor", "povo", "comunidade",
                       "competencia", "ano", "data"]:
            cols = [c for c in df.columns if termo in c.lower()]
            for col in cols:
                vals = df[col].dropna().unique()
                n_uniq = len(vals)
                print(f"  '{col}' — {n_uniq} valores distintos")
                if n_uniq <= 15:
                    print(f"    Valores: {sorted(vals, key=str)}")

        # 8. Primeiras 3 linhas para referência
        print("\n--- Primeiras 3 linhas (transposto) ---")
        print(df.head(3).T.to_string())


if __name__ == "__main__":
    inspecionar()
