import os
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


def obter_variavel_obrigatoria(nome: str) -> str:
    valor = os.getenv(nome)

    if not valor:
        raise RuntimeError(f"Variável de ambiente obrigatória não configurada: {nome}")

    return valor


SECRET_KEY = obter_variavel_obrigatoria("SECRET_KEY")

ADMIN_NOME = os.getenv("ADMIN_NOME", "Administrador")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@etl.local")
ADMIN_SENHA = os.getenv("ADMIN_SENHA", "")
ADMIN_PERFIL = os.getenv("ADMIN_PERFIL", "admin")

AMBIENTE = os.getenv("AMBIENTE", "desenvolvimento")

BASE_DIR = Path(__file__).resolve().parents[2]

PASTA_DATA = BASE_DIR / "data"
PASTA_UPLOADS = PASTA_DATA / "uploads"
PASTA_JOBS = PASTA_DATA / "jobs"
PASTA_DATABASE = BASE_DIR / "database"