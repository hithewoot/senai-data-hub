# Importa a biblioteca pandas.
# Vamos usar o pandas para criar e salvar o log em formato de tabela.
import pandas as pd


# Importa a biblioteca os.
# Ela será usada para verificar se o arquivo de log já existe.
import os


# Importa a data e hora atual.
# Vamos usar para registrar quando o ETL foi executado.
from datetime import datetime


# Importa o caminho do arquivo de log definido no config.py.
from app.config import CAMINHO_LOG_EXECUCOES


def registrar_log_execucao(
    arquivo_origem: str,
    aba_origem: str,
    total_linhas_lidas: int,
    linhas_tratadas: int,
    linhas_com_erro: int,
    status: str
):
    """
    Essa função registra uma execução do ETL em um arquivo CSV.

    Cada vez que o ETL rodar, uma nova linha será adicionada ao arquivo:
    data/logs/log_execucoes.csv
    """

    # Cria um dicionário com as informações da execução atual.
    nova_execucao = {
        "data_execucao": datetime.now(),
        "arquivo_origem": arquivo_origem,
        "aba_origem": aba_origem,
        "total_linhas_lidas": total_linhas_lidas,
        "linhas_tratadas": linhas_tratadas,
        "linhas_com_erro": linhas_com_erro,
        "status": status
    }

    # Transforma o dicionário em uma tabela com apenas uma linha.
    df_novo_log = pd.DataFrame([nova_execucao])

    # Verifica se o arquivo de log já existe.
    arquivo_existe = os.path.exists(CAMINHO_LOG_EXECUCOES)

    # Se o arquivo já existir, adiciona a nova linha no final.
    if arquivo_existe:
        df_novo_log.to_csv(
            CAMINHO_LOG_EXECUCOES,
            mode="a",
            header=False,
            index=False,
            encoding="utf-8-sig"
        )

    # Se o arquivo ainda não existir, cria o arquivo com cabeçalho.
    else:
        df_novo_log.to_csv(
            CAMINHO_LOG_EXECUCOES,
            mode="w",
            header=True,
            index=False,
            encoding="utf-8-sig"
        )