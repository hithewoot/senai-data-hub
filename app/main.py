# Importa a biblioteca pandas.
# O pandas será usado para ler, analisar, tratar e salvar dados.
import pandas as pd
from app.transform_router import aplicar_tratamento
from app.runtime_config import carregar_configuracao_runtime
from app.excel_reader import (
    ler_excel_por_caminho,
    ler_todas_abas_excel,
    usuario_escolheu_todas_abas
)
from app.generic_transform import tratar_dataframe_generico


# Importa as configurações do projeto que estão no arquivo config.py.
from app.config import (
    CAMINHO_ARQUIVO_BRUTO,
    CAMINHO_ARQUIVO_TRATADO,
    CAMINHO_ARQUIVO_ERROS,
    CAMINHO_ARQUIVO_DIAGNOSTICO,
    ABA_ORIGEM,
)


# Importa a função responsável por diagnosticar a base.
from app.diagnose import diagnosticar_dataframe


# Importa a função responsável por tratar os dados.
from app.transform import tratar_dataframe

from app.logger import registrar_log_execucao

from pathlib import Path


def executar_etl(config_runtime: dict = None, caminhos_saida: dict = None):
    """
    Função principal do projeto.

    Essa função executa o fluxo ETL:

    E - Extract: extrair os dados da planilha
    T - Transform: limpar e padronizar os dados
    L - Load: salvar os dados tratados
    """

    # Mostra no terminal que o processo começou.
    print("Iniciando processo ETL...")

    # =========================
    # EXTRACT
    # =========================

    # Mostra no terminal qual arquivo será lido.
    print("Carregando configuração atual do pipeline...")

    # Lê as configurações salvas em runtime/pipeline_config.json.
    if config_runtime is None:
        config_runtime = carregar_configuracao_runtime()

    if caminhos_saida is None:
        caminhos_saida = {
            "arquivo_tratado": CAMINHO_ARQUIVO_TRATADO,
            "arquivo_erros": CAMINHO_ARQUIVO_ERROS,
            "arquivo_diagnostico": CAMINHO_ARQUIVO_DIAGNOSTICO
        }

    # Pega o caminho do arquivo escolhido pelo usuário.
    caminho_arquivo = config_runtime.get("caminho_arquivo", CAMINHO_ARQUIVO_BRUTO)

    # Pega a aba escolhida pelo usuário.
    aba_origem = config_runtime.get("aba_origem", ABA_ORIGEM)

    # Pega o modo de tratamento escolhido.
    modo_tratamento = config_runtime.get("modo_tratamento", "worldskills")

    print(f"Arquivo selecionado: {caminho_arquivo}")
    print(f"Aba selecionada: {aba_origem}")
    print(f"Modo de tratamento: {modo_tratamento}")

    if not caminho_arquivo:
        raise FileNotFoundError(
            "Nenhum arquivo foi informado para o processamento."
        )

    if not Path(caminho_arquivo).exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {caminho_arquivo}"
        )



    print("Lendo arquivo Excel bruto...")

    # Lê o arquivo Excel usando o caminho e aba escolhidos.
    df_bruto = ler_excel_por_caminho(
        caminho_arquivo=caminho_arquivo,
        aba_origem=aba_origem,
        modo_tratamento=modo_tratamento
    )

    # Mostra quantas linhas foram lidas.
    print(f"Arquivo lido com sucesso. Total de linhas: {len(df_bruto)}")

    # Mostra quantas colunas foram encontradas.
    print(f"Total de colunas encontradas: {len(df_bruto.columns)}")

    # =========================
    # DIAGNÓSTICO
    # =========================

    # Mostra no terminal que o diagnóstico será iniciado.
    print("Gerando diagnóstico da base...")

    # Chama a função de diagnóstico.
    # Ela analisa as colunas, tipos de dados, valores vazios e valores únicos.
    df_diagnostico = diagnosticar_dataframe(
        df=df_bruto,
        modo_tratamento=modo_tratamento
    )

    # Salva o diagnóstico em arquivo CSV.
    df_diagnostico.to_csv(
        caminhos_saida["arquivo_diagnostico"],
        index=False,
        encoding="utf-8-sig"
    )

    # Mostra no terminal que o diagnóstico foi salvo.
    print("Diagnóstico salvo com sucesso.")

    # =========================
    # TRANSFORM
    # =========================

    # Mostra no terminal que a limpeza será iniciada.
    print("Limpando e padronizando dados...")

    # Chama a função de tratamento.
    # Essa função vai devolver dois DataFrames:
    # 1. df_tratado: linhas corretas
    # 2. df_erros: linhas com problema
    # Decide qual tratamento será usado.
    # Decide qual tratamento será usado.
    if usuario_escolheu_todas_abas(aba_origem):

        print("Tratando todas as abas individualmente...")

        abas_originais = ler_todas_abas_excel(
            caminho_arquivo=caminho_arquivo,
            modo_tratamento=modo_tratamento,
            usar_selecao_inteligente=True
        )

        lista_tratados = []
        lista_erros = []

        for nome_aba, df_aba in abas_originais.items():

            print(f"Tratando aba: {nome_aba}")

            df_aba_tratada, df_aba_erros = aplicar_tratamento(
                df=df_aba,
                modo_tratamento=modo_tratamento
            )

            if not df_aba_tratada.empty:
                df_aba_tratada["aba_origem"] = nome_aba
                lista_tratados.append(df_aba_tratada)

            if not df_aba_erros.empty:
                df_aba_erros["aba_origem"] = nome_aba
                lista_erros.append(df_aba_erros)

        if lista_tratados:
            df_tratado = pd.concat(
                lista_tratados,
                ignore_index=True,
                sort=False
            )
        else:
            df_tratado = pd.DataFrame()

        if lista_erros:
            df_erros = pd.concat(
                lista_erros,
                ignore_index=True,
                sort=False
            )
        else:
            df_erros = pd.DataFrame(columns=["erro"])

    else:

        df_tratado, df_erros = aplicar_tratamento(
            df=df_bruto,
            modo_tratamento=modo_tratamento
        )

    # Mostra quantas linhas ficaram corretas.
    print(f"Linhas tratadas com sucesso: {len(df_tratado)}")

    # Mostra quantas linhas ficaram com erro.
    print(f"Linhas com erro: {len(df_erros)}")

    # =========================
    # LOAD
    # =========================

    # Mostra no terminal que os arquivos finais serão salvos.
    print("Salvando arquivos finais...")

    # Salva os dados tratados em CSV.
    df_tratado.to_csv(
        caminhos_saida["arquivo_tratado"],
        index=False,
        encoding="utf-8-sig"
    )

    # Salva as linhas com erro em CSV.
    df_erros.to_csv(
        caminhos_saida["arquivo_erros"],
        index=False,
        encoding="utf-8-sig"
    )


    aba_log = aba_origem

    if aba_origem == "__TODAS_ABAS__":
        aba_log = "Todas as abas"

    # Registra a execução no arquivo de log.
    registrar_log_execucao(
        arquivo_origem=caminho_arquivo,
        aba_origem=aba_log,
        total_linhas_lidas=len(df_bruto),
        linhas_tratadas=len(df_tratado),
        linhas_com_erro=len(df_erros),
        status=f"Sucesso - {modo_tratamento}"
    )

    # Mostra no terminal que tudo terminou.
    print("Processo ETL finalizado com sucesso!")

    return {
        "linhas_lidas": len(df_bruto),
        "linhas_tratadas": len(df_tratado),
        "linhas_com_erro": len(df_erros)
    }

    


# Esta parte verifica se o arquivo main.py está sendo executado diretamente.
# Se estiver, o Python chama a função executar_etl().
if __name__ == "__main__":
    executar_etl()