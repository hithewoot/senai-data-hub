from datetime import datetime
from pathlib import Path
import uuid
import re
import shutil

from app.db.jobs_repository import (
    criar_registro_job,
    listar_jobs_usuario,
    excluir_job_banco
)


def gerar_job_id(usuario_id: int) -> str:
    """
    Gera um identificador único para cada execução.
    """

    data_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
    codigo_curto = uuid.uuid4().hex[:6]

    return f"{data_hora}_usuario_{usuario_id}_{codigo_curto}"


def criar_pasta_job(usuario_id: int, job_id: str) -> Path:
    """
    Cria a pasta física do job.
    """

    pasta_job = Path("data") / "jobs" / str(usuario_id) / job_id
    pasta_job.mkdir(parents=True, exist_ok=True)

    return pasta_job


def limpar_nome_arquivo(nome_arquivo: str) -> str:
    """
    Limpa o nome do arquivo para evitar caracteres problemáticos no Windows.
    Mantém acentos e espaços, mas remove caracteres inválidos.
    """

    nome = str(nome_arquivo).strip()

    if not nome:
        nome = "relatorio_etl.xlsx"

    nome_base = Path(nome).stem

    # Remove caracteres inválidos para nome de arquivo no Windows:
    # < > : " / \ | ? *
    nome_base = re.sub(r'[<>:"/\\|?*]', "_", nome_base)

    # Remove espaços duplicados.
    nome_base = re.sub(r"\s+", " ", nome_base).strip()

    if not nome_base:
        nome_base = "relatorio_etl"

    return nome_base


def gerar_nome_relatorio_final(
    nome_arquivo_original: str,
    formato_relatorio: str
) -> str:
    """
    Gera o nome final do relatório usando o nome do arquivo original.
    """

    nome_base = limpar_nome_arquivo(nome_arquivo_original)
    formato = str(formato_relatorio).lower().strip()

    if formato == "pdf":
        extensao = "pdf"

    elif formato == "csv":
        extensao = "csv"

    else:
        extensao = "xlsx"

    return f"{nome_base}_RELATORIO_ETL.{extensao}"


def montar_caminhos_job(
    pasta_job: Path,
    formato_relatorio: str,
    nome_arquivo_original: str = ""
) -> dict:
    """
    Monta todos os caminhos de saída de uma execução.
    """

    nome_relatorio = gerar_nome_relatorio_final(
        nome_arquivo_original=nome_arquivo_original,
        formato_relatorio=formato_relatorio
    )

    return {
        "arquivo_tratado": str(pasta_job / "dados_tratados.csv"),
        "arquivo_erros": str(pasta_job / "erros_etl.csv"),
        "arquivo_diagnostico": str(pasta_job / "diagnostico.csv"),
        "arquivo_resumo_erros": str(pasta_job / "resumo_erros.csv"),
        "arquivo_log": str(pasta_job / "log_execucao.csv"),
        "arquivo_relatorio": str(pasta_job / nome_relatorio)
    }


def criar_job_execucao(
    usuario_id: int,
    config: dict
) -> dict:
    """
    Cria uma execução isolada para o usuário.
    """

    job_id = gerar_job_id(usuario_id)
    pasta_job = criar_pasta_job(usuario_id, job_id)

    formato_relatorio = config.get("formato_relatorio", "excel")
    nome_arquivo_original = config.get("nome_arquivo_original", "")

    caminhos = montar_caminhos_job(
        pasta_job=pasta_job,
        formato_relatorio=formato_relatorio,
        nome_arquivo_original=nome_arquivo_original
    )

    criar_registro_job(
        job_id=job_id,
        usuario_id=usuario_id,
        nome_arquivo_original=nome_arquivo_original,
        caminho_arquivo=config.get("caminho_arquivo", ""),
        aba_origem=config.get("aba_origem", "__TODAS_ABAS__"),
        modo_tratamento=config.get("modo_tratamento", "automatico"),
        formato_relatorio=formato_relatorio,
        pasta_job=str(pasta_job)
    )

    limpar_jobs_antigos_usuario(
        usuario_id=usuario_id,
        manter_ultimos=10
    )

    return {
        "job_id": job_id,
        "usuario_id": usuario_id,
        "pasta_job": str(pasta_job),
        "config": config,
        "caminhos": caminhos
    }


def limpar_jobs_antigos_usuario(
    usuario_id: int,
    manter_ultimos: int = 10
):
    """
    Mantém apenas os últimos jobs do usuário.

    Remove do disco e do banco os jobs mais antigos.
    """

    jobs = listar_jobs_usuario(
        usuario_id=usuario_id,
        limite=500
    )

    if len(jobs) <= manter_ultimos:
        return {
            "removidos": 0,
            "mensagem": "Nenhum job antigo para remover."
        }

    jobs_para_remover = jobs[manter_ultimos:]

    total_removidos = 0

    for job in jobs_para_remover:
        job_id = job["job_id"]
        pasta_job = job["pasta_job"]

        if pasta_job:
            caminho_pasta = Path(pasta_job)

            if caminho_pasta.exists():
                shutil.rmtree(caminho_pasta)

        excluir_job_banco(job_id)
        total_removidos += 1

    return {
        "removidos": total_removidos,
        "mensagem": f"{total_removidos} jobs antigos foram removidos."
    }
