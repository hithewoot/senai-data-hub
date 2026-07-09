# Importa a biblioteca pandas.
# Ela será usada para ler os arquivos CSV e escrever o Excel final.
import pandas as pd
import os
import re
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment

from app.transform_router import aplicar_tratamento

from app.config import (
    CAMINHO_ARQUIVO_TRATADO,
    CAMINHO_ARQUIVO_ERROS,
    CAMINHO_ARQUIVO_DIAGNOSTICO,
    CAMINHO_LOG_EXECUCOES
)

from app.runtime_config import carregar_configuracao_runtime
from app.excel_reader import (
    ler_todas_abas_excel,
    usuario_escolheu_todas_abas
)
from app.generic_transform import tratar_dataframe_generico
from app.transform import tratar_dataframe

from app.excel_style_rules import (
    obter_configuracao_visual,
    coluna_e_identificador,
    coluna_e_numero_real,
    coluna_e_data,
    coluna_e_texto_longo
)


PREFERENCIAS_EXCEL_PADRAO = {
    "modo_formatacao": "simples",
    "alinhamento_texto": "left",
    "alinhamento_numero": "right",
    "alinhamento_data": "center",
    "formatar_texto": 1,
    "formatar_numeros": 1,
    "formatar_datas": 1,
    "quebrar_texto": 0,
    "ajustar_colunas": 1,
    "congelar_cabecalho": 1,
    "aplicar_filtros": 1,
    "cores_tipo_dado": 1,
    "tema_relatorio": "senai_azul"
}


TEMAS_RELATORIO_EXCEL = {
    "senai_azul": {
        "cor_cabecalho": "164194",
        "cor_texto_cabecalho": "FFFFFF",
        "cor_linha_base": "FFFFFF",
        "cor_linha_alternada": "EEF4FF",
        "cor_borda": "B7C9E8",
        "cor_destaque": "164194",
        "cor_resumo_fundo": "EAF1FF",
        "cor_tab": "164194"
    },
    "senai_vermelho": {
        "cor_cabecalho": "E30613",
        "cor_texto_cabecalho": "FFFFFF",
        "cor_linha_base": "FFFFFF",
        "cor_linha_alternada": "FFF1F2",
        "cor_borda": "F3B4B8",
        "cor_destaque": "E30613",
        "cor_resumo_fundo": "FDE8EA",
        "cor_tab": "E30613"
    },
    "executivo": {
        "cor_cabecalho": "1F2937",
        "cor_texto_cabecalho": "FFFFFF",
        "cor_linha_base": "FFFFFF",
        "cor_linha_alternada": "F3F4F6",
        "cor_borda": "D1D5DB",
        "cor_destaque": "374151",
        "cor_resumo_fundo": "F3F4F6",
        "cor_tab": "374151"
    }
}


def valor_ativo(valor) -> bool:
    """
    Converte preferencia salva no banco em booleano.
    """

    if isinstance(valor, bool):
        return valor

    return str(valor).strip().lower() in ["1", "true", "on", "yes", "sim"]


def obter_preferencias_excel(config_runtime: dict = None) -> dict:
    """
    Retorna preferencias de Excel com valores padrao para chaves ausentes.
    """

    preferencias = dict(PREFERENCIAS_EXCEL_PADRAO)

    if config_runtime:
        preferencias_recebidas = config_runtime.get("preferencias_excel") or {}

        if isinstance(preferencias_recebidas, dict):
            preferencias.update(preferencias_recebidas)

    return preferencias


def obter_tema_relatorio_excel(
    modo_tratamento: str,
    preferencias_excel: dict = None
) -> dict:
    """
    Resolve as cores finais do relatorio com prioridade para o tema do usuario.
    """

    tema_escolhido = "senai_azul"

    if preferencias_excel:
        tema_escolhido = str(
            preferencias_excel.get("tema_relatorio", "senai_azul")
        ).strip().lower()

    tema = TEMAS_RELATORIO_EXCEL.get(
        tema_escolhido,
        TEMAS_RELATORIO_EXCEL["senai_azul"]
    ).copy()

    estilo_por_tipo = obter_configuracao_visual(modo_tratamento)

    for chave in ["cor_linha_base", "cor_linha_alternada"]:
        if chave not in tema:
            tema[chave] = estilo_por_tipo.get(chave, "FFFFFF")

    return tema


def normalizar_alinhamento_excel(valor: str, padrao: str = "left") -> str:
    """
    Normaliza o alinhamento recebido da interface para valores aceitos pelo openpyxl.
    """

    valor_normalizado = str(valor or "").strip().lower()

    if valor_normalizado in ["left", "center", "right"]:
        return valor_normalizado

    return padrao


def obter_alinhamento_para_coluna(
    nome_coluna: str,
    preferencias_excel: dict
) -> str:
    """
    Define o alinhamento final da coluna respeitando a preferência do usuário.

    A preferência escolhida na interface tem prioridade. Isso evita que uma regra
    visual posterior deixe algumas colunas desalinhadas em relação ao que foi salvo
    na aba Formatação.
    """

    alinhamento_texto = normalizar_alinhamento_excel(
        preferencias_excel.get("alinhamento_texto", "left"),
        "left"
    )
    alinhamento_numero = normalizar_alinhamento_excel(
        preferencias_excel.get("alinhamento_numero", "right"),
        "right"
    )
    alinhamento_data = normalizar_alinhamento_excel(
        preferencias_excel.get("alinhamento_data", "center"),
        "center"
    )

    if coluna_e_data(nome_coluna):
        return alinhamento_data

    if coluna_e_numero_real(nome_coluna):
        return alinhamento_numero

    return alinhamento_texto


def aplicar_alinhamento_final_usuario(ws, preferencias_excel: dict):
    """
    Reaplica o alinhamento no final da formatação.

    Algumas ações do openpyxl, como aplicar estilo de hyperlink ou reformatar abas
    especiais, podem sobrescrever parte do alinhamento definido anteriormente.
    Esta função roda por último para garantir que a escolha do usuário prevaleça.
    """

    cabecalhos = {}

    for cell in ws[1]:
        if cell.value:
            cabecalhos[cell.column] = str(cell.value).lower().strip()

    alinhamento_texto = normalizar_alinhamento_excel(
        preferencias_excel.get("alinhamento_texto", "left"),
        "left"
    )

    quebrar_texto_preferencia = valor_ativo(
        preferencias_excel.get("quebrar_texto", 0)
    )

    # Cabeçalho também passa a respeitar a preferência de texto.
    for cell in ws[1]:
        cell.alignment = Alignment(
            horizontal=alinhamento_texto,
            vertical="center",
            wrap_text=True
        )

    for indice_linha, row in enumerate(ws.iter_rows(min_row=2), start=2):
        for cell in row:
            nome_coluna = cabecalhos.get(cell.column, "")
            alinhamento = obter_alinhamento_para_coluna(
                nome_coluna=nome_coluna,
                preferencias_excel=preferencias_excel
            )

            quebrar_texto = False

            if quebrar_texto_preferencia or coluna_e_texto_longo(nome_coluna):
                quebrar_texto = True
                ws.row_dimensions[indice_linha].height = max(
                    ws.row_dimensions[indice_linha].height or 18,
                    30
                )

            cell.alignment = Alignment(
                horizontal=alinhamento,
                vertical="top",
                wrap_text=quebrar_texto
            )


def ler_csv_com_seguranca(caminho_arquivo: str) -> pd.DataFrame:
    """
    Lê um arquivo CSV com segurança.

    Se o arquivo existir e estiver correto, retorna os dados.
    Se der erro, retorna uma tabela vazia.
    """

    try:
        df = pd.read_csv(
            caminho_arquivo,
            dtype=str,
            keep_default_na=False
        )

        return df

    except Exception as erro:
        print(f"Não foi possível ler o arquivo: {caminho_arquivo}")
        print(f"Erro: {erro}")

        return pd.DataFrame()


def preparar_dataframe_para_excel(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara o DataFrame antes de enviar para o Excel.

    Mantém CPF, agência, conta, telefone e códigos como texto.
    Converte somente valores financeiros e datas para os tipos corretos.
    """

    df = df.copy()

    for coluna in df.columns:
        nome_coluna = str(coluna).lower()

        if nome_coluna in [
            "qtd_preenchidos",
            "qtd_vazios",
            "qtd_unicos",
            "valores_preenchidos",
            "valores_vazios",
            "valores_unicos"
        ]:
            df[coluna] = pd.to_numeric(
                df[coluna],
                errors="coerce"
            )

        elif nome_coluna in [
            "percentual_preenchido",
            "percentual_vazio"
        ]:
            df[coluna] = pd.to_numeric(
                df[coluna],
                errors="coerce"
            )

        elif (
            "valor" in nome_coluna
            or "preco" in nome_coluna
            or "preço" in nome_coluna
            or "custo" in nome_coluna
            or "total" in nome_coluna
            or "pagamento" in nome_coluna
            or "bolsa" in nome_coluna
            or "reembolso" in nome_coluna
            or "auxilio" in nome_coluna
            or "auxílio" in nome_coluna
        ):
            def limpar_moeda_excel(valor):
                texto = str(valor).strip()

                if texto == "" or texto.lower() == "nan":
                    return None

                texto = texto.replace("R$", "")
                texto = texto.replace(" ", "")

                if "." in texto and "," in texto:
                    texto = texto.replace(".", "")
                    texto = texto.replace(",", ".")

                elif "," in texto and "." not in texto:
                    texto = texto.replace(",", ".")

                texto = re.sub(r"[^0-9.\-]", "", texto)

                if texto == "":
                    return None

                try:
                    return float(texto)
                except ValueError:
                    return None

            df[coluna] = df[coluna].apply(limpar_moeda_excel)

        elif (
            "data" in nome_coluna
            or "nascimento" in nome_coluna
            or "timestamp" in nome_coluna
            or "atualizado" in nome_coluna
            or "carimbo" in nome_coluna
        ):
            df[coluna] = pd.to_datetime(
                df[coluna],
                errors="coerce",
                dayfirst=True
            )

        else:
            df[coluna] = df[coluna].astype(str)

    return df


def gerar_caminho_relatorio_personalizado(config_runtime: dict = None) -> str:
    """
    Gera o caminho do relatório final usando o nome do arquivo original.

    Se receber config_runtime, usa essa configuração.
    Se não receber, usa o runtime/pipeline_config.json antigo.
    """

    if config_runtime is None:
        config_runtime = carregar_configuracao_runtime()

    nome_arquivo_original = config_runtime.get("nome_arquivo_original", "")

    if not nome_arquivo_original:
        caminho_arquivo = config_runtime.get("caminho_arquivo", "")
        nome_arquivo_original = Path(caminho_arquivo).name

    if not nome_arquivo_original:
        nome_arquivo_original = "relatorio_etl.xlsx"

    nome_base = Path(nome_arquivo_original).stem

    nome_relatorio = f"{nome_base}_RELATORIO_ETL.xlsx"

    caminho_relatorio = Path("data/processed") / nome_relatorio

    return str(caminho_relatorio)


def limpar_nome_aba_excel(nome_aba: str) -> str:
    """
    Limpa o nome da aba para respeitar as regras do Excel.

    O Excel nao aceita estes caracteres no nome da aba:
    dois-pontos, barra, contra-barra, interrogacao, asterisco e colchetes.

    E o nome da aba precisa ter no máximo 31 caracteres.
    """

    nome = str(nome_aba)

    nome = re.sub(r"[:\\/?*\[\]]", "_", nome)

    nome = nome.strip()

    if nome == "":
        nome = "Aba"

    return nome[:31]


def tratar_aba_individual(df_aba: pd.DataFrame, modo_tratamento: str):
    """
    Trata uma aba individual usando o modo escolhido pelo usuário.
    """

    df_tratado, df_erros = aplicar_tratamento(
        df=df_aba,
        modo_tratamento=modo_tratamento
    )

    return df_tratado, df_erros


from datetime import datetime


def criar_aba_resumo(
    writer,
    df_tratado,
    df_erros,
    df_diagnostico,
    config_runtime: dict = None
):
    """
    Cria uma aba inicial de resumo para deixar o relatório mais claro.
    """

    if config_runtime is None:
        config = carregar_configuracao_runtime()
    else:
        config = config_runtime

    dados_resumo = [
        ["Campo", "Informação"],
        ["Arquivo original", config.get("nome_arquivo_original", "")],
        ["Modo de tratamento", config.get("modo_tratamento", "")],
        ["Aba processada", config.get("aba_origem", "")],
        ["Formato do relatório", config.get("formato_relatorio", "excel")],
        ["Linhas tratadas", len(df_tratado)],
        ["Linhas com erro", len(df_erros)],
        ["Colunas tratadas", len(df_tratado.columns) if not df_tratado.empty else 0],
        ["Colunas no diagnóstico", len(df_diagnostico) if not df_diagnostico.empty else 0],
        ["Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M:%S")],
        ["Orientação", "Use a BASE_UNIFICADA ou Dados_Tratados para análise. Use Diagnostico para verificar preenchimento e qualidade."]
    ]

    df_resumo = pd.DataFrame(dados_resumo[1:], columns=dados_resumo[0])

    df_resumo.to_excel(
        writer,
        sheet_name="Resumo",
        index=False
    )


def exportar_relatorio_excel(
    config_runtime: dict = None,
    caminhos_saida: dict = None
):
    """
    Exporta o relatório Excel final.

    Se o usuário escolher uma aba específica:
    - cria o relatório padrão.

    Se o usuário escolher todas as abas:
    - cria BASE_UNIFICADA
    - cria uma aba tratada para cada aba original.
    """

    print("Exportando relatório Excel formatado...")

    if config_runtime is None:
        config_runtime = carregar_configuracao_runtime()

    caminho_arquivo = config_runtime.get("caminho_arquivo", "")
    aba_origem = config_runtime.get("aba_origem", "")
    modo_tratamento = config_runtime.get("modo_tratamento", "generico")
    preferencias_excel = obter_preferencias_excel(config_runtime)

    if caminhos_saida:
        caminho_relatorio_final = caminhos_saida["arquivo_relatorio"]
    else:
        caminho_relatorio_final = gerar_caminho_relatorio_personalizado(
            config_runtime=config_runtime
        )

    Path(caminho_relatorio_final).parent.mkdir(parents=True, exist_ok=True)

    if caminhos_saida:
        caminho_tratado = caminhos_saida["arquivo_tratado"]
        caminho_erros = caminhos_saida["arquivo_erros"]
        caminho_diagnostico = caminhos_saida["arquivo_diagnostico"]
        caminho_log = caminhos_saida["arquivo_log"]
        caminho_resumo_erros = caminhos_saida["arquivo_resumo_erros"]
    else:
        caminho_tratado = CAMINHO_ARQUIVO_TRATADO
        caminho_erros = CAMINHO_ARQUIVO_ERROS
        caminho_diagnostico = CAMINHO_ARQUIVO_DIAGNOSTICO
        caminho_log = CAMINHO_LOG_EXECUCOES
        caminho_resumo_erros = "data/logs/resumo_erros.csv"

    df_tratado = ler_csv_com_seguranca(caminho_tratado)
    df_erros = ler_csv_com_seguranca(caminho_erros)
    df_diagnostico = ler_csv_com_seguranca(caminho_diagnostico)
    df_log = ler_csv_com_seguranca(caminho_log)
    df_resumo_erros = ler_csv_com_seguranca(caminho_resumo_erros)

    try:
        with pd.ExcelWriter(caminho_relatorio_final, engine="openpyxl") as writer:

            criar_aba_resumo(
                writer=writer,
                df_tratado=df_tratado,
                df_erros=df_erros,
                df_diagnostico=df_diagnostico,
                config_runtime=config_runtime
            )

            if usuario_escolheu_todas_abas(aba_origem):

                df_tratado.to_excel(
                    writer,
                    sheet_name="BASE_UNIFICADA",
                    index=False
                )

                abas_originais = ler_todas_abas_excel(
                    caminho_arquivo=caminho_arquivo,
                    modo_tratamento=modo_tratamento,
                    usar_selecao_inteligente=True
                )

                for nome_aba, df_aba in abas_originais.items():

                    df_aba_tratada, df_aba_erros = tratar_aba_individual(
                        df_aba=df_aba,
                        modo_tratamento=modo_tratamento
                    )

                    df_aba_tratada = preparar_dataframe_para_excel(df_aba_tratada)

                    nome_aba_excel = limpar_nome_aba_excel(nome_aba)

                    if nome_aba_excel.upper() == "BASE_UNIFICADA":
                        nome_aba_excel = "BASE_ORIGINAL"

                    df_aba_tratada.to_excel(
                        writer,
                        sheet_name=nome_aba_excel,
                        index=False
                    )

            else:
                df_tratado.to_excel(
                    writer,
                    sheet_name="Dados_Tratados",
                    index=False
                )

            df_erros.to_excel(
                writer,
                sheet_name="Erros_ETL",
                index=False
            )

            df_diagnostico.to_excel(
                writer,
                sheet_name="Diagnostico",
                index=False
            )

            df_resumo_erros.to_excel(
                writer,
                sheet_name="Resumo_Erros",
                index=False
            )

            df_log.to_excel(
                writer,
                sheet_name="Log_Execucoes",
                index=False
            )

        wb = load_workbook(caminho_relatorio_final)

        for ws in wb.worksheets:
            formatar_aba(
                ws=ws,
                modo_tratamento=modo_tratamento,
                preferencias_excel=preferencias_excel
            )

        wb.save(caminho_relatorio_final)

        print(f"Relatório Excel criado com sucesso em: {caminho_relatorio_final}")

        return caminho_relatorio_final

    except PermissionError:
        print("ERRO DE PERMISSÃO")
        print("O arquivo Excel final provavelmente está aberto.")
        print(f"Feche o arquivo: {caminho_relatorio_final}")

        raise


def formatar_aba(
    ws,
    modo_tratamento: str = "generico",
    preferencias_excel: dict = None
):
    """
    Aplica formatação visual e formatação por tipo de dado.
    """

    preferencias_excel = obter_preferencias_excel({
        "preferencias_excel": preferencias_excel or {}
    })

    tema = obter_tema_relatorio_excel(
        modo_tratamento=modo_tratamento,
        preferencias_excel=preferencias_excel
    )

    alinhamento_texto = preferencias_excel.get("alinhamento_texto", "left")

    formatar_texto = valor_ativo(preferencias_excel.get("formatar_texto", 1))
    formatar_numeros = valor_ativo(preferencias_excel.get("formatar_numeros", 1))
    formatar_datas = valor_ativo(preferencias_excel.get("formatar_datas", 1))
    quebrar_texto_preferencia = valor_ativo(
        preferencias_excel.get("quebrar_texto", 0)
    )
    ajustar_colunas = valor_ativo(preferencias_excel.get("ajustar_colunas", 1))
    congelar_cabecalho = valor_ativo(
        preferencias_excel.get("congelar_cabecalho", 1)
    )
    aplicar_filtros = valor_ativo(preferencias_excel.get("aplicar_filtros", 1))
    cores_tipo_dado = valor_ativo(preferencias_excel.get("cores_tipo_dado", 1))

    preenchimento_cabecalho = PatternFill(
        fill_type="solid",
        fgColor=tema["cor_cabecalho"]
    )

    fonte_cabecalho = Font(
        bold=True,
        color=tema["cor_texto_cabecalho"]
    )

    borda_fina = Side(
        style="thin",
        color=tema["cor_borda"]
    )

    borda = Border(
        left=borda_fina,
        right=borda_fina,
        top=borda_fina,
        bottom=borda_fina
    )

    ws.sheet_properties.tabColor = tema["cor_tab"]

    if congelar_cabecalho:
        ws.freeze_panes = "A2"
    else:
        ws.freeze_panes = None

    if ws.title == "Resumo":
        ws.sheet_view.showGridLines = False

    if aplicar_filtros and ws.max_row > 1 and ws.max_column > 1:
        ws.auto_filter.ref = ws.dimensions

    for cell in ws[1]:
        cell.fill = preenchimento_cabecalho
        cell.font = fonte_cabecalho
        cell.alignment = Alignment(
            horizontal=alinhamento_texto,
            vertical="center",
            wrap_text=True
        )
        cell.border = borda

    cabecalhos = {}

    for cell in ws[1]:
        if cell.value:
            cabecalhos[cell.column] = str(cell.value).lower().strip()

    for indice_linha, row in enumerate(ws.iter_rows(min_row=2), start=2):

        ws.row_dimensions[indice_linha].height = 18

        for cell in row:
            nome_coluna = cabecalhos.get(cell.column, "")

            if cores_tipo_dado:
                if indice_linha % 2 == 0:
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=tema["cor_linha_alternada"]
                    )
                else:
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=tema["cor_linha_base"]
                    )

            quebrar_texto = False
            altura_linha = 18

            alinhamento_celula = obter_alinhamento_para_coluna(
                nome_coluna=nome_coluna,
                preferencias_excel=preferencias_excel
            )

            if coluna_e_texto_longo(nome_coluna):
                quebrar_texto = True if formatar_texto else False
                altura_linha = 42

            if quebrar_texto_preferencia and formatar_texto:
                quebrar_texto = True
                altura_linha = max(altura_linha, 30)

            cell.alignment = Alignment(
                horizontal=alinhamento_celula,
                vertical="top",
                wrap_text=quebrar_texto
            )

            cell.border = borda

            if altura_linha > ws.row_dimensions[indice_linha].height:
                ws.row_dimensions[indice_linha].height = altura_linha

            if formatar_numeros and nome_coluna in [
                "percentual_preenchido",
                "percentual_vazio"
            ]:
                cell.number_format = '0.00"%"'

            elif formatar_numeros and nome_coluna in [
                "qtd_preenchidos",
                "qtd_vazios",
                "qtd_unicos",
                "valores_preenchidos",
                "valores_vazios",
                "valores_unicos"
            ]:
                cell.number_format = "0"

            elif formatar_datas and (
                "carimbo" in nome_coluna
                or "timestamp" in nome_coluna
                or "atualizado" in nome_coluna
            ):
                cell.number_format = "dd/mm/yyyy hh:mm"

            elif formatar_datas and (
                "data" in nome_coluna
                or "nascimento" in nome_coluna
                or "inicio" in nome_coluna
                or "fim" in nome_coluna
            ):
                cell.number_format = "dd/mm/yyyy"

            elif formatar_numeros and (
                "valor" in nome_coluna
                or "preco" in nome_coluna
                or "preço" in nome_coluna
                or "custo" in nome_coluna
                or "total" in nome_coluna
                or "pagamento" in nome_coluna
                or "bolsa" in nome_coluna
                or "reembolso" in nome_coluna
                or "auxilio" in nome_coluna
                or "auxílio" in nome_coluna
            ):
                cell.number_format = 'R$ #,##0.00'

            elif coluna_e_identificador(nome_coluna):
                cell.number_format = "@"

            elif (
                "link" in nome_coluna
                or "url" in nome_coluna
                or "foto" in nome_coluna
                or "arquivo" in nome_coluna
                or "documento" in nome_coluna
            ):
                if cell.value:
                    cell.style = "Hyperlink"

            if cores_tipo_dado and nome_coluna == "qualidade_linha":
                valor = str(cell.value).lower().strip()

                if valor == "completa":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="E2F0D9"
                    )

                elif valor == "parcial":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="FFF2CC"
                    )

                elif valor == "incompleta":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="FCE4D6"
                    )

            if cores_tipo_dado and nome_coluna == "status_preenchimento":
                valor = str(cell.value).lower().strip()

                if valor == "completo":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="E2F0D9"
                    )

                elif valor == "parcial":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="FFF2CC"
                    )

                elif valor == "crítico" or valor == "critico":
                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="FCE4D6"
                    )

    if ajustar_colunas:
        for column_cells in ws.columns:
            letra_coluna = column_cells[0].column_letter
            nome_coluna = str(column_cells[0].value).lower().strip() if column_cells[0].value else ""

            tamanho_maximo = 0

            for cell in column_cells:
                if cell.value is not None:
                    tamanho_texto = len(str(cell.value))

                    if tamanho_texto > tamanho_maximo:
                        tamanho_maximo = tamanho_texto

            largura = max(tamanho_maximo + 2, 12)

            if coluna_e_texto_longo(nome_coluna):
                largura = 45

            elif (
                "link" in nome_coluna
                or "url" in nome_coluna
                or "foto" in nome_coluna
                or "arquivo" in nome_coluna
                or "documento" in nome_coluna
            ):
                largura = min(max(largura, 28), 55)

            elif coluna_e_identificador(nome_coluna):
                largura = min(max(largura, 14), 28)

            elif coluna_e_data(nome_coluna):
                largura = min(max(largura, 14), 22)

            elif coluna_e_numero_real(nome_coluna):
                largura = min(max(largura, 12), 22)

            else:
                largura = min(max(largura, 14), 42)

            ws.column_dimensions[letra_coluna].width = largura

    if ws.title == "Resumo":
        ws.column_dimensions["A"].width = 28
        ws.column_dimensions["B"].width = 85

        for row in ws.iter_rows(min_row=2):
            row[0].font = Font(bold=True, color=tema["cor_destaque"])
            row[0].fill = PatternFill(
                fill_type="solid",
                fgColor=tema["cor_resumo_fundo"]
            )
            row[1].alignment = Alignment(
                horizontal=alinhamento_texto,
                wrap_text=True,
                vertical="top"
            )

    aplicar_alinhamento_final_usuario(
        ws=ws,
        preferencias_excel=preferencias_excel
    )

    ws.row_dimensions[1].height = 34


if __name__ == "__main__":
    exportar_relatorio_excel()