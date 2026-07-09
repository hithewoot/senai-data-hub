import pandas as pd

from app.auto_detector import detectar_tipo_planilha
from app.generic_transform import tratar_dataframe_generico
from app.transform import tratar_dataframe


try:
    from app.financial_transform import tratar_dataframe_financeiro
except Exception:
    tratar_dataframe_financeiro = None


try:
    from app.patrimony_transform import tratar_dataframe_patrimonio
except Exception:
    tratar_dataframe_patrimonio = None


try:
    from app.people_transform import tratar_dataframe_pessoas
except Exception:
    tratar_dataframe_pessoas = None


try:
    from app.history_transform import tratar_dataframe_historico
except Exception:
    tratar_dataframe_historico = None


try:
    from app.infrastructure_transform import tratar_dataframe_infraestrutura
except Exception:
    tratar_dataframe_infraestrutura = None


try:
    from app.schedule_transform import tratar_dataframe_calendario
except Exception:
    tratar_dataframe_calendario = None


def aplicar_tratamento(
    df: pd.DataFrame,
    modo_tratamento: str
):
    """
    Escolhe qual tratamento aplicar na planilha.
    """

    modo = str(modo_tratamento).strip().lower()

    if modo == "automatico":
        modo_detectado = detectar_tipo_planilha(df)
        print(f"Tipo de planilha detectado automaticamente: {modo_detectado}")
        modo = modo_detectado

    if modo == "worldskills":
        return tratar_dataframe(df)

    if modo == "financeiro":
        if tratar_dataframe_financeiro is not None:
            return tratar_dataframe_financeiro(df)

        return tratar_dataframe_generico(df)

    if modo == "patrimonio":
        if tratar_dataframe_patrimonio is not None:
            return tratar_dataframe_patrimonio(df)

        return tratar_dataframe_generico(df)

    if modo == "pessoas":
        if tratar_dataframe_pessoas is not None:
            return tratar_dataframe_pessoas(df)

        return tratar_dataframe_generico(df)

    if modo == "historico_resultados":
        if tratar_dataframe_historico is not None:
            return tratar_dataframe_historico(df)

        return tratar_dataframe_generico(df)

    if modo == "checklist_infraestrutura":
        if tratar_dataframe_infraestrutura is not None:
            return tratar_dataframe_infraestrutura(df)

        return tratar_dataframe_generico(df)

    if modo in ["calendario", "cronograma"]:
        if tratar_dataframe_calendario is not None:
            return tratar_dataframe_calendario(df)

        return tratar_dataframe_generico(df)

    if modo in [
        "controle_competidores",
        "resultados_modalidade",
        "relatorio_pdf"
    ]:
        return tratar_dataframe_generico(df)

    return tratar_dataframe_generico(df)