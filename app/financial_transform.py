import pandas as pd
from datetime import datetime

from app.generic_transform import (
    remover_colunas_vazias,
    remover_linhas_vazias,
    normalizar_nome_coluna,
    criar_colunas_unicas,
    limpar_texto,
    limpar_cpf,
    limpar_agencia,
    limpar_conta,
    converter_valor_monetario,
    extrair_codigo_banco,
    padronizar_banco,
    criar_id_linha,
    criar_status_qualidade
)


def coluna_e_banco(coluna: str) -> bool:
    termos = [
        "banco",
        "dados_bancarios",
        "bancario",
        "instituicao_bancaria",
        "instituicao_financeira"
    ]

    return any(termo in coluna for termo in termos)


def coluna_e_valor(coluna: str) -> bool:
    termos = [
        "valor",
        "pagamento",
        "bolsa",
        "reembolso",
        "auxilio",
        "total"
    ]

    return any(termo in coluna for termo in termos)


def tratar_dataframe_financeiro(df: pd.DataFrame):
    """
    Tratamento especializado para dados bancários e financeiros.
    """

    df = df.copy()

    df = remover_colunas_vazias(df)
    df = remover_linhas_vazias(df)

    colunas_normalizadas = [
        normalizar_nome_coluna(coluna)
        for coluna in df.columns
    ]

    df.columns = criar_colunas_unicas(colunas_normalizadas)

    coluna_banco_encontrada = None

    for coluna in df.columns:

        if "cpf" in coluna:
            df[coluna] = df[coluna].apply(limpar_cpf)

        elif "agencia" in coluna:
            df[coluna] = df[coluna].apply(limpar_agencia)

        elif "conta" in coluna:
            df[coluna] = df[coluna].apply(limpar_conta)

        elif coluna_e_banco(coluna):
            coluna_banco_encontrada = coluna
            df[coluna] = df[coluna].apply(limpar_texto)

        elif coluna_e_valor(coluna):
            df[coluna] = df[coluna].apply(converter_valor_monetario)

        else:
            df[coluna] = df[coluna].apply(limpar_texto)

    if coluna_banco_encontrada:
        df["codigo_banco"] = df[coluna_banco_encontrada].apply(extrair_codigo_banco)
        df["banco_padronizado"] = df[coluna_banco_encontrada].apply(padronizar_banco)

    df = criar_status_qualidade(df)
    df = criar_id_linha(df)

    df["atualizado_em"] = datetime.now()

    df_erros = pd.DataFrame(columns=["erro"])

    return df, df_erros