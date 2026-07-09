import pandas as pd
from datetime import datetime

from app.generic_transform import (
    remover_colunas_vazias,
    remover_linhas_vazias,
    normalizar_nome_coluna,
    criar_colunas_unicas,
    limpar_texto,
    limpar_apenas_numeros,
    criar_id_linha,
    criar_status_qualidade
)


def converter_data_excel(valor):
    """
    Converte datas normais ou números seriais do Excel.
    """

    if pd.isna(valor):
        return pd.NaT

    texto = str(valor).strip()

    if texto == "":
        return pd.NaT

    try:
        numero = float(texto)

        if 20000 <= numero <= 60000:
            return pd.to_datetime(
                numero,
                unit="D",
                origin="1899-12-30"
            )
    except ValueError:
        pass

    return pd.to_datetime(
        valor,
        errors="coerce",
        dayfirst=True
    )


def coluna_e_data(coluna: str) -> bool:
    termos = [
        "data",
        "recebimento",
        "entrega",
        "devolucao",
        "devolução"
    ]

    return any(termo in coluna for termo in termos)


def tratar_dataframe_patrimonio(df: pd.DataFrame):
    """
    Tratamento especializado para patrimônio e entrega de equipamentos.
    """

    df = df.copy()

    df = remover_colunas_vazias(df)
    df = remover_linhas_vazias(df)

    colunas_normalizadas = [
        normalizar_nome_coluna(coluna)
        for coluna in df.columns
    ]

    df.columns = criar_colunas_unicas(colunas_normalizadas)

    for coluna in df.columns:

        if coluna_e_data(coluna):
            df[coluna] = df[coluna].apply(converter_data_excel)

        elif (
            "plaqueta" in coluna
            or "patrimonio" in coluna
            or "patrimônio" in coluna
            or "matricula" in coluna
            or "matrícula" in coluna
        ):
            df[coluna] = df[coluna].apply(limpar_apenas_numeros).astype(str)

        else:
            df[coluna] = df[coluna].apply(limpar_texto)

    df = criar_status_qualidade(df)
    df = criar_id_linha(df)

    df["atualizado_em"] = datetime.now()

    df_erros = pd.DataFrame(columns=["erro"])

    return df, df_erros