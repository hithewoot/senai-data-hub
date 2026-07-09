import pandas as pd
import unicodedata
import re


def normalizar_texto_detector(texto) -> str:
    """
    Normaliza texto para facilitar a identificação automática.
    """

    texto = str(texto).strip().lower()

    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    texto = re.sub(r"[^a-z0-9]+", "_", texto)
    texto = texto.strip("_")

    return texto


def obter_texto_colunas(df: pd.DataFrame) -> str:
    """
    Junta os nomes das colunas em um texto único.
    """

    colunas = [
        normalizar_texto_detector(coluna)
        for coluna in df.columns
    ]

    return " ".join(colunas)


def contar_termos(texto: str, termos: list) -> int:
    """
    Conta quantos termos aparecem no texto.
    """

    total = 0

    for termo in termos:
        if termo in texto:
            total += 1

    return total


def detectar_tipo_planilha(df: pd.DataFrame) -> str:
    """
    Detecta automaticamente o tipo de planilha com base nas colunas.

    Retorna:
    - financeiro
    - patrimonio
    - pessoas
    - controle_competidores
    - historico_resultados
    - checklist_infraestrutura
    - calendario
    - relatorio_pdf
    - generico
    """

    texto_colunas = obter_texto_colunas(df)

    # =========================
    # FINANCEIRO / BANCÁRIO
    # =========================

    termos_financeiro = [
        "cpf",
        "banco",
        "dados_bancarios",
        "agencia",
        "conta",
        "pix",
        "valor",
        "pagamento",
        "reembolso",
        "bolsa"
    ]

    if contar_termos(texto_colunas, termos_financeiro) >= 4:
        return "financeiro"

    # =========================
    # PATRIMÔNIO / EQUIPAMENTOS
    # =========================

    termos_patrimonio = [
        "plaqueta",
        "patrimonio",
        "equipamento",
        "matricula",
        "colaborador",
        "recebimento",
        "devolucao",
        "termo"
    ]

    if contar_termos(texto_colunas, termos_patrimonio) >= 3:
        return "patrimonio"

    # =========================
    # PESSOAS / COMPETIDORES
    # =========================

    termos_pessoas = [
        "nome",
        "email",
        "telefone",
        "cpf",
        "competidor",
        "modalidade",
        "escola",
        "curso",
        "responsavel"
    ]

    if contar_termos(texto_colunas, termos_pessoas) >= 4:
        return "pessoas"

    # =========================
    # CONTROLE DE COMPETIDORES
    # =========================

    termos_controle = [
        "competidor",
        "modalidade",
        "status",
        "fase",
        "situacao",
        "aprovado",
        "classificado"
    ]

    if contar_termos(texto_colunas, termos_controle) >= 3:
        return "controle_competidores"

    # =========================
    # HISTÓRICO / RESULTADOS
    # =========================

    termos_historico = [
        "ano",
        "competicao",
        "ocupacao",
        "modalidade",
        "resultado",
        "colocacao",
        "medalha",
        "pontuacao",
        "premio"
    ]

    if contar_termos(texto_colunas, termos_historico) >= 4:
        return "historico_resultados"

    # =========================
    # CHECKLIST / INFRAESTRUTURA
    # =========================

    termos_infra = [
        "infraestrutura",
        "concorrente",
        "modalidade",
        "equipamento",
        "pendencia",
        "observacao",
        "status",
        "item"
    ]

    if contar_termos(texto_colunas, termos_infra) >= 4:
        return "checklist_infraestrutura"

    # =========================
    # CALENDÁRIO / CRONOGRAMA
    # =========================

    termos_calendario = [
        "segunda",
        "terca",
        "terça",
        "quarta",
        "quinta",
        "sexta",
        "sabado",
        "sábado",
        "domingo",
        "responsavel"
    ]

    if contar_termos(texto_colunas, termos_calendario) >= 3:
        return "calendario"

    # =========================
    # RELATÓRIO EXTRAÍDO DE PDF
    # =========================

    termos_pdf = [
        "pagina",
        "delegacao",
        "resultado",
        "premio",
        "escala",
        "worldskills"
    ]

    if contar_termos(texto_colunas, termos_pdf) >= 3:
        return "relatorio_pdf"

    return "generico"