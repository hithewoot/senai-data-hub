# Importa pandas para trabalhar com tabelas.
import pandas as pd

# Importa expressões regulares para limpar e identificar padrões.
import re

# Importa unicodedata para remover acentos dos nomes das colunas.
import unicodedata

# Importa datetime para registrar data e hora do tratamento.
from datetime import datetime


def normalizar_nome_coluna(coluna: str) -> str:
    """
    Normaliza o nome de uma coluna.

    Exemplo:
    " Nome Completo "
    vira:
    "nome_completo"
    """

    # Converte o nome da coluna para texto.
    texto = str(coluna)

    # Remove espaços no começo e no final.
    texto = texto.strip()

    # Deixa tudo em letras minúsculas.
    texto = texto.lower()

    # Remove acentos.
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    # Troca qualquer caractere que não seja letra ou número por "_".
    texto = re.sub(r"[^a-z0-9]+", "_", texto)

    # Remove "_" no início e no final.
    texto = texto.strip("_")

    # Se a coluna ficar sem nome, cria um nome padrão.
    if (
        texto == ""
        or texto.startswith("unnamed")
        or texto in ["nan", "none"]
    ):
        texto = "coluna_sem_nome"

    return texto


def criar_colunas_unicas(colunas: list) -> list:
    """
    Garante que as colunas tenham nomes únicos.

    Exemplo:
    link_da_foto
    link_da_foto

    vira:
    link_da_foto
    link_da_foto_2
    """

    contador = {}
    colunas_unicas = []

    for coluna in colunas:
        if coluna not in contador:
            contador[coluna] = 1
            colunas_unicas.append(coluna)
        else:
            contador[coluna] += 1
            colunas_unicas.append(f"{coluna}_{contador[coluna]}")

    return colunas_unicas


def inferir_nome_coluna_sem_nome(serie: pd.Series, indice: int) -> str:
    """
    Tenta dar um nome melhor para colunas que vieram sem cabeçalho.
    """

    valores = (
        serie
        .dropna()
        .astype(str)
        .str.upper()
        .head(20)
        .tolist()
    )

    texto_amostra = " ".join(valores)

    if "DOCUMENTOS" in texto_amostra:
        return "documentos"

    if "FOTO" in texto_amostra:
        return "foto"

    if "DRIVE.GOOGLE" in texto_amostra or "HTTP" in texto_amostra:
        return "link_arquivo"

    return f"coluna_sem_nome_{indice}"


def renomear_colunas_sem_nome(df: pd.DataFrame) -> pd.DataFrame:
    """
    Renomeia colunas sem nome para algo mais útil.
    """

    df = df.copy()

    novos_nomes = []

    contador_sem_nome = 1

    for coluna in df.columns:

        nome_coluna = str(coluna)

        if nome_coluna.startswith("coluna_sem_nome"):
            novo_nome = inferir_nome_coluna_sem_nome(
                df[coluna],
                contador_sem_nome
            )

            novos_nomes.append(novo_nome)
            contador_sem_nome += 1

        else:
            novos_nomes.append(nome_coluna)

    df.columns = criar_colunas_unicas(novos_nomes)

    return df


def remover_colunas_vazias(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove colunas totalmente vazias.
    """

    df = df.replace(r"^\s*$", pd.NA, regex=True)
    df = df.dropna(axis=1, how="all")

    return df


def remover_linhas_vazias(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove linhas totalmente vazias.
    """

    df = df.replace(r"^\s*$", pd.NA, regex=True)
    df = df.dropna(how="all")

    return df


def limpar_texto(valor) -> str:
    """
    Limpa textos comuns.

    Exemplo:
    "  João    Silva  "
    vira:
    "João Silva"
    """

    if pd.isna(valor):
        return ""

    texto = str(valor).strip()
    texto = re.sub(r"\s+", " ", texto)

    return texto


def limpar_email(valor) -> str:
    """
    Padroniza e-mail.

    Exemplo:
    " ALUNO@GMAIL.COM "
    vira:
    "aluno@gmail.com"
    """

    if pd.isna(valor):
        return ""

    email = str(valor).strip().lower()
    email = email.replace(" ", "")

    return email


def limpar_apenas_numeros(valor) -> str:
    """
    Mantém apenas números.

    Usado para CPF, CNPJ, telefone, CEP etc.
    """

    if pd.isna(valor):
        return ""

    texto = str(valor).strip()

    # Remove .0 no final quando o Excel transforma número em decimal.
    texto = re.sub(r"\.0$", "", texto)

    # Mantém apenas números.
    texto = re.sub(r"\D", "", texto)

    return texto


def limpar_cpf(valor) -> str:
    """
    Limpa CPF e garante 11 dígitos quando possível.
    """

    cpf = limpar_apenas_numeros(valor)

    if cpf == "":
        return ""

    return cpf.zfill(11)


def limpar_cnpj(valor) -> str:
    """
    Limpa CNPJ e garante 14 dígitos quando possível.
    """

    cnpj = limpar_apenas_numeros(valor)

    if cnpj == "":
        return ""

    return cnpj.zfill(14)


def limpar_cep(valor) -> str:
    """
    Limpa CEP e garante 8 dígitos quando possível.
    """

    cep = limpar_apenas_numeros(valor)

    if cep == "":
        return ""

    return cep.zfill(8)


def limpar_agencia(valor) -> str:
    """
    Limpa agência bancária.

    Mantém como texto para não perder zeros à esquerda.
    """

    agencia = limpar_apenas_numeros(valor)

    if agencia == "":
        return ""

    return agencia.zfill(4)


def limpar_conta(valor) -> str:
    """
    Limpa conta bancária mantendo dígitos e hífen.

    Exemplo:
    "12345-6"
    continua:
    "12345-6"
    """

    if pd.isna(valor):
        return ""

    texto = str(valor).strip()
    texto = re.sub(r"\.0$", "", texto)

    # Mantém números e hífen.
    texto = re.sub(r"[^0-9\-]", "", texto)

    return texto


def converter_valor_monetario(valor):
    """
    Converte valor monetário para número.

    Aceita formatos:
    540.33
    540,33
    R$ 540,33
    1.540,33
    """

    if pd.isna(valor):
        return None

    texto = str(valor).strip()

    if texto == "":
        return None

    texto = texto.replace("R$", "")
    texto = texto.replace(" ", "")

    # Caso brasileiro com ponto de milhar e vírgula decimal.
    # Exemplo: 1.540,33
    if "." in texto and "," in texto:
        texto = texto.replace(".", "")
        texto = texto.replace(",", ".")

    # Caso brasileiro simples.
    # Exemplo: 540,33
    elif "," in texto and "." not in texto:
        texto = texto.replace(",", ".")

    # Caso americano ou decimal comum.
    # Exemplo: 540.33
    else:
        texto = texto

    texto = re.sub(r"[^0-9.\-]", "", texto)

    if texto == "":
        return None

    try:
        return float(texto)
    except ValueError:
        return None


def coluna_parece_email(nome_coluna: str) -> bool:
    """
    Identifica coluna de e-mail.
    """

    return "email" in nome_coluna or "e_mail" in nome_coluna


def coluna_parece_cpf(nome_coluna: str) -> bool:
    """
    Identifica coluna de CPF.
    """

    return "cpf" in nome_coluna


def coluna_parece_cnpj(nome_coluna: str) -> bool:
    """
    Identifica coluna de CNPJ.
    """

    return "cnpj" in nome_coluna


def coluna_parece_cep(nome_coluna: str) -> bool:
    """
    Identifica coluna de CEP.
    """

    return "cep" in nome_coluna


def coluna_parece_telefone(nome_coluna: str) -> bool:
    """
    Identifica coluna de telefone, celular ou WhatsApp.
    """

    termos = [
        "telefone",
        "celular",
        "whatsapp",
        "whats"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_parece_agencia(nome_coluna: str) -> bool:
    """
    Identifica coluna de agência bancária.
    """

    return "agencia" in nome_coluna or "agência" in nome_coluna


def coluna_parece_conta(nome_coluna: str) -> bool:
    """
    Identifica coluna de conta bancária.

    Importante: não confundir com conta de e-mail.
    """

    if "conta_escola" in nome_coluna:
        return False

    if "conta_email" in nome_coluna:
        return False

    return "conta" in nome_coluna


def coluna_parece_banco(nome_coluna: str) -> bool:
    """
    Identifica colunas que possuem informação bancária.

    Serve para colunas chamadas:
    banco
    dados_bancarios
    dados_bancários
    instituição bancária
    banco_pagamento
    """

    termos = [
        "banco",
        "dados_bancarios",
        "dados_bancários",
        "bancario",
        "bancário",
        "instituicao_bancaria",
        "instituição_bancária",
        "instituicao_financeira",
        "instituição_financeira",
        "nome_banco"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_parece_pix(nome_coluna: str) -> bool:
    """
    Identifica chave PIX.
    """

    return "pix" in nome_coluna


def coluna_parece_data(nome_coluna: str) -> bool:
    """
    Identifica coluna de data.
    """

    termos = [
        "data",
        "nascimento",
        "timestamp",
        "carimbo",
        "criado",
        "atualizado",
        "inicio",
        "fim"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_parece_valor(nome_coluna: str) -> bool:
    """
    Identifica coluna de valor financeiro.

    Removemos "diaria" daqui porque em formulários
    pode significar rotina diária ou disponibilidade diária,
    e não dinheiro.
    """

    termos = [
        "valor",
        "preco",
        "preço",
        "custo",
        "total",
        "pagamento",
        "bolsa",
        "reembolso",
        "auxilio",
        "auxílio"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_parece_link(nome_coluna: str) -> bool:
    """
    Identifica coluna de link.
    """

    termos = [
        "link",
        "url",
        "foto",
        "drive",
        "sharepoint",
        "arquivo"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_parece_modalidade(nome_coluna: str) -> bool:
    """
    Identifica coluna de modalidade ou ocupação.

    Importante:
    Não usamos mais a palavra "skill" sozinha,
    porque "WorldSkills" aparece em várias perguntas do formulário
    e isso fazia o sistema escolher a coluna errada.
    """

    termos = [
        "modalidade",
        "ocupacao",
        "ocupação",
        "ocupacao_pretendida",
        "modalidade_ocupacao_pretendida",
        "modalidade_pretendida",
        "ocupacao_escolhida",
        "competencia_tecnica",
        "competência_técnica"
    ]

    return any(termo in nome_coluna for termo in termos)


def padronizar_banco(valor) -> str:
    """
    Padroniza nomes comuns de bancos.

    Mesmo que o usuário escreva de formas diferentes,
    o sistema tenta devolver um nome único.

    Exemplos:
    "Inter - 007" vira "Inter"
    "077 - Inter" vira "Inter"
    "Nubank 0260" vira "Nubank"
    """

    texto = limpar_texto(valor)
    texto_min = texto.lower()

    if texto == "":
        return ""
    
    if texto_min in ["077", "77", "007"] or "077" in texto_min or "007" in texto_min:
        return "Inter"

    # Banco Inter
    # Aqui colocamos Inter antes de validar número,
    # porque algumas planilhas vêm com "Inter - 007",
    # mas o código correto esperado no nosso padrão é 077.
    if "inter" in texto_min:
        return "Inter"

    # Nubank
    if (
        "nubank" in texto_min
        or "nu pagamentos" in texto_min
        or "0260" in texto_min
        or texto_min == "260"
        or texto_min == "nu"
    ):
        return "Nubank"

    # Itaú
    if "itau" in texto_min or "itaú" in texto_min or "341" in texto_min:
        return "Itaú"

    # Bradesco
    if "bradesco" in texto_min or "237" in texto_min:
        return "Bradesco"

    # Banco do Brasil
    if "banco do brasil" in texto_min or texto_min == "001":
        return "Banco do Brasil"

    # Caixa
    if "caixa" in texto_min or texto_min == "104":
        return "Caixa Econômica Federal"

    # Santander
    if "santander" in texto_min or "033" in texto_min:
        return "Santander"

    # PicPay
    if "picpay" in texto_min:
        return "PicPay"

    return texto


def extrair_codigo_banco(valor) -> str:
    """
    Extrai ou padroniza o código do banco.

    A prioridade é:
    1. Identificar pelo nome do banco
    2. Corrigir códigos conhecidos digitados errado
    3. Só depois usar o número encontrado no texto

    Exemplo:
    "Inter - 007" vira "077"
    "077 - Inter" vira "077"
    "Nubank 0260" vira "260"
    """

    texto = limpar_texto(valor)
    texto_min = texto.lower()

    if texto == "":
        return ""

    # Primeiro identifica pelo nome do banco.
    # Isso evita que "Inter - 007" vire código 007.
    if "inter" in texto_min:
        return "077"

    if "nubank" in texto_min or "nu pagamentos" in texto_min or texto_min == "nu":
        return "260"

    if "itau" in texto_min or "itaú" in texto_min:
        return "341"

    if "bradesco" in texto_min:
        return "237"

    if "banco do brasil" in texto_min:
        return "001"

    if "caixa" in texto_min:
        return "104"

    if "santander" in texto_min:
        return "033"

    # Depois procura códigos numéricos no texto.
    resultado = re.search(r"\b\d{1,4}\b", texto)

    if resultado:
        codigo = resultado.group().zfill(3)

        # Correções manuais conhecidas.
        if codigo == "007":
            return "077"

        if codigo == "077" or codigo == "77":
            return "077"

        if codigo == "0260":
            return "260"

        return codigo

    return ""


def extrair_codigo_modalidade(valor) -> str:
    """
    Extrai código de modalidade.

    Exemplo:
    "#53 Computação em Nuvem"
    vira:
    "53"
    """

    texto = limpar_texto(valor)

    resultado = re.search(r"\b\d{1,2}\b", texto)

    if resultado:
        return resultado.group().zfill(2)

    return ""


def extrair_nome_modalidade(valor) -> str:
    """
    Remove código da modalidade e deixa apenas o nome.

    Exemplo:
    "#54 Computação em Nuvem"
    vira:
    "Computação em Nuvem"
    """

    texto = limpar_texto(valor)

    # Remove # inicial.
    texto = re.sub(r"^#", "", texto)

    # Remove código no começo.
    texto = re.sub(r"^\d{1,2}\s*[-–—]?\s*", "", texto)

    # Remove espaços duplicados.
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


def converter_data_generica(valor):
    """
    Converte datas em texto, datetime ou número de série do Excel.

    Exemplo:
    39871 vira uma data real.
    46077.7709 vira data/hora real.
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


def tratar_coluna_por_tipo(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    """
    Aplica tratamento com base no nome da coluna.
    """

    if coluna_parece_email(coluna):
        df[coluna] = df[coluna].apply(limpar_email)
        return df

    if coluna_parece_cpf(coluna):
        df[coluna] = df[coluna].apply(limpar_cpf)
        return df

    if coluna_parece_cnpj(coluna):
        df[coluna] = df[coluna].apply(limpar_cnpj)
        return df

    if coluna_parece_cep(coluna):
        df[coluna] = df[coluna].apply(limpar_cep)
        return df

    if coluna_parece_telefone(coluna):
        df[coluna] = df[coluna].apply(limpar_apenas_numeros)
        return df

    if coluna_parece_agencia(coluna):
        df[coluna] = df[coluna].apply(limpar_agencia)
        return df

    if coluna_parece_conta(coluna):
        df[coluna] = df[coluna].apply(limpar_conta)
        return df

    if coluna_parece_banco(coluna):
        df[coluna] = df[coluna].apply(limpar_texto)
        return df

    if coluna_parece_pix(coluna):
        df[coluna] = df[coluna].apply(limpar_texto)
        return df

    if coluna_parece_link(coluna):
        df[coluna] = df[coluna].apply(limpar_texto)
        return df

    if coluna_parece_valor(coluna):
        df[coluna] = df[coluna].apply(converter_valor_monetario)
        return df

    if coluna_parece_data(coluna):
        df[coluna] = df[coluna].apply(converter_data_generica)
        return df

    df[coluna] = df[coluna].apply(limpar_texto)

    return df


def adicionar_colunas_derivadas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cria colunas extras quando encontra padrões conhecidos.

    Exemplo:
    - codigo_modalidade
    - nome_modalidade
    - codigo_banco
    - banco_padronizado
    """

    df = df.copy()

    # =========================
    # MODALIDADE / OCUPAÇÃO
    # =========================

    # Primeiro tenta encontrar uma coluna mais específica.
    colunas_prioritarias_modalidade = [
        "modalidade_ocupacao_pretendida",
        "modalidade_pretendida",
        "ocupacao_pretendida",
        "modalidade",
        "ocupacao"
    ]

    coluna_modalidade_encontrada = None

    # Procura primeiro pelo nome exato.
    for coluna_prioritaria in colunas_prioritarias_modalidade:
        if coluna_prioritaria in df.columns:
            coluna_modalidade_encontrada = coluna_prioritaria
            break

    # Se não encontrar pelo nome exato, procura por aproximação.
    if coluna_modalidade_encontrada is None:
        for coluna in df.columns:
            if coluna_parece_modalidade(coluna):
                coluna_modalidade_encontrada = coluna
                break

    # Se encontrou coluna de modalidade, cria código e nome.
    if coluna_modalidade_encontrada is not None:
        df["codigo_modalidade"] = df[coluna_modalidade_encontrada].apply(
            extrair_codigo_modalidade
        )

        df["nome_modalidade"] = df[coluna_modalidade_encontrada].apply(
            extrair_nome_modalidade
        )

    # =========================
    # BANCO
    # =========================

    coluna_banco_encontrada = None

    for coluna in df.columns:
        if coluna_parece_banco(coluna):
            coluna_banco_encontrada = coluna
            break

    if coluna_banco_encontrada is not None:
        df["codigo_banco"] = df[coluna_banco_encontrada].apply(
            extrair_codigo_banco
        )

        df["banco_padronizado"] = df[coluna_banco_encontrada].apply(
            padronizar_banco
        )

    return df


def criar_status_qualidade(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cria uma coluna indicando qualidade da linha.
    """

    df = df.copy()

    # Considera vazio tanto "" quanto NA.
    df_temp = df.replace("", pd.NA)

    qtd_vazios = df_temp.isna().sum(axis=1)
    total_colunas = len(df_temp.columns)

    if total_colunas == 0:
        df["qualidade_linha"] = "Sem dados"
        return df

    percentual_preenchido = 1 - (qtd_vazios / total_colunas)

    def classificar(valor):
        if valor >= 0.85:
            return "Completa"
        if valor >= 0.50:
            return "Parcial"
        return "Incompleta"

    df["qualidade_linha"] = percentual_preenchido.apply(classificar)

    return df


def criar_id_linha(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cria ID único por linha.

    Se a coluna id_linha já existir, ela será removida e recriada.
    Isso evita erro quando o usuário processa novamente uma planilha
    que já foi gerada pelo próprio sistema.
    """

    # Cria uma cópia da base para não alterar o DataFrame original diretamente.
    df = df.copy()

    # Se a coluna id_linha já existir, remove antes de criar novamente.
    if "id_linha" in df.columns:
        df = df.drop(columns=["id_linha"])

    # Insere a coluna id_linha na primeira posição.
    df.insert(
        0,
        "id_linha",
        [
            f"LINHA-{indice + 1:06d}"
            for indice in range(len(df))
        ]
    )

    # Retorna a base com o ID recriado.
    return df


def linha_parece_cabecalho_real(linha) -> bool:
    """
    Verifica se uma linha parece ser o cabeçalho real da tabela.

    Exemplo:
    Nome | Delegação | Resultado | Prêmio
    """

    valores = []

    for valor in linha:
        texto = limpar_texto(valor).lower()
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(
            caractere
            for caractere in texto
            if not unicodedata.combining(caractere)
        )
        valores.append(texto)

    texto_linha = " ".join(valores)

    palavras_chave = [
        "nome",
        "delegacao",
        "resultado",
        "premio",
        "medalha",
        "pontuacao",
        "pontos"
    ]

    total_encontrado = 0

    for palavra in palavras_chave:
        if palavra in texto_linha:
            total_encontrado += 1

    return total_encontrado >= 3


def corrigir_cabecalho_extraido(df: pd.DataFrame) -> pd.DataFrame:
    """
    Corrige planilhas extraídas de PDF ou relatórios,
    onde a primeira linha é título e a segunda linha é o cabeçalho real.

    Exemplo ruim:
    Coluna A = 01 POLIMECÂNICA...
    Linha 1 = Nome | Delegação | Resultado | Prêmio

    Depois da correção:
    Cabeçalho = Nome | Delegação | Resultado | Prêmio
    """

    df = df.copy()

    # Procura o cabeçalho real nas primeiras 10 linhas.
    limite_busca = min(10, len(df))

    indice_cabecalho = None

    for indice in range(limite_busca):

        linha = df.iloc[indice].tolist()

        if linha_parece_cabecalho_real(linha):
            indice_cabecalho = indice
            break

    # Se não encontrou cabeçalho real, devolve como está.
    if indice_cabecalho is None:
        return df

    # Guarda possíveis títulos acima do cabeçalho.
    titulos = []

    for indice in range(indice_cabecalho):
        valores_linha = [
            limpar_texto(valor)
            for valor in df.iloc[indice].tolist()
            if limpar_texto(valor) != ""
        ]

        if valores_linha:
            titulos.append(" ".join(valores_linha))

    titulo_origem = " | ".join(titulos)

    # Define o novo cabeçalho.
    novo_cabecalho = []

    for posicao, valor in enumerate(df.iloc[indice_cabecalho].tolist(), start=1):

        texto = limpar_texto(valor)

        if texto == "":
            texto = f"coluna_sem_nome_{posicao}"

        novo_cabecalho.append(texto)

    # Remove as linhas acima do cabeçalho e a própria linha do cabeçalho.
    df = df.iloc[indice_cabecalho + 1:].copy()

    # Aplica o novo cabeçalho.
    df.columns = novo_cabecalho

    # Se havia título acima, preserva como coluna.
    if titulo_origem:
        df["titulo_origem"] = titulo_origem

    return df


def linha_parece_lixo_ou_rodape(linha) -> bool:
    """
    Identifica linhas que não são dados reais.

    Exemplos:
    Página 1 / 45
    Títulos internos de modalidade
    Linhas totalmente vazias
    """

    valores = [
        limpar_texto(valor)
        for valor in linha
        if limpar_texto(valor) != ""
    ]

    if not valores:
        return True

    texto_linha = " ".join(valores).lower()

    if "página" in texto_linha or "pagina" in texto_linha:
        return True

    if "escala worldskills resultados" in texto_linha:
        return True

    if "seletiva wsc2019" in texto_linha and len(valores) <= 2:
        return True

    return False


def remover_linhas_lixo_ou_rodape(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove linhas que vieram de rodapé, título interno ou sujeira da extração.
    """

    df = df.copy()

    indices_para_remover = []

    for indice, linha in df.iterrows():

        if linha_parece_lixo_ou_rodape(linha.tolist()):
            indices_para_remover.append(indice)

    if indices_para_remover:
        df = df.drop(index=indices_para_remover)

    return df


def tratar_dataframe_generico(df: pd.DataFrame):
    """
    Tratamento genérico para qualquer planilha.
    """

    # Copia a base original.
    df = df.copy()

    # Corrige planilhas extraídas de PDF ou relatórios,
    # onde o cabeçalho real aparece na segunda ou terceira linha.
    df = corrigir_cabecalho_extraido(df)

    # Remove linhas de rodapé, títulos internos e sujeiras da extração.
    df = remover_linhas_lixo_ou_rodape(df)

    # Remove colunas vazias.
    df = remover_colunas_vazias(df)

    # Remove linhas vazias.
    df = remover_linhas_vazias(df)

    # Normaliza cabeçalhos.
    colunas_normalizadas = [
        normalizar_nome_coluna(coluna)
        for coluna in df.columns
    ]

    # Garante que colunas duplicadas não sejam apagadas.
    df.columns = criar_colunas_unicas(colunas_normalizadas)

    df = renomear_colunas_sem_nome(df)

    # Trata cada coluna conforme o tipo percebido pelo nome.
    for coluna in df.columns:
        df = tratar_coluna_por_tipo(df, coluna)

    # Remove novamente colunas/linhas vazias após limpeza.
    df = remover_colunas_vazias(df)
    df = remover_linhas_vazias(df)

    # Cria colunas adicionais quando possível.
    df = adicionar_colunas_derivadas(df)

    # Cria status de qualidade da linha.
    df = criar_status_qualidade(df)

    # Cria ID da linha.
    df = criar_id_linha(df)

    # Registra data de tratamento.
    df["atualizado_em"] = datetime.now()

    # No modo genérico ainda não vamos bloquear linhas como erro.
    df_erros = pd.DataFrame(columns=["erro"])

    return df, df_erros