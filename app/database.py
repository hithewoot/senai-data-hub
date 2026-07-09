import sqlite3
from pathlib import Path
from datetime import datetime


CAMINHO_BANCO = Path("database") / "sistema_etl.db"


def conectar_banco():
    """
    Abre conexão com o banco SQLite local.
    """

    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)

    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row

    return conexao


def inicializar_banco():
    """
    Cria as tabelas principais do sistema, caso ainda não existam.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    # ============================================================
    # USUÁRIOS
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            perfil TEXT NOT NULL,
            ativo INTEGER DEFAULT 1,
            criado_em TEXT
        )
        """
    )

    # ============================================================
    # CONFIGURAÇÕES DO PIPELINE POR USUÁRIO
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS configuracoes_usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER UNIQUE,
            caminho_arquivo TEXT DEFAULT '',
            aba_origem TEXT DEFAULT '__TODAS_ABAS__',
            modo_tratamento TEXT DEFAULT 'automatico',
            nome_arquivo_original TEXT DEFAULT '',
            formato_relatorio TEXT DEFAULT 'excel',
            atualizado_em TEXT,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    # ============================================================
    # HISTÓRICO ANTIGO DE ARQUIVOS
    # Mantido para compatibilidade com partes antigas do sistema.
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS historico_arquivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            nome_arquivo_original TEXT,
            caminho_arquivo TEXT,
            nome_relatorio TEXT,
            caminho_relatorio TEXT,
            modo_tratamento TEXT,
            aba_origem TEXT,
            linhas_lidas INTEGER,
            linhas_tratadas INTEGER,
            linhas_com_erro INTEGER,
            criado_em TEXT,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    # ============================================================
    # JOBS DE EXECUÇÃO
    # Cada execução do pipeline gera um job separado.
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs_execucao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT UNIQUE NOT NULL,
            usuario_id INTEGER NOT NULL,
            nome_arquivo_original TEXT,
            caminho_arquivo TEXT,
            aba_origem TEXT,
            modo_tratamento TEXT,
            formato_relatorio TEXT,
            caminho_relatorio TEXT,
            pasta_job TEXT,
            linhas_lidas INTEGER DEFAULT 0,
            linhas_tratadas INTEGER DEFAULT 0,
            linhas_com_erro INTEGER DEFAULT 0,
            status TEXT DEFAULT 'criado',
            mensagem TEXT,
            criado_em TEXT,
            finalizado_em TEXT,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    # ============================================================
    # PERFIL PROFISSIONAL DO USUÁRIO
    # Guarda informações de apresentação e identificação.
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS perfil_usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER UNIQUE NOT NULL,
            nome_completo TEXT DEFAULT '',
            email_profissional TEXT DEFAULT '',
            area TEXT DEFAULT '',
            cargo TEXT DEFAULT '',
            unidade TEXT DEFAULT '',
            icone TEXT DEFAULT '',
            tema_interface TEXT DEFAULT 'corporativo',
            atualizado_em TEXT,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    # ============================================================
    # PREFERÊNCIAS DE FORMATAÇÃO DO EXCEL
    # Guarda como cada usuário quer que o relatório seja formatado.
    # ============================================================

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS preferencias_excel (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER UNIQUE NOT NULL,
            modo_formatacao TEXT DEFAULT 'simples',
            alinhamento_texto TEXT DEFAULT 'left',
            alinhamento_numero TEXT DEFAULT 'right',
            alinhamento_data TEXT DEFAULT 'center',
            formatar_texto INTEGER DEFAULT 1,
            formatar_numeros INTEGER DEFAULT 1,
            formatar_datas INTEGER DEFAULT 1,
            quebrar_texto INTEGER DEFAULT 0,
            ajustar_colunas INTEGER DEFAULT 1,
            congelar_cabecalho INTEGER DEFAULT 1,
            aplicar_filtros INTEGER DEFAULT 1,
            cores_tipo_dado INTEGER DEFAULT 1,
            tema_relatorio TEXT DEFAULT 'senai_azul',
            atualizado_em TEXT,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    conexao.commit()
    conexao.close()

    # Garante compatibilidade caso o banco antigo já exista.
    aplicar_migracoes_basicas()


def aplicar_migracoes_basicas():
    """
    Adiciona colunas novas em bancos antigos sem apagar dados.
    """

    adicionar_coluna_se_nao_existir(
        nome_tabela="jobs_execucao",
        nome_coluna="pasta_job",
        definicao_coluna="TEXT"
    )

    adicionar_coluna_se_nao_existir(
        nome_tabela="jobs_execucao",
        nome_coluna="caminho_relatorio",
        definicao_coluna="TEXT"
    )

    adicionar_coluna_se_nao_existir(
        nome_tabela="perfil_usuario",
        nome_coluna="tema_interface",
        definicao_coluna="TEXT DEFAULT 'corporativo'"
    )

    adicionar_coluna_se_nao_existir(
        nome_tabela="preferencias_excel",
        nome_coluna="tema_relatorio",
        definicao_coluna="TEXT DEFAULT 'senai_azul'"
    )


def adicionar_coluna_se_nao_existir(
    nome_tabela: str,
    nome_coluna: str,
    definicao_coluna: str
):
    """
    Adiciona uma coluna no SQLite somente se ela ainda não existir.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(f"PRAGMA table_info({nome_tabela})")

    colunas_existentes = [
        linha["name"]
        for linha in cursor.fetchall()
    ]

    if nome_coluna not in colunas_existentes:
        cursor.execute(
            f"ALTER TABLE {nome_tabela} ADD COLUMN {nome_coluna} {definicao_coluna}"
        )

        conexao.commit()

    conexao.close()


# ============================================================
# PERFIL PROFISSIONAL DO USUÁRIO
# ============================================================

def obter_perfil_usuario(usuario_id: int):
    """
    Busca o perfil profissional do usuário.

    Se ainda não existir, cria um perfil padrão com base na tabela usuarios.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT 
            p.id,
            p.usuario_id,
            p.nome_completo,
            p.email_profissional,
            p.area,
            p.cargo,
            p.unidade,
            p.icone,
            p.tema_interface,
            p.atualizado_em
        FROM perfil_usuario p
        WHERE p.usuario_id = ?
        """,
        (usuario_id,)
    )

    perfil = cursor.fetchone()

    if perfil:
        conexao.close()
        return dict(perfil)

    cursor.execute(
        """
        SELECT id, nome, email
        FROM usuarios
        WHERE id = ?
        """,
        (usuario_id,)
    )

    usuario = cursor.fetchone()

    if usuario is None:
        conexao.close()
        return {
            "usuario_id": usuario_id,
            "nome_completo": "",
            "email_profissional": "",
            "area": "",
            "cargo": "",
            "unidade": "",
            "icone": "U",
            "tema_interface": "corporativo",
            "atualizado_em": ""
        }

    nome = usuario["nome"] or ""
    email = usuario["email"] or ""

    icone = gerar_icone_padrao(nome)

    cursor.execute(
        """
        INSERT INTO perfil_usuario (
            usuario_id,
            nome_completo,
            email_profissional,
            area,
            cargo,
            unidade,
            icone,
            tema_interface,
            atualizado_em
        )
        VALUES (?, ?, ?, '', '', '', ?, 'corporativo', ?)
        """,
        (
            usuario_id,
            nome,
            email,
            icone,
            datetime.now().isoformat()
        )
    )

    conexao.commit()

    cursor.execute(
        """
        SELECT 
            id,
            usuario_id,
            nome_completo,
            email_profissional,
            area,
            cargo,
            unidade,
            icone,
            tema_interface,
            atualizado_em
        FROM perfil_usuario
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    perfil = cursor.fetchone()
    conexao.close()

    return dict(perfil)


def salvar_perfil_usuario(
    usuario_id: int,
    nome_completo: str,
    email_profissional: str,
    area: str,
    cargo: str,
    unidade: str,
    icone: str,
    tema_interface: str
):
    """
    Salva ou atualiza o perfil profissional do usuário.
    """

    nome_completo = str(nome_completo or "").strip()
    email_profissional = str(email_profissional or "").strip().lower()
    area = str(area or "").strip()
    cargo = str(cargo or "").strip()
    unidade = str(unidade or "").strip()
    icone = str(icone or "").strip().upper()
    tema_interface = str(tema_interface or "corporativo").strip()

    if not icone:
        icone = gerar_icone_padrao(nome_completo)

    if len(icone) > 2:
        icone = icone[:2]

    if tema_interface not in ["corporativo", "claro", "escuro"]:
        tema_interface = "corporativo"

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO perfil_usuario (
            usuario_id,
            nome_completo,
            email_profissional,
            area,
            cargo,
            unidade,
            icone,
            tema_interface,
            atualizado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(usuario_id) DO UPDATE SET
            nome_completo = excluded.nome_completo,
            email_profissional = excluded.email_profissional,
            area = excluded.area,
            cargo = excluded.cargo,
            unidade = excluded.unidade,
            icone = excluded.icone,
            tema_interface = excluded.tema_interface,
            atualizado_em = excluded.atualizado_em
        """,
        (
            usuario_id,
            nome_completo,
            email_profissional,
            area,
            cargo,
            unidade,
            icone,
            tema_interface,
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()

    return obter_perfil_usuario(usuario_id)


def gerar_icone_padrao(nome: str) -> str:
    """
    Gera iniciais automáticas para o avatar do usuário.
    """

    nome = str(nome or "").strip()

    if not nome:
        return "U"

    partes = [
        parte
        for parte in nome.split()
        if parte.strip()
    ]

    if len(partes) == 1:
        return partes[0][:2].upper()

    return f"{partes[0][0]}{partes[-1][0]}".upper()


# ============================================================
# PREFERÊNCIAS DE FORMATAÇÃO DO EXCEL
# ============================================================

def obter_preferencias_excel(usuario_id: int):
    """
    Busca as preferências de formatação Excel do usuário.

    Se ainda não existir, cria um registro padrão.
    """

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        SELECT
            id,
            usuario_id,
            modo_formatacao,
            alinhamento_texto,
            alinhamento_numero,
            alinhamento_data,
            formatar_texto,
            formatar_numeros,
            formatar_datas,
            quebrar_texto,
            ajustar_colunas,
            congelar_cabecalho,
            aplicar_filtros,
            cores_tipo_dado,
            tema_relatorio,
            atualizado_em
        FROM preferencias_excel
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    preferencias = cursor.fetchone()

    if preferencias:
        conexao.close()
        return dict(preferencias)

    cursor.execute(
        """
        INSERT INTO preferencias_excel (
            usuario_id,
            modo_formatacao,
            alinhamento_texto,
            alinhamento_numero,
            alinhamento_data,
            formatar_texto,
            formatar_numeros,
            formatar_datas,
            quebrar_texto,
            ajustar_colunas,
            congelar_cabecalho,
            aplicar_filtros,
            cores_tipo_dado,
            tema_relatorio,
            atualizado_em
        )
        VALUES (?, 'simples', 'left', 'right', 'center', 1, 1, 1, 0, 1, 1, 1, 1, 'senai_azul', ?)
        """,
        (
            usuario_id,
            datetime.now().isoformat()
        )
    )

    conexao.commit()

    cursor.execute(
        """
        SELECT
            id,
            usuario_id,
            modo_formatacao,
            alinhamento_texto,
            alinhamento_numero,
            alinhamento_data,
            formatar_texto,
            formatar_numeros,
            formatar_datas,
            quebrar_texto,
            ajustar_colunas,
            congelar_cabecalho,
            aplicar_filtros,
            cores_tipo_dado,
            tema_relatorio,
            atualizado_em
        FROM preferencias_excel
        WHERE usuario_id = ?
        """,
        (usuario_id,)
    )

    preferencias = cursor.fetchone()
    conexao.close()

    return dict(preferencias)


def salvar_preferencias_excel(
    usuario_id: int,
    modo_formatacao: str,
    alinhamento_texto: str,
    alinhamento_numero: str,
    alinhamento_data: str,
    formatar_texto,
    formatar_numeros,
    formatar_datas,
    quebrar_texto,
    ajustar_colunas,
    congelar_cabecalho,
    aplicar_filtros,
    cores_tipo_dado,
    tema_relatorio: str
):
    """
    Salva ou atualiza as preferências de formatação do Excel.
    """

    modo_formatacao = validar_opcao(
        valor=modo_formatacao,
        permitidos=["simples", "avancado"],
        padrao="simples"
    )

    alinhamento_texto = validar_opcao(
        valor=alinhamento_texto,
        permitidos=["left", "center", "right"],
        padrao="left"
    )

    alinhamento_numero = validar_opcao(
        valor=alinhamento_numero,
        permitidos=["left", "center", "right"],
        padrao="right"
    )

    alinhamento_data = validar_opcao(
        valor=alinhamento_data,
        permitidos=["left", "center", "right"],
        padrao="center"
    )

    tema_relatorio = validar_opcao(
        valor=tema_relatorio,
        permitidos=["senai_azul", "senai_vermelho", "executivo"],
        padrao="senai_azul"
    )

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        INSERT INTO preferencias_excel (
            usuario_id,
            modo_formatacao,
            alinhamento_texto,
            alinhamento_numero,
            alinhamento_data,
            formatar_texto,
            formatar_numeros,
            formatar_datas,
            quebrar_texto,
            ajustar_colunas,
            congelar_cabecalho,
            aplicar_filtros,
            cores_tipo_dado,
            tema_relatorio,
            atualizado_em
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(usuario_id) DO UPDATE SET
            modo_formatacao = excluded.modo_formatacao,
            alinhamento_texto = excluded.alinhamento_texto,
            alinhamento_numero = excluded.alinhamento_numero,
            alinhamento_data = excluded.alinhamento_data,
            formatar_texto = excluded.formatar_texto,
            formatar_numeros = excluded.formatar_numeros,
            formatar_datas = excluded.formatar_datas,
            quebrar_texto = excluded.quebrar_texto,
            ajustar_colunas = excluded.ajustar_colunas,
            congelar_cabecalho = excluded.congelar_cabecalho,
            aplicar_filtros = excluded.aplicar_filtros,
            cores_tipo_dado = excluded.cores_tipo_dado,
            tema_relatorio = excluded.tema_relatorio,
            atualizado_em = excluded.atualizado_em
        """,
        (
            usuario_id,
            modo_formatacao,
            alinhamento_texto,
            alinhamento_numero,
            alinhamento_data,
            converter_checkbox_para_inteiro(formatar_texto),
            converter_checkbox_para_inteiro(formatar_numeros),
            converter_checkbox_para_inteiro(formatar_datas),
            converter_checkbox_para_inteiro(quebrar_texto),
            converter_checkbox_para_inteiro(ajustar_colunas),
            converter_checkbox_para_inteiro(congelar_cabecalho),
            converter_checkbox_para_inteiro(aplicar_filtros),
            converter_checkbox_para_inteiro(cores_tipo_dado),
            tema_relatorio,
            datetime.now().isoformat()
        )
    )

    conexao.commit()
    conexao.close()

    return obter_preferencias_excel(usuario_id)


def converter_checkbox_para_inteiro(valor) -> int:
    """
    Converte valores vindos do frontend para 0 ou 1.
    """

    if isinstance(valor, bool):
        return 1 if valor else 0

    valor = str(valor or "").strip().lower()

    if valor in ["1", "true", "on", "yes", "sim", "checked"]:
        return 1

    return 0


def validar_opcao(valor: str, permitidos: list, padrao: str) -> str:
    """
    Garante que o valor recebido esteja dentro das opções permitidas.
    """

    valor = str(valor or "").strip()

    if valor in permitidos:
        return valor

    return padrao