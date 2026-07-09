from app.main import executar_etl
from app.analyze_errors import analisar_erros
from app.report_exporter import exportar_relatorio_conforme_configuracao


def executar_pipeline_completo(
    config_runtime: dict = None,
    caminhos_saida: dict = None
):
    """
    Executa o fluxo completo do projeto.

    Pode funcionar de duas formas:

    1. Modo antigo:
       usa runtime/pipeline_config.json e caminhos globais.

    2. Modo job:
       recebe config_runtime e caminhos_saida personalizados.
    """

    print("======================================")
    print("INICIANDO PIPELINE COMPLETO")
    print("======================================")

    print("\nETAPA 1/3 - Executando ETL...")
    resumo_etl = executar_etl(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )

    print("\nETAPA 2/3 - Analisando erros...")

    if caminhos_saida:
        analisar_erros(
            caminho_arquivo_erros=caminhos_saida["arquivo_erros"],
            caminho_resumo_erros=caminhos_saida["arquivo_resumo_erros"]
        )
    else:
        analisar_erros()

    print("\nETAPA 3/3 - Exportando relatório...")
    caminho_relatorio = exportar_relatorio_conforme_configuracao(
        config_runtime=config_runtime,
        caminhos_saida=caminhos_saida
    )

    print("\n======================================")
    print("PIPELINE FINALIZADO COM SUCESSO")
    print("======================================")

    return {
        "resumo_etl": resumo_etl,
        "caminho_relatorio": caminho_relatorio
    }


if __name__ == "__main__":
    executar_pipeline_completo()