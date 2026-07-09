import pandas as pd

from app.data_quality_rules import classificar_coluna_por_regra


def gerar_recomendacao_coluna(
    coluna: str,
    modo_tratamento: str,
    percentual_preenchido: float
):
    """
    Classifica a coluna e gera uma recomendação de qualidade.
    """

    tipo_coluna = classificar_coluna_por_regra(
        nome_coluna=coluna,
        modo_tratamento=modo_tratamento
    )

    if tipo_coluna == "Obrigatória" and percentual_preenchido < 90:
        recomendacao = "Verificar preenchimento obrigatório"

    elif tipo_coluna == "Recomendada" and percentual_preenchido < 70:
        recomendacao = "Campo recomendado com baixo preenchimento"

    elif tipo_coluna == "Opcional":
        recomendacao = "Campo opcional"

    else:
        recomendacao = "OK"

    return tipo_coluna, recomendacao


def diagnosticar_dataframe(
    df: pd.DataFrame,
    modo_tratamento: str = "generico"
) -> pd.DataFrame:
    """
    Diagnostica a base de dados.

    Se existir a coluna aba_origem, o diagnóstico será feito por aba.
    """

    diagnostico = []

    if "aba_origem" in df.columns:

        abas = df["aba_origem"].dropna().unique()

        for nome_aba in abas:

            df_aba = df[df["aba_origem"] == nome_aba]

            for coluna in df_aba.columns:

                total_linhas = len(df_aba)
                qtd_vazios = df_aba[coluna].isna().sum()
                qtd_preenchidos = df_aba[coluna].notna().sum()
                qtd_unicos = df_aba[coluna].nunique(dropna=True)
                tipo_dado = df_aba[coluna].dtype

                if total_linhas > 0:
                    percentual_preenchido = round(
                        (qtd_preenchidos / total_linhas) * 100,
                        2
                    )
                else:
                    percentual_preenchido = 0

                if percentual_preenchido >= 90:
                    status_preenchimento = "Completo"
                elif percentual_preenchido >= 50:
                    status_preenchimento = "Parcial"
                else:
                    status_preenchimento = "Crítico"

                tipo_coluna, recomendacao = gerar_recomendacao_coluna(
                    coluna=coluna,
                    modo_tratamento=modo_tratamento,
                    percentual_preenchido=percentual_preenchido
                )

                diagnostico.append({
                    "aba": nome_aba,
                    "coluna": coluna,
                    "tipo_dado": str(tipo_dado),
                    "qtd_preenchidos": qtd_preenchidos,
                    "qtd_vazios": qtd_vazios,
                    "qtd_unicos": qtd_unicos,
                    "percentual_preenchido": percentual_preenchido,
                    "status_preenchimento": status_preenchimento,
                    "tipo_coluna": tipo_coluna,
                    "recomendacao": recomendacao
                })

    else:

        for coluna in df.columns:

            total_linhas = len(df)
            qtd_vazios = df[coluna].isna().sum()
            qtd_preenchidos = df[coluna].notna().sum()
            qtd_unicos = df[coluna].nunique(dropna=True)
            tipo_dado = df[coluna].dtype

            if total_linhas > 0:
                percentual_preenchido = round(
                    (qtd_preenchidos / total_linhas) * 100,
                    2
                )
            else:
                percentual_preenchido = 0

            if percentual_preenchido >= 90:
                status_preenchimento = "Completo"
            elif percentual_preenchido >= 50:
                status_preenchimento = "Parcial"
            else:
                status_preenchimento = "Crítico"

            tipo_coluna, recomendacao = gerar_recomendacao_coluna(
                coluna=coluna,
                modo_tratamento=modo_tratamento,
                percentual_preenchido=percentual_preenchido
            )

            diagnostico.append({
                "aba": "Aba única",
                "coluna": coluna,
                "tipo_dado": str(tipo_dado),
                "qtd_preenchidos": qtd_preenchidos,
                "qtd_vazios": qtd_vazios,
                "qtd_unicos": qtd_unicos,
                "percentual_preenchido": percentual_preenchido,
                "status_preenchimento": status_preenchimento,
                "tipo_coluna": tipo_coluna,
                "recomendacao": recomendacao
            })

    return pd.DataFrame(diagnostico)