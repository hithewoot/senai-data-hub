from datetime import datetime
from passlib.context import CryptContext

from app.database import conectar_banco

from app.core.settings import ADMIN_NOME, ADMIN_EMAIL, ADMIN_SENHA, ADMIN_PERFIL


pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)


def gerar_hash_senha(senha: str) -> str:
    """
    Gera um hash seguro da senha.
    """

    return pwd_context.hash(senha)


def verificar_senha(senha_digitada: str, senha_hash: str) -> bool:
    """
    Confere se a senha digitada bate com o hash salvo no banco.
    """

    return pwd_context.verify(senha_digitada, senha_hash)


def buscar_usuario_por_email(email: str):
    """
    Busca usuário pelo e-mail.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT id, nome, email, senha_hash, perfil, ativo
        FROM usuarios
        WHERE email = ?
        """,
        (email,)
    )

    usuario = cursor.fetchone()
    conexao.close()

    return usuario


def criar_usuario_inicial():
    """
    Cria um usuário admin padrão caso ainda não exista nenhum usuário.

    Depois você pode trocar a senha.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
    total = cursor.fetchone()["total"]

    if total == 0:
        senha_hash = gerar_hash_senha("admin123")

        cursor.execute(
            """
            INSERT INTO usuarios (
                nome,
                email,
                senha_hash,
                perfil,
                ativo,
                criado_em
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "Administrador",
                "admin@etl.local",
                senha_hash,
                "admin",
                1,
                datetime.now().isoformat()
            )
        )

        conexao.commit()

    conexao.close()


def autenticar_usuario(email: str, senha: str):
    """
    Valida login e senha.
    """

    usuario = buscar_usuario_por_email(email)

    if usuario is None:
        return None

    if usuario["ativo"] != 1:
        return None

    if not verificar_senha(senha, usuario["senha_hash"]):
        return None

    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "perfil": usuario["perfil"]
    }


def usuario_e_admin(usuario: dict) -> bool:

    """
    Verifica se o usuário logado é administrador.
    """

    if not usuario:
        return False

    return usuario.get("perfil") == "admin"


def criar_usuario_inicial():
    """
    Cria o usuário administrador inicial usando variáveis do arquivo .env.

    Não usa senha fixa no código.
    """

    if not ADMIN_SENHA:
        print("ADMIN_SENHA não configurada no .env. Usuário admin inicial não foi criado.")
        return

    usuario_existente = buscar_usuario_por_email(ADMIN_EMAIL)

    if usuario_existente:
        return

    senha_hash = gerar_hash_senha(ADMIN_SENHA)

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO usuarios (nome, email, senha_hash, perfil, ativo, criado_em)
        VALUES (?, ?, ?, ?, 1, datetime('now'))
        """,
        (
            ADMIN_NOME,
            ADMIN_EMAIL,
            senha_hash,
            ADMIN_PERFIL
        )
    )

    conexao.commit()
    conexao.close()

    print(f"Usuário administrador inicial criado: {ADMIN_EMAIL}")


def criar_usuario(
    nome: str,
    email: str,
    senha: str,
    perfil: str = "usuario"
):
    """
    Cria um novo usuário no sistema.

    Retorna:
    - (True, mensagem) se criar com sucesso
    - (False, mensagem) se houver erro de validação
    """

    nome = str(nome).strip()
    email = str(email).strip().lower()
    senha = str(senha).strip()
    perfil = str(perfil).strip().lower()

    if not nome:
        return False, "Informe o nome do usuário."

    if not email:
        return False, "Informe o e-mail do usuário."

    if "@" not in email:
        return False, "Informe um e-mail válido."

    if not senha:
        return False, "Informe a senha."

    if len(senha) < 6:
        return False, "A senha precisa ter pelo menos 6 caracteres."

    if perfil not in ["admin", "usuario"]:
        perfil = "usuario"

    usuario_existente = buscar_usuario_por_email(email)

    if usuario_existente:
        return False, "Já existe um usuário cadastrado com este e-mail."

    senha_hash = gerar_hash_senha(senha)

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO usuarios (
            nome,
            email,
            senha_hash,
            perfil,
            ativo,
            criado_em
        )
        VALUES (?, ?, ?, ?, 1, ?)
        """,
        (
            nome,
            email,
            senha_hash,
            perfil,
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()

    return True, "Usuário criado com sucesso."

