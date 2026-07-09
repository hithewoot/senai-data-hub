import pandas as pd


def listar_abas_excel(caminho_arquivo: str) -> list:
    """
    Lista todas as abas de um arquivo Excel.
    """

    arquivo_excel = pd.ExcelFile(
        caminho_arquivo,
        engine="openpyxl"
    )

    return arquivo_excel.sheet_names


def usuario_escolheu_todas_abas(aba_origem: str) -> bool:
    """
    Verifica se o usuário escolheu processar todas as abas.
    """

    aba_origem = str(aba_origem).strip()

    opcoes_todas_abas = [
        "__TODAS_ABAS__",
        "_TODAS_ABAS_",
        "TODAS_ABAS",
        "Todas as abas",
        "Todas as abas do arquivo"
    ]

    return aba_origem in opcoes_todas_abas


def aba_parece_auxiliar(nome_aba: str) -> bool:
    """
    Identifica abas que normalmente são auxiliares e não devem entrar
    automaticamente no tratamento principal.
    """

    nome = str(nome_aba).lower().strip()

    termos_auxiliares = [
        "ajuste",
        "auxiliar",
        "apoio",
        "resumo",
        "dashboard",
        "painel",
        "tabela dinamica",
        "tabela_dinamica",
        "dinamica",
        "dinâmica",
        "grafico",
        "gráfico",
        "modalidade x escola",
        "base auxiliar",
        "base_auxiliar",
        "de_para",
        "lista",
        "validação",
        "validacao",
        "parametro",
        "parâmetro"
    ]

    if nome in ["sheet1", "planilha1", "aba1"]:
        return True

    return any(termo in nome for termo in termos_auxiliares)


def pontuar_aba_principal(nome_aba: str, df: pd.DataFrame) -> int:
    """
    Dá uma pontuação para identificar a aba mais provável como principal.
    """

    nome = str(nome_aba).lower().strip()

    colunas = " ".join([
        str(coluna).lower()
        for coluna in df.columns
    ])

    pontuacao = 0

    # Abas de respostas costumam ser bases principais.
    if "response" in nome or "responses" in nome or "respostas" in nome:
        pontuacao += 30

    if "form responses" in nome:
        pontuacao += 40

    if "wp" in nome:
        pontuacao += 15

    # Aba auxiliar perde pontos.
    if aba_parece_auxiliar(nome_aba):
        pontuacao -= 100

    # Mais linhas geralmente indicam base principal.
    pontuacao += min(len(df), 1000) // 10

    # Colunas típicas de inscrição.
    termos_inscricao = [
        "nome",
        "email",
        "e-mail",
        "telefone",
        "whatsapp",
        "cidade",
        "nascimento",
        "modalidade",
        "ocupação",
        "ocupacao",
        "curso",
        "escola",
        "timestamp"
    ]

    for termo in termos_inscricao:
        if termo in colunas:
            pontuacao += 8

    return pontuacao


def selecionar_aba_principal(abas_com_dados: dict) -> dict:
    """
    Seleciona apenas a aba mais provável como principal.

    Usado para arquivos de inscrição/WorldSkills quando o usuário escolhe
    todas as abas, para evitar duplicidade de dados.
    """

    if not abas_com_dados:
        return {}

    melhor_nome = None
    melhor_df = None
    melhor_pontuacao = None

    for nome_aba, df_aba in abas_com_dados.items():
        pontuacao = pontuar_aba_principal(nome_aba, df_aba)

        if melhor_pontuacao is None or pontuacao > melhor_pontuacao:
            melhor_nome = nome_aba
            melhor_df = df_aba
            melhor_pontuacao = pontuacao

    if melhor_nome is None:
        return {}

    return {
        melhor_nome: melhor_df
    }


def ler_todas_abas_excel(
    caminho_arquivo: str,
    modo_tratamento: str = "generico",
    usar_selecao_inteligente: bool = True
) -> dict:
    """
    Lê todas as abas de um arquivo Excel.

    Regras:
    - Ignora abas vazias.
    - Ignora abas auxiliares.
    - Para WorldSkills/inscrições/automático, seleciona a aba principal.
    """

    abas = pd.read_excel(
        caminho_arquivo,
        sheet_name=None,
        engine="openpyxl"
    )

    abas_com_dados = {}

    for nome_aba, df_aba in abas.items():

        if df_aba.empty:
            continue

        if aba_parece_auxiliar(nome_aba):
            print(f"Aba ignorada por parecer auxiliar: {nome_aba}")
            continue

        df_aba = df_aba.copy()

        # Cria coluna para identificar a origem.
        df_aba["aba_origem"] = nome_aba

        abas_com_dados[nome_aba] = df_aba

    modo = str(modo_tratamento).lower().strip()

    if usar_selecao_inteligente and modo in [
        "automatico",
        "worldskills",
        "pessoas",
        "controle_competidores"
    ]:
        abas_selecionadas = selecionar_aba_principal(abas_com_dados)

        if abas_selecionadas:
            nome_escolhido = list(abas_selecionadas.keys())[0]
            print(f"Aba principal selecionada automaticamente: {nome_escolhido}")
            return abas_selecionadas

    return abas_com_dados


def ler_excel_por_caminho(
    caminho_arquivo: str,
    aba_origem: str,
    modo_tratamento: str = "generico"
) -> pd.DataFrame:
    """
    Lê uma aba específica ou todas as abas de um arquivo Excel.

    Se for todas as abas, aplica seleção inteligente conforme o tipo de planilha.
    """

    if usuario_escolheu_todas_abas(aba_origem):

        abas_com_dados = ler_todas_abas_excel(
            caminho_arquivo=caminho_arquivo,
            modo_tratamento=modo_tratamento,
            usar_selecao_inteligente=True
        )

        if not abas_com_dados:
            return pd.DataFrame()

        df_final = pd.concat(
            list(abas_com_dados.values()),
            ignore_index=True,
            sort=False
        )

        return df_final

    df = pd.read_excel(
        caminho_arquivo,
        sheet_name=aba_origem,
        engine="openpyxl"
    )

    df["aba_origem"] = aba_origem

    return df