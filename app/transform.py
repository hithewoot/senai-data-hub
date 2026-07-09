# Importa a biblioteca pandas.
# Ela será usada para manipular tabelas de dados.
import pandas as pd


# Importa a biblioteca re.
# Ela será usada para trabalhar com padrões de texto, como remover caracteres especiais.
import re


# Importa a biblioteca unicodedata.
# Ela será usada para remover acentos dos nomes das colunas.
import unicodedata


# Importa a data e hora atual.
# Vamos usar isso para registrar quando o dado foi tratado.
from datetime import datetime, date


# Importa configurações criadas no arquivo config.py.
from app.config import MAPA_COLUNAS, COLUNAS_OBRIGATORIAS


def normalizar_texto_simples(valor: str) -> str:
    """
    Essa função transforma textos bagunçados em textos simples.

    Exemplo:
    "E-mail / Canal Oficial de Comunicação"
    vira:
    "e_mail_canal_oficial_de_comunicacao"
    """

    # Converte o valor recebido para texto.
    texto = str(valor)

    # Remove espaços no início e no final.
    texto = texto.strip()

    # Deixa o texto em letras minúsculas.
    texto = texto.lower()

    # Remove os acentos do texto.
    texto = unicodedata.normalize("NFKD", texto)

    # Mantém apenas os caracteres que não são acentos.
    texto = "".join(c for c in texto if not unicodedata.combining(c))

    # Troca tudo que não for letra ou número por "_".
    texto = re.sub(r"[^a-z0-9]+", "_", texto)

    # Remove "_" no início e no final do texto.
    texto = texto.strip("_")

    # Retorna o texto normalizado.
    return texto


def padronizar_nome_colunas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Essa função corrige os nomes das colunas da planilha.

    Ela faz duas coisas:
    1. Normaliza os cabeçalhos.
    2. Usa o MAPA_COLUNAS para trocar nomes longos por nomes simples.
    """

    # Cria uma cópia da base para não alterar a original diretamente.
    df = df.copy()

    # Normaliza todos os nomes das colunas.
    colunas_normalizadas = [
        normalizar_texto_simples(coluna)
        for coluna in df.columns
    ]

    # Aplica os nomes normalizados no DataFrame.
    df.columns = colunas_normalizadas

    # Renomeia as colunas usando o MAPA_COLUNAS.
    df = df.rename(columns=MAPA_COLUNAS)

    # Remove colunas duplicadas, caso o mapeamento gere nomes repetidos.
    df = df.loc[:, ~df.columns.duplicated()]

    # Retorna o DataFrame com colunas padronizadas.
    return df


def limpar_texto(valor) -> str:
    """
    Limpa textos comuns.

    Exemplo:
    "  luiz   fernando  "
    vira:
    "Luiz Fernando"
    """

    # Se o valor estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte o valor para texto.
    texto = str(valor)

    # Remove espaços no início e no final.
    texto = texto.strip()

    # Remove espaços duplicados no meio do texto.
    texto = re.sub(r"\s+", " ", texto)

    # Coloca o texto em formato de título.
    texto = texto.title()

    # Retorna o texto limpo.
    return texto


def limpar_texto_longo(valor) -> str:
    """
    Limpa textos longos, mas sem forçar tudo para formato de título.

    Essa função é melhor para campos como:
    - rotina diária
    - motivo de participação
    - experiência
    """

    # Se o valor estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte para texto.
    texto = str(valor)

    # Remove espaços no começo e no final.
    texto = texto.strip()

    # Remove espaços duplicados.
    texto = re.sub(r"\s+", " ", texto)

    # Retorna o texto limpo.
    return texto


def limpar_email(valor) -> str:
    """
    Padroniza o e-mail.

    Exemplo:
    " ALUNO@GMAIL.COM "
    vira:
    "aluno@gmail.com"
    """

    # Se estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte para texto.
    email = str(valor)

    # Remove espaços no início e no final.
    email = email.strip()

    # Deixa tudo em letra minúscula.
    email = email.lower()

    # Remove espaços internos, caso existam.
    email = email.replace(" ", "")

    # Retorna o e-mail tratado.
    return email


def limpar_telefone(valor) -> str:
    """
    Limpa o telefone, deixando apenas números.

    Exemplo:
    "(81) 99999-9999"
    vira:
    "81999999999"
    """

    # Se estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte para texto.
    telefone = str(valor)

    # Remove tudo que não for número.
    telefone = re.sub(r"\D", "", telefone)

    # Se o Excel trouxe telefone com ".0" no final, isso já será removido acima.
    return telefone


def padronizar_data(valor):
    """
    Converte um valor para data.

    Se não conseguir converter, retorna NaT.
    NaT significa Not a Time, ou seja, data inválida.
    """

    # Usa o pandas para tentar converter o valor em data.
    data = pd.to_datetime(valor, errors="coerce", dayfirst=True)

    # Retorna a data convertida.
    return data


def calcular_idade(data_nascimento):
    """
    Calcula a idade com base na data de nascimento.
    """

    # Se a data de nascimento for inválida, retorna vazio.
    if pd.isna(data_nascimento):
        return None

    # Pega a data de hoje.
    hoje = date.today()

    # Calcula a idade base.
    idade = hoje.year - data_nascimento.year

    # Verifica se a pessoa ainda não fez aniversário este ano.
    ainda_nao_fez_aniversario = (
        hoje.month,
        hoje.day
    ) < (
        data_nascimento.month,
        data_nascimento.day
    )

    # Se ainda não fez aniversário, diminui 1 ano.
    if ainda_nao_fez_aniversario:
        idade = idade - 1

    # Retorna a idade calculada.
    return idade


def extrair_codigo_modalidade(valor) -> str:
    """
    Tenta extrair o código da modalidade.

    Exemplo:
    "02 - ICT Network Infrastructure"
    retorna:
    "02"
    """

    # Se estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte para texto.
    texto = str(valor)

    # Procura dois números no começo do texto.
    resultado = re.search(r"\b\d{1,2}\b", texto)

    # Se encontrar, retorna o código com dois dígitos.
    if resultado:
        return resultado.group().zfill(2)

    # Se não encontrar, retorna vazio.
    return ""


def extrair_nome_modalidade(valor) -> str:
    """
    Tenta limpar o nome da modalidade.

    Exemplo:
    "02 - ICT Network Infrastructure"
    retorna:
    "ICT Network Infrastructure"
    """

    # Se estiver vazio, retorna texto vazio.
    if pd.isna(valor):
        return ""

    # Converte para texto.
    texto = str(valor).strip()

    # Remove código no começo, quando existir.
    texto = re.sub(r"^\d{1,2}\s*[-–—]\s*", "", texto)

    # Remove espaços duplicados.
    texto = re.sub(r"\s+", " ", texto)

    # Retorna a modalidade limpa.
    return texto


def validar_email(email: str) -> bool:
    """
    Valida se o e-mail tem um formato básico correto.
    """

    # Se o e-mail estiver vazio, retorna falso.
    if not email:
        return False

    # Expressão simples para validar e-mail.
    padrao = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    # Retorna True se o e-mail seguir o padrão.
    return re.match(padrao, email) is not None


def criar_id_inscricao(row, indice: int) -> str:
    """
    Cria um ID único para cada inscrição.

    O ID será formado por:
    data + três letras do nome + código da modalidade + número da linha.
    """

    # Verifica se a data de inscrição é válida.
    if pd.notna(row["data_inscricao"]):
        data_formatada = row["data_inscricao"].strftime("%Y%m%d")
    else:
        data_formatada = "SEM_DATA"

    # Pega as três primeiras letras do nome.
    nome = str(row["nome_completo"])[:3].upper()

    # Pega o código da modalidade.
    codigo = str(row["codigo_modalidade"])

    # Se não tiver código, usa "MOD".
    if codigo == "":
        codigo = "MOD"

    # Cria o ID final.
    id_inscricao = f"{data_formatada}-{nome}-{codigo}-{indice:04d}"

    # Retorna o ID.
    return id_inscricao


def tratar_dataframe(df: pd.DataFrame):
    """
    Função principal de tratamento.

    Ela recebe a base bruta e devolve:
    1. df_tratado: dados válidos e limpos.
    2. df_erros: dados com problema.
    """

    # Cria uma cópia da base original.
    df = df.copy()

    # Remove linhas totalmente vazias.
    # Essa limpeza remove linhas em que todas as colunas estão vazias.
    df = df.dropna(how="all")

    # Padroniza os nomes das colunas.
    # Primeiro precisamos padronizar as colunas para saber quais são os campos principais.
    df = padronizar_nome_colunas(df)

    # Lista de campos principais da inscrição.
    # Se todos esses campos estiverem vazios, a linha não representa uma inscrição real.
    campos_principais = [
        "data_inscricao",
        "nome_completo",
        "email",
        "telefone",
        "data_nascimento",
        "modalidade"
    ]

    # Garante que vamos analisar apenas campos principais que realmente existem na base.
    campos_existentes = [
        campo for campo in campos_principais
        if campo in df.columns
    ]

    # Remove linhas em que todos os campos principais estão vazios.
    # Isso evita que linhas quase vazias sejam jogadas para o arquivo de erro.
    df = df.dropna(
        subset=campos_existentes,
        how="all"
    )

    # Cria uma lista para guardar erros gerais.
    erros_gerais = []

    # Verifica se as colunas obrigatórias existem.
    for coluna in COLUNAS_OBRIGATORIAS:

        # Se alguma coluna obrigatória não existir, registra erro.
        if coluna not in df.columns:
            erros_gerais.append(f"Coluna obrigatória ausente: {coluna}")

    # Se houver erro geral, o processo para aqui.
    if erros_gerais:
        df_erros = pd.DataFrame({"erro": erros_gerais})
        return pd.DataFrame(), df_erros

    # Cria colunas opcionais se elas não existirem na planilha.
    colunas_opcionais = [
        "cidade",
        "situacao_escolar",
        "curso_tecnico_status",
        "escola_senai",
        "outra_instituicao",
        "curso_tecnico",
        "participou_projetos",
        "experiencia",
        "disponibilidade_diaria",
        "rotina_diaria",
        "motivo_participacao",
        "conta_escola",
        "apto_idade"
    ]

    # Percorre cada coluna opcional.
    for coluna in colunas_opcionais:

        # Se a coluna não existir, cria ela vazia.
        if coluna not in df.columns:
            df[coluna] = ""

    # Padroniza a data de inscrição.
    df["data_inscricao"] = df["data_inscricao"].apply(padronizar_data)

    # Padroniza a data de nascimento.
    df["data_nascimento"] = df["data_nascimento"].apply(padronizar_data)

    # Limpa o nome completo.
    df["nome_completo"] = df["nome_completo"].apply(limpar_texto)

    # Limpa o e-mail.
    df["email"] = df["email"].apply(limpar_email)

    # Limpa o telefone.
    df["telefone"] = df["telefone"].apply(limpar_telefone)

    # Limpa a cidade.
    df["cidade"] = df["cidade"].apply(limpar_texto)

    # Limpa a situação escolar.
    df["situacao_escolar"] = df["situacao_escolar"].apply(limpar_texto)

    # Limpa a modalidade.
    df["modalidade"] = df["modalidade"].apply(limpar_texto_longo)

    # Extrai o código da modalidade.
    df["codigo_modalidade"] = df["modalidade"].apply(extrair_codigo_modalidade)

    # Extrai o nome da modalidade.
    df["nome_modalidade"] = df["modalidade"].apply(extrair_nome_modalidade)

    # Limpa o status do curso técnico.
    df["curso_tecnico_status"] = df["curso_tecnico_status"].apply(limpar_texto_longo)

    # Limpa a escola SENAI.
    df["escola_senai"] = df["escola_senai"].apply(limpar_texto)

    # Limpa a outra instituição.
    df["outra_instituicao"] = df["outra_instituicao"].apply(limpar_texto)

    # Limpa o nome do curso técnico.
    df["curso_tecnico"] = df["curso_tecnico"].apply(limpar_texto)

    # Limpa informação sobre participação em projetos.
    df["participou_projetos"] = df["participou_projetos"].apply(limpar_texto)

    # Limpa experiência.
    df["experiencia"] = df["experiencia"].apply(limpar_texto_longo)

    # Limpa disponibilidade diária.
    df["disponibilidade_diaria"] = df["disponibilidade_diaria"].apply(limpar_texto_longo)

    # Limpa rotina diária.
    df["rotina_diaria"] = df["rotina_diaria"].apply(limpar_texto_longo)

    # Limpa motivo de participação.
    df["motivo_participacao"] = df["motivo_participacao"].apply(limpar_texto_longo)

    # Limpa conta escola.
    df["conta_escola"] = df["conta_escola"].apply(limpar_email)

    # Limpa apto idade.
    df["apto_idade"] = df["apto_idade"].apply(limpar_texto)

    # Calcula idade.
    df["idade"] = df["data_nascimento"].apply(calcular_idade)

    # Cria coluna de erro por linha.
    df["erro"] = ""

    # Marca erro quando a data de inscrição estiver inválida.
    df.loc[df["data_inscricao"].isna(), "erro"] += "Data de inscrição inválida; "

    # Marca erro quando o nome estiver vazio.
    df.loc[df["nome_completo"] == "", "erro"] += "Nome completo vazio; "

    # Marca erro quando o e-mail estiver vazio.
    df.loc[df["email"] == "", "erro"] += "E-mail vazio; "

    # Marca erro quando o e-mail tiver formato inválido.
    df.loc[~df["email"].apply(validar_email), "erro"] += "E-mail inválido; "

    # Marca erro quando telefone estiver vazio.
    df.loc[df["telefone"] == "", "erro"] += "Telefone vazio; "

    # Marca erro quando data de nascimento estiver inválida.
    df.loc[df["data_nascimento"].isna(), "erro"] += "Data de nascimento inválida; "

    # Marca erro quando modalidade estiver vazia.
    df.loc[df["modalidade"] == "", "erro"] += "Modalidade vazia; "

    # Marca erro quando não encontrar código da modalidade.
    df.loc[df["codigo_modalidade"] == "", "erro"] += "Código da modalidade não identificado; "

    # Cria o ID da inscrição.
    df["id_inscricao"] = [
        criar_id_inscricao(row, indice)
        for indice, row in df.iterrows()
    ]

    # Registra a origem do dado.
    df["origem"] = "Excel Local"

    # Registra data e hora do tratamento.
    df["atualizado_em"] = datetime.now()

    # Separa as linhas com erro.
    df_erros = df[df["erro"] != ""].copy()

    # Separa as linhas válidas.
    df_tratado = df[df["erro"] == ""].copy()

    # Define as colunas finais da base tratada.
    colunas_finais = [
        "id_inscricao",
        "data_inscricao",
        "nome_completo",
        "email",
        "telefone",
        "cidade",
        "data_nascimento",
        "idade",
        "apto_idade",
        "situacao_escolar",
        "modalidade",
        "codigo_modalidade",
        "nome_modalidade",
        "curso_tecnico_status",
        "escola_senai",
        "outra_instituicao",
        "curso_tecnico",
        "participou_projetos",
        "experiencia",
        "disponibilidade_diaria",
        "rotina_diaria",
        "motivo_participacao",
        "conta_escola",
        "origem",
        "atualizado_em"
    ]

    # Retorna os dados tratados e os dados com erro.
    return df_tratado[colunas_finais], df_erros