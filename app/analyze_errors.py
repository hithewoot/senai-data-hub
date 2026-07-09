import pandas as pd
from pathlib import Path

from app.config import CAMINHO_ARQUIVO_ERROS


def analisar_erros(
    caminho_arquivo_erros: str = CAMINHO_ARQUIVO_ERROS,
    caminho_resumo_erros: str = "data/logs/resumo_erros.csv"
):
    """
    Lê o arquivo de erros do ETL e gera um resumo dos erros.

    Agora aceita caminhos personalizados para funcionar com jobs.
    """

    caminho = Path(caminho_arquivo_erros)
    caminho_saida = Path(caminho_resumo_erros)

    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    if not caminho.exists() or caminho.stat().st_size == 0:
        resumo = pd.DataFrame(
            [{"erro": "Nenhum erro encontrado", "quantidade": 0}]
        )

        resumo.to_csv(
            caminho_saida,
            index=False,
            encoding="utf-8-sig"
        )

        print("Nenhum erro encontrado.")
        return

    try:
        df_erros = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    except Exception as erro:
        resumo = pd.DataFrame(
            [{"erro": f"Não foi possível ler arquivo de erros: {erro}", "quantidade": 0}]
        )

        resumo.to_csv(
            caminho_saida,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"Erro ao ler arquivo de erros: {erro}")
        return

    if df_erros.empty or "erro" not in df_erros.columns:
        resumo = pd.DataFrame(
            [{"erro": "Nenhum erro encontrado", "quantidade": 0}]
        )

        resumo.to_csv(
            caminho_saida,
            index=False,
            encoding="utf-8-sig"
        )

        print("Nenhum erro encontrado.")
        return

    lista_erros = []

    for texto_erro in df_erros["erro"]:
        if pd.isna(texto_erro):
            continue

        erros_da_linha = str(texto_erro).split(";")

        for erro in erros_da_linha:
            erro_limpo = erro.strip()

            if erro_limpo:
                lista_erros.append(erro_limpo)

    if not lista_erros:
        resumo = pd.DataFrame(
            [{"erro": "Nenhum erro encontrado", "quantidade": 0}]
        )
    else:
        df_resumo = pd.DataFrame(lista_erros, columns=["erro"])

        resumo = (
            df_resumo
            .value_counts()
            .reset_index(name="quantidade")
            .sort_values(by="quantidade", ascending=False)
        )

    resumo.to_csv(
        caminho_saida,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"Resumo salvo em: {caminho_saida}")


if __name__ == "__main__":
    analisar_erros()