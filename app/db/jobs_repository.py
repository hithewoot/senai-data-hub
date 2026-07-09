from datetime import datetime

from app.database import conectar_banco


def criar_registro_job(
    job_id: str,
    usuario_id: int,
    nome_arquivo_original: str,
    caminho_arquivo: str,
    aba_origem: str,
    modo_tratamento: str,
    formato_relatorio: str,
    pasta_job: str
):
    """
    Cria um registro de execução no banco.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO jobs_execucao (
            job_id,
            usuario_id,
            nome_arquivo_original,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            formato_relatorio,
            pasta_job,
            status,
            mensagem,
            criado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            job_id,
            usuario_id,
            nome_arquivo_original,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            formato_relatorio,
            pasta_job,
            "criado",
            "Job criado e aguardando execução.",
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()


def atualizar_status_job(
    job_id: str,
    status: str,
    mensagem: str = "",
    caminho_relatorio: str = "",
    linhas_lidas: int = 0,
    linhas_tratadas: int = 0,
    linhas_com_erro: int = 0
):
    """
    Atualiza o status de uma execução.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        UPDATE jobs_execucao
        SET status = ?,
            mensagem = ?,
            caminho_relatorio = ?,
            linhas_lidas = ?,
            linhas_tratadas = ?,
            linhas_com_erro = ?,
            finalizado_em = ?
        WHERE job_id = ?
        """,
        (
            status,
            mensagem,
            caminho_relatorio,
            linhas_lidas,
            linhas_tratadas,
            linhas_com_erro,
            datetime.now().isoformat(),
            job_id
        )
    )

    conexao.commit()
    conexao.close()


def buscar_ultimo_job_usuario(usuario_id: int):
    """
    Busca o último job criado por um usuário.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT *
        FROM jobs_execucao
        WHERE usuario_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (usuario_id,)
    )

    job = cursor.fetchone()
    conexao.close()

    return job


def buscar_job_por_id(job_id: str):
    """
    Busca um job específico pelo job_id.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT *
        FROM jobs_execucao
        WHERE job_id = ?
        """,
        (job_id,)
    )

    job = cursor.fetchone()
    conexao.close()

    return job


def buscar_job_usuario_por_id(usuario_id: int, job_id: str):
    """
    Busca um job específico garantindo que ele pertence ao usuário logado.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT *
        FROM jobs_execucao
        WHERE usuario_id = ?
          AND job_id = ?
        """,
        (usuario_id, job_id)
    )

    job = cursor.fetchone()
    conexao.close()

    return job


def listar_jobs_usuario(usuario_id: int, limite: int = 100):
    """
    Lista os jobs de um usuário do mais recente para o mais antigo.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT
            id,
            job_id,
            usuario_id,
            nome_arquivo_original,
            caminho_arquivo,
            aba_origem,
            modo_tratamento,
            formato_relatorio,
            caminho_relatorio,
            pasta_job,
            linhas_lidas,
            linhas_tratadas,
            linhas_com_erro,
            status,
            mensagem,
            criado_em,
            finalizado_em
        FROM jobs_execucao
        WHERE usuario_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (usuario_id, limite)
    )

    jobs = cursor.fetchall()
    conexao.close()

    return [
        dict(job)
        for job in jobs
    ]


def excluir_job_banco(job_id: str):
    """
    Remove um job do banco pelo job_id.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        DELETE FROM jobs_execucao
        WHERE job_id = ?
        """,
        (job_id,)
    )

    conexao.commit()
    conexao.close()

def excluir_jobs_usuario(usuario_id: int):
    """
    Remove todos os jobs de um usuário do banco.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        DELETE FROM jobs_execucao
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    conexao.commit()
    conexao.close()
