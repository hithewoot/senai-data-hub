# Importa a biblioteca json.
# Ela permite ler e escrever arquivos no formato JSON.
import json


# Caminho do arquivo onde ficará a configuração atual do pipeline.
CAMINHO_CONFIG_RUNTIME = "runtime/pipeline_config.json"


def carregar_configuracao_runtime() -> dict:
    """
    Lê o arquivo runtime/pipeline_config.json
    e retorna as configurações atuais do pipeline.

    Esse arquivo guarda:
    - caminho do arquivo Excel
    - nome da aba
    - modo de tratamento
    """

    # Abre o arquivo JSON em modo leitura.
    with open(CAMINHO_CONFIG_RUNTIME, "r", encoding="utf-8") as arquivo:

        # Converte o conteúdo JSON para dicionário Python.
        configuracao = json.load(arquivo)

    # Retorna a configuração carregada.
    return configuracao


def salvar_configuracao_runtime(
    caminho_arquivo: str,
    aba_origem: str,
    modo_tratamento: str,
    nome_arquivo_original: str = "",
    formato_relatorio: str = "excel"
):
    """
    Salva as configurações escolhidas pelo usuário na interface.
    """

    configuracao = {
        "caminho_arquivo": caminho_arquivo,
        "aba_origem": aba_origem,
        "modo_tratamento": modo_tratamento,
        "nome_arquivo_original": nome_arquivo_original,
        "formato_relatorio": formato_relatorio
    }

    with open(CAMINHO_CONFIG_RUNTIME, "w", encoding="utf-8") as arquivo:
        json.dump(
            configuracao,
            arquivo,
            ensure_ascii=False,
            indent=4
        )


from datetime import datetime

from app.database import conectar_banco


def carregar_configuracao_usuario(usuario_id: int) -> dict:
    """
    Carrega a configuração individual de um usuário.

    Se o usuário ainda não tiver configuração, retorna uma configuração limpa.
    """

    configuracao_padrao = {
        "caminho_arquivo": "",
        "aba_origem": "__TODAS_ABAS__",
        "modo_tratamento": "automatico",
        "nome_arquivo_original": "",
        "formato_relatorio": "excel"
    }

    if not usuario_id:
        return configuracao_padrao

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT caminho_arquivo,
               aba_origem,
               modo_tratamento,
               nome_arquivo_original,
               formato_relatorio
        FROM configuracoes_usuario
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    linha = cursor.fetchone()
    conexao.close()

    if linha is None:
        return configuracao_padrao

    return {
        "caminho_arquivo": linha["caminho_arquivo"] or "",
        "aba_origem": linha["aba_origem"] or "__TODAS_ABAS__",
        "modo_tratamento": linha["modo_tratamento"] or "automatico",
        "nome_arquivo_original": linha["nome_arquivo_original"] or "",
        "formato_relatorio": linha["formato_relatorio"] or "excel"
    }


def salvar_configuracao_usuario(
    usuario_id: int,
    caminho_arquivo: str,
    aba_origem: str,
    modo_tratamento: str,
    nome_arquivo_original: str = "",
    formato_relatorio: str = "excel"
):
    """
    Salva ou atualiza a configuração individual do usuário.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO configuracoes_usuario (
            usuario_id,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            nome_arquivo_original,
            formato_relatorio,
            atualizado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(usuario_id)
        DO UPDATE SET
            caminho_arquivo = excluded.caminho_arquivo,
            aba_origem = excluded.aba_origem,
            modo_tratamento = excluded.modo_tratamento,
            nome_arquivo_original = excluded.nome_arquivo_original,
            formato_relatorio = excluded.formato_relatorio,
            atualizado_em = excluded.atualizado_em
        """,
        (
            usuario_id,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            nome_arquivo_original,
            formato_relatorio,
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()


from datetime import datetime

from app.database import conectar_banco


def configuracao_padrao_usuario() -> dict:
    """
    Configuração inicial para um usuário novo.
    """

    return {
        "caminho_arquivo": "",
        "aba_origem": "__TODAS_ABAS__",
        "modo_tratamento": "automatico",
        "nome_arquivo_original": "",
        "formato_relatorio": "excel"
    }


def carregar_configuracao_usuario(usuario_id: int) -> dict:
    """
    Carrega a configuração individual de um usuário.
    """

    if not usuario_id:
        return configuracao_padrao_usuario()

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT caminho_arquivo,
               aba_origem,
               modo_tratamento,
               nome_arquivo_original,
               formato_relatorio
        FROM configuracoes_usuario
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    linha = cursor.fetchone()
    conexao.close()

    if linha is None:
        return configuracao_padrao_usuario()

    return {
        "caminho_arquivo": linha["caminho_arquivo"] or "",
        "aba_origem": linha["aba_origem"] or "__TODAS_ABAS__",
        "modo_tratamento": linha["modo_tratamento"] or "automatico",
        "nome_arquivo_original": linha["nome_arquivo_original"] or "",
        "formato_relatorio": linha["formato_relatorio"] or "excel"
    }


def salvar_configuracao_usuario(
    usuario_id: int,
    caminho_arquivo: str,
    aba_origem: str,
    modo_tratamento: str,
    nome_arquivo_original: str = "",
    formato_relatorio: str = "excel"
):
    """
    Salva ou atualiza a configuração individual do usuário.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO configuracoes_usuario (
            usuario_id,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            nome_arquivo_original,
            formato_relatorio,
            atualizado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(usuario_id)
        DO UPDATE SET
            caminho_arquivo = excluded.caminho_arquivo,
            aba_origem = excluded.aba_origem,
            modo_tratamento = excluded.modo_tratamento,
            nome_arquivo_original = excluded.nome_arquivo_original,
            formato_relatorio = excluded.formato_relatorio,
            atualizado_em = excluded.atualizado_em
        """,
        (
            usuario_id,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            nome_arquivo_original,
            formato_relatorio,
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()
