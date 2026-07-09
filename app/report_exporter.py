from pathlib import Path
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)

from app.config import (
    CAMINHO_ARQUIVO_TRATADO,
    CAMINHO_ARQUIVO_ERROS,
    CAMINHO_ARQUIVO_DIAGNOSTICO,
    CAMINHO_LOG_EXECUCOES
)

from app.runtime_config import carregar_configuracao_runtime

from app.export_excel import (
    exportar_relatorio_excel,
    gerar_caminho_relatorio_personalizado,
    ler_csv_com_seguranca
)


def gerar_nome_base_relatorio(config: dict = None) -> str:
    """
    Gera o nome base do relatório a partir da configuração recebida.

    Se não receber configuração, usa o modo antigo por compatibilidade.
    """

    if config is None:
        config = carregar_configuracao_runtime()

    nome_original = config.get("nome_arquivo_original", "")

    if not nome_original:
        caminho_arquivo = config.get("caminho_arquivo", "")
        nome_original = Path(caminho_arquivo).name

    if not nome_original:
        nome_original = "relatorio_etl.xlsx"

    return Path(nome_original).stem


def limitar_texto_pdf(valor, limite: int = 80) -> str:
    """
    Limita textos muito longos para evitar travamento na geração do PDF.
    """

    texto = str(valor)

    if len(texto) > limite:
        return texto[:limite] + "..."

    return texto


def preparar_dataframe_pdf(
    df: pd.DataFrame,
    max_linhas: int = 20,
    max_colunas: int = 6,
    limite_texto: int = 80
) -> pd.DataFrame:
    """
    Prepara uma tabela segura para PDF.
    """

    df = df.copy()

    if df.empty:
        return df

    if len(df.columns) > max_colunas:
        df = df.iloc[:, :max_colunas]

    if len(df) > max_linhas:
        df = df.head(max_linhas)

    for coluna in df.columns:
        df[coluna] = df[coluna].apply(
            lambda valor: limitar_texto_pdf(valor, limite_texto)
        )

    return df


def obter_caminhos_relatorio(
    config_runtime: dict = None,
    caminhos_saida: dict = None
) -> dict:
    """
    Define os caminhos que serão usados para gerar o relatório.

    Se existir caminhos_saida, usa os caminhos do job.
    Caso contrário, usa os caminhos antigos globais.
    """

    if config_runtime is None:
        config_runtime = carregar_configuracao_runtime()

    nome_base = gerar_nome_base_relatorio(config_runtime)
    formato = config_runtime.get("formato_relatorio", "excel")

    if caminhos_saida:
        return {
            "formato": formato,
            "nome_base": nome_base,
            "arquivo_tratado": caminhos_saida["arquivo_tratado"],
            "arquivo_erros": caminhos_saida["arquivo_erros"],
            "arquivo_diagnostico": caminhos_saida["arquivo_diagnostico"],
            "arquivo_resumo_erros": caminhos_saida["arquivo_resumo_erros"],
            "arquivo_log": caminhos_saida["arquivo_log"],
            "arquivo_relatorio": caminhos_saida["arquivo_relatorio"]
        }

    if formato == "csv":
        arquivo_relatorio = Path("data/processed") / f"{nome_base}_RELATORIO_ETL.csv"
    elif formato == "pdf":
        arquivo_relatorio = Path("data/processed") / f"{nome_base}_RELATORIO_ETL.pdf"
    else:
        arquivo_relatorio = Path(gerar_caminho_relatorio_personalizado())

    return {
        "formato": formato,
        "nome_base": nome_base,
        "arquivo_tratado": CAMINHO_ARQUIVO_TRATADO,
        "arquivo_erros": CAMINHO_ARQUIVO_ERROS,
        "arquivo_diagnostico": CAMINHO_ARQUIVO_DIAGNOSTICO,
        "arquivo_resumo_erros": "data/logs/resumo_erros.csv",
        "arquivo_log": CAMINHO_LOG_EXECUCOES,
        "arquivo_relatorio": str(arquivo_relatorio)
    }


def exportar_relatorio_csv(
    config_runtime: dict = None,
    caminhos_saida: dict = None
) -> str:
    """
    Exporta a base tratada principal em CSV.
    """

    caminhos = obter_caminhos_relatorio(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )

    caminho_saida = Path(caminhos["arquivo_relatorio"])
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    df_tratado = ler_csv_com_seguranca(caminhos["arquivo_tratado"])

    df_tratado.to_csv(
        caminho_saida,
        index=False,
        encoding="utf-8-sig"
    )

    return str(caminho_saida)


def exportar_relatorio_pdf(
    config_runtime: dict = None,
    caminhos_saida: dict = None
) -> str:
    print(">>> GERANDO PDF PELO REPORT_EXPORTER NOVO <<<")
    
    """
    Exporta um PDF executivo do processamento ETL.

    Este PDF não tenta imprimir a base inteira, pois bases com muitas colunas
    deixam o documento ilegível. Para análise detalhada, use Excel ou CSV.
    """

    caminhos = obter_caminhos_relatorio(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )

    caminho_saida = Path(caminhos["arquivo_relatorio"])
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    df_tratado = ler_csv_com_seguranca(caminhos["arquivo_tratado"])
    df_erros = ler_csv_com_seguranca(caminhos["arquivo_erros"])
    df_diagnostico = ler_csv_com_seguranca(caminhos["arquivo_diagnostico"])

    total_linhas = len(df_tratado) + len(df_erros)
    linhas_tratadas = len(df_tratado)
    linhas_com_erro = len(df_erros)
    colunas_tratadas = len(df_tratado.columns) if not df_tratado.empty else 0

    if total_linhas > 0:
        percentual_sucesso = round((linhas_tratadas / total_linhas) * 100, 2)
    else:
        percentual_sucesso = 0

    if percentual_sucesso >= 90:
        classificacao = "Excelente"
        interpretacao = "A base apresenta excelente nível de aproveitamento após o tratamento."
    elif percentual_sucesso >= 75:
        classificacao = "Boa"
        interpretacao = "A base apresenta boa condição geral, com alguns pontos que podem ser revisados."
    elif percentual_sucesso >= 50:
        classificacao = "Atenção"
        interpretacao = "A base exige atenção antes do uso em relatórios oficiais ou decisões."
    else:
        classificacao = "Crítica"
        interpretacao = "A base apresenta condição crítica e deve ser revisada antes do uso oficial."

    doc = SimpleDocTemplate(
        str(caminho_saida),
        pagesize=A4,
        rightMargin=34,
        leftMargin=34,
        topMargin=42,
        bottomMargin=42
    )

    estilos = getSampleStyleSheet()
    elementos = []

    titulo = Paragraph(
        "Relatório Executivo ETL - MODELO NOVO",
        estilos["Title"]
    )

    subtitulo = Paragraph(
        "SENAI Data Hub - Resumo executivo do processamento, tratamento e diagnóstico dos dados.",
        estilos["Normal"]
    )

    elementos.append(titulo)
    elementos.append(Spacer(1, 8))
    elementos.append(subtitulo)
    elementos.append(Spacer(1, 18))

    tabela_identificacao = Table(
        [
            ["Campo", "Informação"],
            ["Arquivo processado", limitar_texto_pdf(caminhos["nome_base"], 90)],
            ["Formato do relatório", "PDF Executivo"],
            ["Tipo de processamento", str(config_runtime.get("modo_tratamento", "Não informado")) if config_runtime else "Não informado"],
            ["Observação", "Este documento resume o processamento. Para análise detalhada da base, utilize Excel ou CSV."]
        ],
        colWidths=[150, 350],
        hAlign="LEFT"
    )

    tabela_identificacao.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#164194")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))

    elementos.append(tabela_identificacao)
    elementos.append(Spacer(1, 18))

    elementos.append(Paragraph("Indicadores consolidados", estilos["Heading2"]))
    elementos.append(Spacer(1, 8))

    tabela_indicadores = Table(
        [
            ["Indicador", "Resultado"],
            ["Linhas processadas", str(total_linhas)],
            ["Linhas tratadas", str(linhas_tratadas)],
            ["Linhas com erro", str(linhas_com_erro)],
            ["Colunas tratadas", str(colunas_tratadas)],
            ["Aproveitamento do tratamento", f"{percentual_sucesso}%"],
            ["Classificação", classificacao]
        ],
        colWidths=[220, 280],
        hAlign="LEFT"
    )

    tabela_indicadores.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#164194")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    elementos.append(tabela_indicadores)
    elementos.append(Spacer(1, 18))

    elementos.append(Paragraph("Resumo executivo", estilos["Heading2"]))
    elementos.append(Spacer(1, 8))

    texto_resumo = (
        f"O processamento ETL analisou {total_linhas} registros, com {linhas_tratadas} linhas tratadas "
        f"e {linhas_com_erro} linhas com erro ou necessidade de revisão. O aproveitamento geral do "
        f"tratamento foi de {percentual_sucesso}%, classificado como {classificacao}."
    )

    elementos.append(Paragraph(texto_resumo, estilos["Normal"]))
    elementos.append(Spacer(1, 8))
    elementos.append(Paragraph(interpretacao, estilos["Normal"]))
    elementos.append(Spacer(1, 18))

    elementos.append(Paragraph("Diagnóstico de preenchimento", estilos["Heading2"]))
    elementos.append(Spacer(1, 8))

    if df_diagnostico.empty:
        elementos.append(Paragraph("Nenhum diagnóstico de preenchimento foi localizado.", estilos["Normal"]))
    else:
        colunas_para_exibir = []

        for coluna in [
            "coluna",
            "qtd_preenchidos",
            "qtd_vazios",
            "percentual_preenchido",
            "status_preenchimento"
        ]:
            if coluna in df_diagnostico.columns:
                colunas_para_exibir.append(coluna)

        if not colunas_para_exibir:
            df_diag_pdf = preparar_dataframe_pdf(
                df=df_diagnostico,
                max_linhas=12,
                max_colunas=5,
                limite_texto=55
            )
        else:
            df_diag_pdf = df_diagnostico[colunas_para_exibir].copy()
            df_diag_pdf = preparar_dataframe_pdf(
                df=df_diag_pdf,
                max_linhas=12,
                max_colunas=5,
                limite_texto=55
            )

        dados_diag = [list(df_diag_pdf.columns)] + df_diag_pdf.astype(str).values.tolist()

        tabela_diag = Table(
            dados_diag,
            repeatRows=1,
            colWidths=[210, 80, 70, 90, 100],
            hAlign="LEFT"
        )

        tabela_diag.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D9E2F3")),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))

        elementos.append(tabela_diag)

    elementos.append(Spacer(1, 18))

    elementos.append(Paragraph("Recomendação final", estilos["Heading2"]))
    elementos.append(Spacer(1, 8))

    if linhas_com_erro > 0 or percentual_sucesso < 75:
        recomendacao = (
            "Recomenda-se revisar as linhas com erro e os campos com maior volume de ausência de dados "
            "antes de utilizar a base em relatórios oficiais, painéis gerenciais ou tomada de decisão."
        )
    elif percentual_sucesso < 90:
        recomendacao = (
            "A base pode ser utilizada, mas recomenda-se revisar os principais pontos de atenção para "
            "aumentar a confiabilidade das análises futuras."
        )
    else:
        recomendacao = (
            "A base apresenta bom nível de aproveitamento. Recomenda-se manter rotina periódica de validação "
            "e conferência dos dados."
        )

    elementos.append(Paragraph(recomendacao, estilos["Normal"]))

    doc.build(elementos)

    return str(caminho_saida)


def exportar_relatorio_excel_job(
    config_runtime: dict = None,
    caminhos_saida: dict = None
) -> str:
    """
    Exporta Excel no modo tradicional ou no modo job.
    """

    caminho_excel = exportar_relatorio_excel(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )

    return caminho_excel


def exportar_relatorio_conforme_configuracao(
    config_runtime: dict = None,
    caminhos_saida: dict = None
) -> str:
    """
    Exporta o relatório conforme o formato escolhido.
    """

    if config_runtime is None:
        config_runtime = carregar_configuracao_runtime()

    formato = str(
        config_runtime.get("formato_relatorio", "excel")
    ).lower().strip()

    if formato == "csv":
        return exportar_relatorio_csv(
            config_runtime=config_runtime,
            caminhos_saida=caminhos_saida
        )

    if formato == "pdf":
        return exportar_relatorio_pdf(
            config_runtime=config_runtime,
            caminhos_saida=caminhos_saida
        )

    return exportar_relatorio_excel_job(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )