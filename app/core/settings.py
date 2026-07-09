from pathlib import Path
import os

# ============================================================
# BASE DO PROJETO
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

# ============================================================
# AMBIENTE
# ============================================================

ENVIRONMENT = os.getenv("ENVIRONMENT", "local").strip().lower()

IS_PRODUCTION = ENVIRONMENT in ["production", "prod", "render"]

# ============================================================
# DIRETÓRIOS PRINCIPAIS
# ============================================================

DATA_DIR = Path(
    os.getenv(
        "DATA_DIR",
        str(BASE_DIR / "data")
    )
).resolve()

DATABASE_DIR = DATA_DIR / "database"

PASTA_UPLOADS = DATA_DIR / "uploads"
PASTA_JOBS = DATA_DIR / "jobs"
PASTA_LOGS = DATA_DIR / "logs"
PASTA_PROCESSED = DATA_DIR / "processed"
PASTA_RAW = DATA_DIR / "raw"

# ============================================================
# STATIC E TEMPLATES
# ============================================================

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# ============================================================
# BANCO DE DADOS
# ============================================================

CAMINHO_BANCO = DATABASE_DIR / "sistema_etl.db"

# ============================================================
# SEGURANÇA
# ============================================================

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "troque-essa-chave-em-producao"
)

SESSION_COOKIE_NAME = os.getenv(
    "SESSION_COOKIE_NAME",
    "sistema_etl_session"
)

SESSION_HTTPS_ONLY = os.getenv(
    "SESSION_HTTPS_ONLY",
    "false"
).strip().lower() in ["1", "true", "yes", "sim"]

# ============================================================
# CRIAÇÃO DAS PASTAS
# ============================================================

for pasta in [
    DATA_DIR,
    DATABASE_DIR,
    PASTA_UPLOADS,
    PASTA_JOBS,
    PASTA_LOGS,
    PASTA_PROCESSED,
    PASTA_RAW
]:
    pasta.mkdir(parents=True, exist_ok=True)

# ============================================================
# USUÁRIO ADMINISTRADOR INICIAL
# ============================================================

ADMIN_NOME = os.getenv(
    "ADMIN_NOME",
    "Administrador"
)

ADMIN_EMAIL = os.getenv(
    "ADMIN_EMAIL",
    "admin@senai.local"
)

ADMIN_SENHA = os.getenv(
    "ADMIN_SENHA",
    "admin123"
)

ADMIN_PERFIL = os.getenv(
    "ADMIN_PERFIL",
    "admin"
)