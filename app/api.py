from pathlib import Path
from datetime import datetime
import os
import shutil
import csv

from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    PageBreak
)

from app.core.settings import (
    SECRET_KEY,
    SESSION_COOKIE_NAME,
    SESSION_HTTPS_ONLY,
    PASTA_JOBS,
    PASTA_UPLOADS,
    STATIC_DIR,
    TEMPLATES_DIR
)

from app.database import (
    inicializar_banco,
    obter_perfil_usuario,
    salvar_perfil_usuario,
    obter_preferencias_excel,
    salvar_preferencias_excel
)

from app.auth import (
    criar_usuario_inicial,
    autenticar_usuario,
    usuario_e_admin,
    criar_usuario
)

from app.runtime_config import (
    carregar_configuracao_usuario,
    salvar_configuracao_usuario,
    salvar_configuracao_runtime
)

from app.excel_reader import listar_abas_excel

from app.run_pipeline import executar_pipeline_completo

from app.services.job_service import criar_job_execucao

from app.db.jobs_repository import (
    atualizar_status_job,
    buscar_ultimo_job_usuario,
    listar_jobs_usuario,
    buscar_job_usuario_por_id,
    excluir_jobs_usuario
)

from app.config import (
    CAMINHO_LOG_EXECUCOES,
    CAMINHO_ARQUIVO_ERROS,
    CAMINHO_ARQUIVO_DIAGNOSTICO,
    CAMINHO_RESUMO_ERROS
)


# ============================================================
# APLICAÇÃO FASTAPI
# ============================================================

app = FastAPI(
    title="Sistema ETL WorldSkills",
    description="Painel profissional para automação de dados WorldSkills",
    version="1.0.0"
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie=SESSION_COOKIE_NAME,
    same_site="lax",
    https_only=SESSION_HTTPS_ONLY
)

inicializar_banco()
criar_usuario_inicial()


# ============================================================
# ARQUIVOS ESTÁTICOS E TEMPLATES
# ============================================================

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# ============================================================
# FUNÇÕES AUXILIARES DE SEGURANÇA
# ============================================================

def obter_usuario_logado(request: Request):
    """
    Busca o usuário logado na sessão.
    """

    return request.session.get("usuario")


def exigir_login(request: Request):
    """
    Retorna o usuário logado ou None se não houver sessão ativa.
    """

    usuario = obter_usuario_logado(request)

    if usuario is None:
        return None

    return usuario


def caminho_esta_dentro_da_pasta(caminho: Path, pasta_base: Path) -> bool:
    """
    Verifica de forma segura se um caminho está dentro de uma pasta base.

    Isso evita path traversal e impede acesso a arquivos fora da pasta permitida.
    """

    try:
        caminho_resolvido = caminho.resolve()
        pasta_resolvida = pasta_base.resolve()

        caminho_resolvido.relative_to(pasta_resolvida)

        return True

    except Exception:
        return False


def obter_pasta_upload_usuario(usuario_id: int) -> Path:
    """
    Retorna a pasta de uploads do usuário.
    """

    return PASTA_UPLOADS / str(usuario_id)


def obter_pasta_jobs_usuario(usuario_id: int) -> Path:
    """
    Retorna a pasta de jobs do usuário.
    """

    return PASTA_JOBS / str(usuario_id)


def sim_nao(valor) -> str:
    """
    Converte valores booleanos/inteiros/texto para Sim ou Não.
    """

    texto = str(valor).strip().lower()

    if texto in ["1", "true", "on", "yes", "sim"]:
        return "Sim"

    return "Não"


def traduzir_alinhamento(valor: str) -> str:
    """
    Traduz o alinhamento salvo no banco para texto amigável.
    """

    valor = str(valor or "").strip().lower()

    mapa = {
        "left": "Esquerda",
        "center": "Centro",
        "right": "Direita"
    }

    return mapa.get(valor, valor or "Não informado")


def traduzir_tema_relatorio(valor: str) -> str:
    """
    Traduz o tema salvo no banco para texto amigável.
    """

    valor = str(valor or "").strip().lower()

    mapa = {
        "senai_azul": "Azul SENAI",
        "senai_vermelho": "Vermelho SENAI",
        "executivo": "Executivo"
    }

    return mapa.get(valor, valor or "Não informado")


def montar_resumo_configuracao_download(usuario_id: int, job=None):
    """
    Monta o resumo da configuração que será exibido antes do download.

    Usa as preferências atuais do usuário e, quando houver job, mostra também
    informações do relatório que será baixado.
    """

    preferencias = obter_preferencias_excel(usuario_id)

    nome_arquivo = ""
    formato_relatorio = ""
    modo_tratamento = ""

    if job is not None:
        nome_arquivo = job["nome_arquivo_original"] or ""
        formato_relatorio = job["formato_relatorio"] or ""
        modo_tratamento = job["modo_tratamento"] or ""

    return {
        "nome_arquivo": nome_arquivo or "Último relatório gerado",
        "formato_relatorio": str(formato_relatorio or "excel").upper(),
        "modo_formatacao": preferencias.get("modo_formatacao", "simples"),
        "modo_tratamento": modo_tratamento or "Não informado",
        "tema_relatorio": preferencias.get("tema_relatorio", "senai_azul"),
        "tema_relatorio_texto": traduzir_tema_relatorio(
            preferencias.get("tema_relatorio", "senai_azul")
        ),
        "alinhamento_texto": preferencias.get("alinhamento_texto", "left"),
        "alinhamento_texto_texto": traduzir_alinhamento(
            preferencias.get("alinhamento_texto", "left")
        ),
        "alinhamento_numero": preferencias.get("alinhamento_numero", "right"),
        "alinhamento_numero_texto": traduzir_alinhamento(
            preferencias.get("alinhamento_numero", "right")
        ),
        "alinhamento_data": preferencias.get("alinhamento_data", "center"),
        "alinhamento_data_texto": traduzir_alinhamento(
            preferencias.get("alinhamento_data", "center")
        ),
        "formatar_texto": sim_nao(preferencias.get("formatar_texto", 1)),
        "formatar_numeros": sim_nao(preferencias.get("formatar_numeros", 1)),
        "formatar_datas": sim_nao(preferencias.get("formatar_datas", 1)),
        "quebrar_texto": sim_nao(preferencias.get("quebrar_texto", 0)),
        "ajustar_colunas": sim_nao(preferencias.get("ajustar_colunas", 1)),
        "congelar_cabecalho": sim_nao(preferencias.get("congelar_cabecalho", 1)),
        "aplicar_filtros": sim_nao(preferencias.get("aplicar_filtros", 1)),
        "cores_tipo_dado": sim_nao(preferencias.get("cores_tipo_dado", 1))
    }


def converter_numero_seguro(valor, padrao=0):
    """
    Converte valores vindos do CSV para número com segurança.
    """

    try:
        texto = str(valor).strip()

        if texto == "":
            return padrao

        texto = texto.replace("%", "")
        texto = texto.replace(",", ".")

        return float(texto)

    except Exception:
        return padrao


def obter_valor_linha_csv(linha: dict, nomes_possiveis: list, padrao=""):
    """
    Busca um valor em uma linha CSV tentando vários nomes de coluna possíveis.

    Isso deixa o dashboard resistente caso o diagnóstico tenha nomes diferentes.
    """

    for nome in nomes_possiveis:
        if nome in linha:
            return linha.get(nome, padrao)

    chaves_normalizadas = {
        str(chave).lower().strip(): chave
        for chave in linha.keys()
    }

    for nome in nomes_possiveis:
        nome_normalizado = str(nome).lower().strip()

        if nome_normalizado in chaves_normalizadas:
            chave_real = chaves_normalizadas[nome_normalizado]
            return linha.get(chave_real, padrao)

    return padrao


def ler_csv_dashboard(caminho_csv: Path):
    """
    Lê um CSV para uso no dashboard.

    Retorna lista vazia se o arquivo não existir ou estiver vazio.
    """

    if not caminho_csv.exists() or not caminho_csv.is_file():
        return []

    try:
        with open(caminho_csv, "r", encoding="utf-8-sig", newline="") as arquivo:
            leitor = csv.DictReader(arquivo)
            return list(leitor)

    except UnicodeDecodeError:
        with open(caminho_csv, "r", encoding="latin-1", newline="") as arquivo:
            leitor = csv.DictReader(arquivo)
            return list(leitor)

    except Exception:
        return []


def montar_dashboard_qualidade(usuario_id: int, job=None):
    """
    Monta os indicadores de qualidade usando o diagnóstico do último job.

    Fonte principal:
    - data/jobs/{usuario_id}/{job_id}/diagnostico.csv
    """

    if job is None:
        job = buscar_ultimo_job_usuario(usuario_id)

    if job is None:
        return {
            "existe": False,
            "mensagem": "Nenhuma execução encontrada para montar o dashboard.",
            "qualidade_percentual": 0,
            "classificacao": "Sem dados",
            "linhas_lidas": 0,
            "linhas_tratadas": 0,
            "linhas_com_erro": 0,
            "colunas_analisadas": 0,
            "top_vazios": [],
            "top_completas": [],
            "alertas": []
        }

    pasta_job = job["pasta_job"] or ""

    if not pasta_job:
        return {
            "existe": False,
            "mensagem": "A pasta do job não foi localizada.",
            "qualidade_percentual": 0,
            "classificacao": "Sem dados",
            "linhas_lidas": job["linhas_lidas"] or 0,
            "linhas_tratadas": job["linhas_tratadas"] or 0,
            "linhas_com_erro": job["linhas_com_erro"] or 0,
            "colunas_analisadas": 0,
            "top_vazios": [],
            "top_completas": [],
            "alertas": []
        }

    pasta_job_resolvida = Path(pasta_job).resolve()
    pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario_id)

    if not caminho_esta_dentro_da_pasta(
        caminho=pasta_job_resolvida,
        pasta_base=pasta_jobs_usuario
    ):
        return {
            "existe": False,
            "mensagem": "Job inválido para o usuário logado.",
            "qualidade_percentual": 0,
            "classificacao": "Sem dados",
            "linhas_lidas": 0,
            "linhas_tratadas": 0,
            "linhas_com_erro": 0,
            "colunas_analisadas": 0,
            "top_vazios": [],
            "top_completas": [],
            "alertas": []
        }

    caminho_diagnostico = pasta_job_resolvida / "diagnostico.csv"
    linhas_diagnostico = ler_csv_dashboard(caminho_diagnostico)

    linhas_lidas = int(job["linhas_lidas"] or 0)
    linhas_tratadas = int(job["linhas_tratadas"] or 0)
    linhas_com_erro = int(job["linhas_com_erro"] or 0)

    if linhas_lidas > 0:
        qualidade_percentual = round((linhas_tratadas / linhas_lidas) * 100, 2)
    else:
        qualidade_percentual = 0

    if qualidade_percentual >= 90:
        classificacao = "Excelente"
    elif qualidade_percentual >= 75:
        classificacao = "Boa"
    elif qualidade_percentual >= 50:
        classificacao = "Atenção"
    else:
        classificacao = "Crítica"

    colunas = []

    for linha in linhas_diagnostico:
        nome_coluna = obter_valor_linha_csv(
            linha,
            [
                "coluna",
                "Coluna",
                "campo",
                "Campo",
                "nome_coluna",
                "Nome da coluna",
                "Nome da Coluna"
            ],
            "Coluna não informada"
        )

        preenchidos = converter_numero_seguro(
            obter_valor_linha_csv(
                linha,
                [
                    "qtd_preenchidos",
                    "Qtd preenchidos",
                    "valores_preenchidos",
                    "preenchidos",
                    "Preenchidos"
                ],
                0
            )
        )

        vazios = converter_numero_seguro(
            obter_valor_linha_csv(
                linha,
                [
                    "qtd_vazios",
                    "Qtd vazios",
                    "valores_vazios",
                    "vazios",
                    "Vazios"
                ],
                0
            )
        )

        percentual_preenchido = obter_valor_linha_csv(
            linha,
            [
                "percentual_preenchido",
                "Percentual preenchido",
                "% preenchido",
                "percentual",
                "Percentual"
            ],
            ""
        )

        percentual_preenchido = converter_numero_seguro(
            percentual_preenchido,
            -1
        )

        total_coluna = preenchidos + vazios

        if percentual_preenchido < 0:
            if total_coluna > 0:
                percentual_preenchido = round((preenchidos / total_coluna) * 100, 2)
            else:
                percentual_preenchido = 0

        if percentual_preenchido >= 90:
            status_coluna = "Excelente"
        elif percentual_preenchido >= 75:
            status_coluna = "Boa"
        elif percentual_preenchido >= 50:
            status_coluna = "Atenção"
        else:
            status_coluna = "Crítica"

        colunas.append({
            "coluna": nome_coluna,
            "preenchidos": int(preenchidos),
            "vazios": int(vazios),
            "percentual_preenchido": round(percentual_preenchido, 2),
            "status": status_coluna
        })

    top_vazios = sorted(
        colunas,
        key=lambda item: item["vazios"],
        reverse=True
    )[:5]

    top_completas = sorted(
        colunas,
        key=lambda item: item["percentual_preenchido"],
        reverse=True
    )[:5]

    alertas = []

    if linhas_com_erro > 0:
        alertas.append({
            "tipo": "erro",
            "titulo": "Linhas com erro encontradas",
            "mensagem": f"{linhas_com_erro} linhas precisam de revisão."
        })

    colunas_criticas = [
        coluna for coluna in colunas
        if coluna["percentual_preenchido"] < 50
    ]

    if colunas_criticas:
        alertas.append({
            "tipo": "critico",
            "titulo": "Colunas críticas",
            "mensagem": f"{len(colunas_criticas)} colunas possuem menos de 50% de preenchimento."
        })

    colunas_com_vazios = [
        coluna for coluna in colunas
        if coluna["vazios"] > 0
    ]

    if colunas_com_vazios:
        alertas.append({
            "tipo": "atencao",
            "titulo": "Campos vazios identificados",
            "mensagem": f"{len(colunas_com_vazios)} colunas possuem campos vazios."
        })

    if not alertas:
        alertas.append({
            "tipo": "sucesso",
            "titulo": "Base em boa condição",
            "mensagem": "Nenhum alerta crítico foi identificado no diagnóstico."
        })

    return {
        "existe": True,
        "mensagem": "Dashboard de qualidade carregado com sucesso.",
        "job_id": job["job_id"],
        "arquivo": job["nome_arquivo_original"] or "Arquivo não informado",
        "qualidade_percentual": qualidade_percentual,
        "classificacao": classificacao,
        "linhas_lidas": linhas_lidas,
        "linhas_tratadas": linhas_tratadas,
        "linhas_com_erro": linhas_com_erro,
        "colunas_analisadas": len(colunas),
        "top_vazios": top_vazios,
        "top_completas": top_completas,
        "alertas": alertas
    }



# ============================================================
# ROTAS DE AUTENTICAÇÃO
# ============================================================

@app.get("/login")
def tela_login(request: Request):
    """
    Exibe a tela de login.
    """

    usuario = obter_usuario_logado(request)

    if usuario:
        return RedirectResponse(url="/", status_code=302)

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "erro": None
        }
    )


@app.post("/login")
def processar_login(
    request: Request,
    email: str = Form(...),
    senha: str = Form(...)
):
    """
    Processa login do usuário.
    """

    usuario = autenticar_usuario(email, senha)

    if usuario is None:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "erro": "E-mail ou senha inválidos."
            }
        )

    request.session["usuario"] = usuario

    return RedirectResponse(
        url="/",
        status_code=302
    )


@app.get("/logout")
def logout(request: Request):
    """
    Encerra a sessão do usuário.
    """

    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=302
    )


# ============================================================
# ROTAS DE CADASTRO
# ============================================================

@app.get("/cadastro")
def tela_cadastro(request: Request):
    """
    Exibe a tela de criação de perfil.

    Segurança:
    - exige login;
    - apenas usuário admin pode acessar;
    - impede cadastro público via ngrok.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    if not usuario_e_admin(usuario):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "erro": "A criação de usuários é restrita ao administrador."
            }
        )

    return templates.TemplateResponse(
        request=request,
        name="cadastro.html",
        context={
            "erro": None,
            "sucesso": None,
            "usuario": usuario,
            "admin": True
        }
    )


@app.post("/cadastro")
def processar_cadastro(
    request: Request,
    nome: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...)
):
    """
    Cria um novo perfil de usuário.

    Segurança:
    - exige login;
    - apenas admin pode criar usuários;
    - todos os usuários criados por essa rota entram como perfil comum.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    if not usuario_e_admin(usuario):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "erro": "Você não tem permissão para criar usuários."
            }
        )

    sucesso, mensagem = criar_usuario(
        nome=nome,
        email=email,
        senha=senha,
        perfil="usuario"
    )

    if not sucesso:
        return templates.TemplateResponse(
            request=request,
            name="cadastro.html",
            context={
                "erro": mensagem,
                "sucesso": None,
                "usuario": usuario,
                "admin": True
            }
        )

    return templates.TemplateResponse(
        request=request,
        name="cadastro.html",
        context={
            "erro": None,
            "sucesso": "Usuário criado com sucesso.",
            "usuario": usuario,
            "admin": True
        }
    )


# ============================================================
# ROTAS DE PÁGINAS
# ============================================================

@app.get("/")
def painel(request: Request):
    """
    Rota principal do sistema.

    Exibe o painel ETL para o usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    status = obter_status_pipeline(request)

    config_runtime = carregar_configuracao_usuario(usuario["id"])

    perfil_usuario = obter_perfil_usuario(usuario["id"])
    preferencias_excel = obter_preferencias_excel(usuario["id"])

    abas_disponiveis = []

    caminho_arquivo = config_runtime.get("caminho_arquivo", "")

    if caminho_arquivo:
        try:
            caminho_resolvido = Path(caminho_arquivo).resolve()
            pasta_upload_usuario = obter_pasta_upload_usuario(usuario["id"])

            if (
                caminho_resolvido.exists()
                and caminho_resolvido.is_file()
                and caminho_esta_dentro_da_pasta(
                    caminho=caminho_resolvido,
                    pasta_base=pasta_upload_usuario
                )
            ):
                abas_disponiveis = listar_abas_excel(str(caminho_resolvido))

        except Exception:
            abas_disponiveis = []

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "status": status,
            "config_runtime": config_runtime,
            "abas_disponiveis": abas_disponiveis,
            "usuario": usuario,
            "admin": usuario_e_admin(usuario),
            "perfil_usuario": perfil_usuario,
            "preferencias_excel": preferencias_excel
        }
    )


@app.get("/requisitos")
def pagina_requisitos(request: Request):
    """
    Página com requisitos, considerações e boas práticas de uso.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    return templates.TemplateResponse(
        request=request,
        name="requirements.html",
        context={
            "usuario": usuario,
            "admin": usuario_e_admin(usuario)
        }
    )


# ============================================================
# PERFIL PROFISSIONAL DO USUÁRIO
# ============================================================

@app.get("/carregar-perfil")
def carregar_perfil(request: Request):
    """
    Retorna o perfil profissional do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "perfil": None
        }

    perfil = obter_perfil_usuario(usuario["id"])

    return {
        "status": "sucesso",
        "mensagem": "Perfil carregado com sucesso.",
        "perfil": perfil
    }


@app.post("/salvar-perfil")
def salvar_perfil(
    request: Request,
    nome_completo: str = Form(""),
    email_profissional: str = Form(""),
    area: str = Form(""),
    cargo: str = Form(""),
    unidade: str = Form(""),
    icone: str = Form(""),
    tema_interface: str = Form("corporativo")
):
    """
    Salva o perfil profissional do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    try:
        perfil = salvar_perfil_usuario(
            usuario_id=usuario["id"],
            nome_completo=nome_completo,
            email_profissional=email_profissional,
            area=area,
            cargo=cargo,
            unidade=unidade,
            icone=icone,
            tema_interface=tema_interface
        )

        usuario_atualizado = dict(usuario)

        if perfil.get("nome_completo"):
            usuario_atualizado["nome"] = perfil["nome_completo"]

        if perfil.get("email_profissional"):
            usuario_atualizado["email"] = perfil["email_profissional"]

        request.session["usuario"] = usuario_atualizado

        return {
            "status": "sucesso",
            "mensagem": "Perfil salvo com sucesso.",
            "perfil": perfil
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao salvar perfil: {erro}"
        }


# ============================================================
# PREFERÊNCIAS DE FORMATAÇÃO DO EXCEL
# ============================================================

@app.get("/carregar-preferencias-excel")
def carregar_preferencias_excel(request: Request):
    """
    Retorna as preferências de formatação Excel do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "preferencias": None
        }

    preferencias = obter_preferencias_excel(usuario["id"])

    return {
        "status": "sucesso",
        "mensagem": "Preferências carregadas com sucesso.",
        "preferencias": preferencias
    }


@app.post("/salvar-preferencias-excel")
def salvar_preferencias_excel_rota(
    request: Request,
    modo_formatacao: str = Form("simples"),
    alinhamento_texto: str = Form("left"),
    alinhamento_numero: str = Form("right"),
    alinhamento_data: str = Form("center"),
    formatar_texto: str = Form("0"),
    formatar_numeros: str = Form("0"),
    formatar_datas: str = Form("0"),
    quebrar_texto: str = Form("0"),
    ajustar_colunas: str = Form("0"),
    congelar_cabecalho: str = Form("0"),
    aplicar_filtros: str = Form("0"),
    cores_tipo_dado: str = Form("0"),
    tema_relatorio: str = Form("senai_azul")
):
    """
    Salva as preferências de formatação Excel do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    try:
        preferencias = salvar_preferencias_excel(
            usuario_id=usuario["id"],
            modo_formatacao=modo_formatacao,
            alinhamento_texto=alinhamento_texto,
            alinhamento_numero=alinhamento_numero,
            alinhamento_data=alinhamento_data,
            formatar_texto=formatar_texto,
            formatar_numeros=formatar_numeros,
            formatar_datas=formatar_datas,
            quebrar_texto=quebrar_texto,
            ajustar_colunas=ajustar_colunas,
            congelar_cabecalho=congelar_cabecalho,
            aplicar_filtros=aplicar_filtros,
            cores_tipo_dado=cores_tipo_dado,
            tema_relatorio=tema_relatorio
        )

        return {
            "status": "sucesso",
            "mensagem": "Preferências de formatação salvas com sucesso.",
            "preferencias": preferencias
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao salvar preferências: {erro}"
        }


# ============================================================
# CONFIGURAÇÃO DO PIPELINE
# ============================================================

@app.post("/salvar-configuracao")
def salvar_configuracao(
    request: Request,
    caminho_arquivo: str = Form(...),
    aba_origem: str = Form(...),
    modo_tratamento: str = Form(...),
    nome_arquivo_original: str = Form(""),
    formato_relatorio: str = Form("excel")
):
    """
    Salva a configuração escolhida pelo usuário logado.

    Segurança:
    - exige login;
    - só aceita caminho de arquivo dentro da pasta uploads do usuário.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    if caminho_arquivo:
        caminho_resolvido = Path(caminho_arquivo).resolve()
        pasta_upload_usuario = obter_pasta_upload_usuario(usuario["id"])

        if not caminho_esta_dentro_da_pasta(
            caminho=caminho_resolvido,
            pasta_base=pasta_upload_usuario
        ):
            return {
                "status": "erro",
                "mensagem": "Arquivo inválido para o usuário logado."
            }

        if not caminho_resolvido.exists() or not caminho_resolvido.is_file():
            return {
                "status": "erro",
                "mensagem": "Arquivo selecionado não foi encontrado."
            }

    salvar_configuracao_usuario(
        usuario_id=usuario["id"],
        caminho_arquivo=caminho_arquivo,
        aba_origem=aba_origem,
        modo_tratamento=modo_tratamento,
        nome_arquivo_original=nome_arquivo_original,
        formato_relatorio=formato_relatorio
    )

    return {
        "status": "sucesso",
        "mensagem": "Configuração salva no seu perfil."
    }


@app.post("/limpar-minha-configuracao")
def limpar_minha_configuracao(request: Request):
    """
    Limpa a configuração individual do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    salvar_configuracao_usuario(
        usuario_id=usuario["id"],
        caminho_arquivo="",
        aba_origem="__TODAS_ABAS__",
        modo_tratamento="automatico",
        nome_arquivo_original="",
        formato_relatorio="excel"
    )

    salvar_configuracao_runtime(
        caminho_arquivo="",
        aba_origem="__TODAS_ABAS__",
        modo_tratamento="automatico",
        nome_arquivo_original="",
        formato_relatorio="excel"
    )

    return {
        "status": "sucesso",
        "mensagem": "Sua configuração foi limpa. A página será atualizada."
    }


# ============================================================
# UPLOAD E LISTAGEM DE ABAS
# ============================================================

@app.post("/upload-arquivo")
async def upload_arquivo(
    request: Request,
    file: UploadFile = File(...)
):
    """
    Recebe um arquivo Excel enviado pela interface.

    Segurança:
    - exige login;
    - aceita apenas Excel;
    - salva o arquivo dentro da pasta do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    nome_original = file.filename or "arquivo.xlsx"

    if not nome_original.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return {
            "status": "erro",
            "mensagem": "Envie apenas arquivos Excel: .xlsx, .xlsm ou .xls"
        }

    nome_seguro = Path(nome_original).name

    pasta_usuario_upload = obter_pasta_upload_usuario(usuario["id"])
    pasta_usuario_upload.mkdir(parents=True, exist_ok=True)

    caminho_destino = pasta_usuario_upload / nome_seguro

    try:
        with open(caminho_destino, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        abas = listar_abas_excel(str(caminho_destino))

        return {
            "status": "sucesso",
            "mensagem": "Arquivo enviado com sucesso.",
            "caminho_arquivo": str(caminho_destino),
            "nome_arquivo_original": nome_original,
            "abas": abas
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao receber o arquivo: {erro}"
        }

    finally:
        await file.close()


@app.post("/listar-abas")
def listar_abas(
    request: Request,
    caminho_arquivo: str = Form(...)
):
    """
    Lista as abas de um arquivo Excel enviado pelo usuário logado.

    Segurança:
    - exige login;
    - só permite listar abas de arquivos dentro da pasta uploads do próprio usuário;
    - impede leitura de caminhos aleatórios do computador.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "abas": []
        }

    try:
        caminho_resolvido = Path(caminho_arquivo).resolve()
        pasta_upload_usuario = obter_pasta_upload_usuario(usuario["id"])

        if not caminho_esta_dentro_da_pasta(
            caminho=caminho_resolvido,
            pasta_base=pasta_upload_usuario
        ):
            return {
                "status": "erro",
                "mensagem": "Arquivo não pertence ao usuário logado.",
                "abas": []
            }

        if not caminho_resolvido.exists():
            return {
                "status": "erro",
                "mensagem": "Arquivo não encontrado.",
                "abas": []
            }

        if not caminho_resolvido.is_file():
            return {
                "status": "erro",
                "mensagem": "O caminho informado não é um arquivo válido.",
                "abas": []
            }

        if caminho_resolvido.suffix.lower() not in [".xlsx", ".xlsm", ".xls"]:
            return {
                "status": "erro",
                "mensagem": "O arquivo informado não é um Excel válido.",
                "abas": []
            }

        abas = listar_abas_excel(str(caminho_resolvido))

        return {
            "status": "sucesso",
            "mensagem": "Abas carregadas com sucesso.",
            "abas": abas
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao listar abas: {erro}",
            "abas": []
        }


# ============================================================
# EXECUÇÃO DO PIPELINE
# ============================================================

@app.post("/executar-pipeline")
def executar_pipeline(request: Request):
    """
    Executa o pipeline criando um job isolado para o usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    try:
        config_runtime = carregar_configuracao_usuario(usuario["id"])

        caminho_arquivo = config_runtime.get("caminho_arquivo", "")

        if not caminho_arquivo:
            return {
                "status": "erro",
                "mensagem": "Nenhum arquivo foi selecionado para processamento."
            }

        caminho_resolvido = Path(caminho_arquivo).resolve()
        pasta_upload_usuario = obter_pasta_upload_usuario(usuario["id"])

        if not caminho_esta_dentro_da_pasta(
            caminho=caminho_resolvido,
            pasta_base=pasta_upload_usuario
        ):
            return {
                "status": "erro",
                "mensagem": "Arquivo inválido para o usuário logado."
            }

        if not caminho_resolvido.exists() or not caminho_resolvido.is_file():
            return {
                "status": "erro",
                "mensagem": "Arquivo selecionado não foi encontrado."
            }

        config_runtime["caminho_arquivo"] = str(caminho_resolvido)

        preferencias_excel = obter_preferencias_excel(usuario["id"])
        perfil_usuario = obter_perfil_usuario(usuario["id"])

        config_runtime["preferencias_excel"] = preferencias_excel
        config_runtime["perfil_usuario"] = perfil_usuario

        job = criar_job_execucao(
            usuario_id=usuario["id"],
            config=config_runtime
        )

        atualizar_status_job(
            job_id=job["job_id"],
            status="processando",
            mensagem="Pipeline em execução."
        )

        resultado_pipeline = executar_pipeline_completo(
            config_runtime=job["config"],
            caminhos_saida=job["caminhos"]
        )

        resumo_etl = resultado_pipeline.get("resumo_etl", {})
        caminho_relatorio = resultado_pipeline.get("caminho_relatorio", "")

        atualizar_status_job(
            job_id=job["job_id"],
            status="concluido",
            mensagem="Relatório gerado com sucesso.",
            caminho_relatorio=caminho_relatorio,
            linhas_lidas=resumo_etl.get("linhas_lidas", 0),
            linhas_tratadas=resumo_etl.get("linhas_tratadas", 0),
            linhas_com_erro=resumo_etl.get("linhas_com_erro", 0)
        )

        status_atualizado = obter_status_pipeline(request)

        return {
            "status": "sucesso",
            "mensagem": "Seu relatório foi concluído com sucesso.",
            "job_id": job["job_id"],
            "caminho_relatorio": caminho_relatorio,
            "dados": status_atualizado
        }

    except Exception as erro:
        if "job" in locals():
            atualizar_status_job(
                job_id=job["job_id"],
                status="erro",
                mensagem=str(erro)
            )

        return {
            "status": "erro",
            "mensagem": f"Erro ao executar pipeline: {erro}"
        }


# ============================================================
# DOWNLOAD DE RELATÓRIO
# ============================================================

@app.get("/baixar-relatorio")
def baixar_relatorio(request: Request):
    """
    Baixa o último relatório gerado pelo usuário logado.

    Segurança:
    - exige login;
    - busca apenas o último job do usuário;
    - valida se o arquivo está dentro de data/jobs/{usuario_id}.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    ultimo_job = buscar_ultimo_job_usuario(usuario["id"])

    if ultimo_job is None:
        return {
            "status": "erro",
            "mensagem": "Nenhum relatório foi gerado ainda."
        }

    caminho_relatorio = ultimo_job["caminho_relatorio"]

    if not caminho_relatorio:
        return {
            "status": "erro",
            "mensagem": "Nenhum relatório encontrado para download."
        }

    caminho_resolvido = Path(caminho_relatorio).resolve()
    pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario["id"])

    if not caminho_esta_dentro_da_pasta(
        caminho=caminho_resolvido,
        pasta_base=pasta_jobs_usuario
    ):
        return {
            "status": "erro",
            "mensagem": "Relatório inválido para o usuário logado."
        }

    if not caminho_resolvido.exists():
        return {
            "status": "erro",
            "mensagem": "O relatório do último processamento não foi encontrado."
        }

    formato = str(ultimo_job["formato_relatorio"]).lower().strip()

    if formato == "pdf":
        media_type = "application/pdf"
    elif formato == "csv":
        media_type = "text/csv"
    else:
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return FileResponse(
        path=str(caminho_resolvido),
        filename=caminho_resolvido.name,
        media_type=media_type
    )


@app.get("/configuracao-download")
def configuracao_download(request: Request, job_id: str = ""):
    """
    Retorna a configuração que será usada antes do usuário baixar o relatório.

    Essa rota alimenta a janela de confirmação de download.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "configuracao": None
        }

    try:
        job = None

        if job_id:
            job = buscar_job_usuario_por_id(
                usuario_id=usuario["id"],
                job_id=job_id
            )
        else:
            job = buscar_ultimo_job_usuario(usuario["id"])

        configuracao = montar_resumo_configuracao_download(
            usuario_id=usuario["id"],
            job=job
        )

        return {
            "status": "sucesso",
            "mensagem": "Configuração carregada com sucesso.",
            "configuracao": configuracao
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao carregar configuração de download: {erro}",
            "configuracao": None
        }


# ============================================================
# DASHBOARD DE QUALIDADE DOS DADOS
# ============================================================

@app.get("/dashboard-qualidade")
def dashboard_qualidade(request: Request, job_id: str = ""):
    """
    Retorna indicadores de qualidade dos dados do último job ou de um job específico.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "dashboard": None
        }

    try:
        job = None

        if job_id:
            job = buscar_job_usuario_por_id(
                usuario_id=usuario["id"],
                job_id=job_id
            )

            if job is None:
                return {
                    "status": "erro",
                    "mensagem": "Job não encontrado para este usuário.",
                    "dashboard": None
                }

        dashboard = montar_dashboard_qualidade(
            usuario_id=usuario["id"],
            job=job
        )

        return {
            "status": "sucesso",
            "mensagem": dashboard.get("mensagem", "Dashboard carregado."),
            "dashboard": dashboard
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao montar dashboard de qualidade: {erro}",
            "dashboard": None
        }



def limitar_texto_relatorio(valor, limite=90):
    """
    Limita textos longos para evitar quebra ruim no PDF.
    """

    texto = str(valor or "").strip()

    if len(texto) > limite:
        return texto[:limite] + "..."

    return texto


def desenhar_cabecalho_rodape(canvas, doc):
    """
    Desenha cabeçalho e rodapé em todas as páginas do PDF.
    """

    canvas.saveState()

    largura, altura = A4

    canvas.setFillColor(colors.HexColor("#164194"))
    canvas.rect(0, altura - 42, largura, 42, fill=1, stroke=0)

    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(32, altura - 26, "SENAI Data Hub")

    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(
        largura - 32,
        altura - 26,
        "Relatório Executivo de Qualidade dos Dados"
    )

    canvas.setStrokeColor(colors.HexColor("#E5E7EB"))
    canvas.setLineWidth(0.5)
    canvas.line(32, 34, largura - 32, 34)

    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(
        32,
        22,
        "Documento gerado automaticamente pelo SENAI Data Hub"
    )

    canvas.drawRightString(
        largura - 32,
        22,
        f"Página {doc.page}"
    )

    canvas.restoreState()


def montar_tabela_pdf(
    dados,
    col_widths,
    cor_cabecalho="#164194",
    cor_fundo="#F8FAFC"
):
    """
    Monta uma tabela padronizada para relatório executivo.
    """

    tabela = Table(
        dados,
        colWidths=col_widths,
        hAlign="LEFT",
        repeatRows=1
    )

    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(cor_cabecalho)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor(cor_fundo)),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#334155")),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.HexColor(cor_fundo),
            colors.white
        ]),
    ]))

    return tabela


def gerar_pdf_executivo_qualidade(
    caminho_pdf: Path,
    dashboard: dict,
    usuario: dict
):
    """
    Gera um PDF executivo, com aparência de documento corporativo.
    """

    caminho_pdf.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(caminho_pdf),
        pagesize=A4,
        rightMargin=34,
        leftMargin=34,
        topMargin=62,
        bottomMargin=48
    )

    estilos_base = getSampleStyleSheet()

    estilo_titulo_capa = ParagraphStyle(
        "TituloCapa",
        parent=estilos_base["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=30,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_LEFT,
        spaceAfter=12
    )

    estilo_subtitulo = ParagraphStyle(
        "Subtitulo",
        parent=estilos_base["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=16,
        textColor=colors.HexColor("#475569"),
        alignment=TA_LEFT
    )

    estilo_secao = ParagraphStyle(
        "Secao",
        parent=estilos_base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#164194"),
        spaceBefore=6,
        spaceAfter=8
    )

    estilo_texto = ParagraphStyle(
        "Texto",
        parent=estilos_base["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#334155"),
        alignment=TA_LEFT
    )

    estilo_destaque = ParagraphStyle(
        "Destaque",
        parent=estilos_base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_LEFT
    )

    elementos = []

    arquivo = dashboard.get("arquivo", "Arquivo não informado")
    qualidade = float(dashboard.get("qualidade_percentual", 0) or 0)
    classificacao = dashboard.get("classificacao", "Sem dados")
    linhas_lidas = int(dashboard.get("linhas_lidas", 0) or 0)
    linhas_tratadas = int(dashboard.get("linhas_tratadas", 0) or 0)
    linhas_com_erro = int(dashboard.get("linhas_com_erro", 0) or 0)
    colunas_analisadas = int(dashboard.get("colunas_analisadas", 0) or 0)

    nome_usuario = usuario.get("nome", "Usuário não informado")
    data_analise = datetime.now().strftime("%d/%m/%Y às %H:%M")

    if qualidade >= 90:
        texto_interpretacao = "A base apresenta excelente nível de qualidade e pode ser utilizada com alta confiança para relatórios e análises."
        cor_status = "#166534"
    elif qualidade >= 75:
        texto_interpretacao = "A base apresenta boa qualidade geral, com alguns pontos de atenção que devem ser revisados para melhorar a confiabilidade."
        cor_status = "#164194"
    elif qualidade >= 50:
        texto_interpretacao = "A base exige atenção. Existem inconsistências ou campos vazios que podem impactar a análise dos dados."
        cor_status = "#92400E"
    else:
        texto_interpretacao = "A base apresenta condição crítica de qualidade. Recomenda-se revisar os dados antes de utilizar o arquivo em decisões ou relatórios oficiais."
        cor_status = "#991B1B"

    # ========================================================
    # CAPA EXECUTIVA
    # ========================================================

    elementos.append(Paragraph(
        "Relatório Executivo de Qualidade dos Dados",
        estilo_titulo_capa
    ))

    elementos.append(Paragraph(
        "Documento técnico-executivo gerado automaticamente para apoiar a avaliação de consistência, preenchimento e confiabilidade da base processada.",
        estilo_subtitulo
    ))

    elementos.append(Spacer(1, 20))

    tabela_identificacao = Table(
        [
            ["Sistema", "SENAI Data Hub"],
            ["Arquivo analisado", limitar_texto_relatorio(arquivo, 120)],
            ["Usuário responsável", nome_usuario],
            ["Data da análise", data_analise],
            ["Tipo de documento", "Relatório executivo de qualidade dos dados"]
        ],
        colWidths=[140, 360],
        hAlign="LEFT"
    )

    tabela_identificacao.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF5FB")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#164194")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#334155")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))

    elementos.append(tabela_identificacao)
    elementos.append(Spacer(1, 22))

    # ========================================================
    # INDICADORES EM CARDS
    # ========================================================

    dados_cards = [
        [
            Paragraph("Qualidade geral", estilo_destaque),
            Paragraph("Classificação", estilo_destaque),
            Paragraph("Linhas analisadas", estilo_destaque)
        ],
        [
            Paragraph(f"<font color='{cor_status}'><b>{qualidade}%</b></font>", estilo_titulo_capa),
            Paragraph(f"<font color='{cor_status}'><b>{classificacao}</b></font>", estilo_destaque),
            Paragraph(f"<b>{linhas_lidas}</b>", estilo_destaque)
        ]
    ]

    tabela_cards = Table(
        dados_cards,
        colWidths=[166, 166, 166],
        hAlign="LEFT"
    )

    tabela_cards.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#E2E8F0")),
        ("PADDING", (0, 0), (-1, -1), 12),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elementos.append(tabela_cards)
    elementos.append(Spacer(1, 20))

    # ========================================================
    # RESUMO EXECUTIVO
    # ========================================================

    elementos.append(Paragraph("1. Resumo executivo", estilo_secao))

    resumo_texto = (
        f"A análise automática identificou qualidade geral de {qualidade}% na base processada, "
        f"com classificação <b>{classificacao}</b>. Foram analisadas {linhas_lidas} linhas, "
        f"das quais {linhas_tratadas} foram tratadas com sucesso e {linhas_com_erro} apresentaram "
        f"erro ou necessidade de revisão. Ao todo, {colunas_analisadas} colunas foram avaliadas "
        f"quanto ao preenchimento e consistência."
    )

    elementos.append(Paragraph(resumo_texto, estilo_texto))
    elementos.append(Spacer(1, 8))
    elementos.append(Paragraph(texto_interpretacao, estilo_texto))
    elementos.append(Spacer(1, 18))

    # ========================================================
    # TABELA DE INDICADORES
    # ========================================================

    elementos.append(Paragraph("2. Indicadores consolidados", estilo_secao))

    dados_indicadores = [
        ["Indicador", "Resultado"],
        ["Qualidade geral", f"{qualidade}%"],
        ["Classificação", classificacao],
        ["Linhas lidas", str(linhas_lidas)],
        ["Linhas tratadas", str(linhas_tratadas)],
        ["Linhas com erro", str(linhas_com_erro)],
        ["Colunas analisadas", str(colunas_analisadas)]
    ]

    elementos.append(
        montar_tabela_pdf(
            dados=dados_indicadores,
            col_widths=[210, 290],
            cor_cabecalho="#164194",
            cor_fundo="#F8FAFC"
        )
    )

    elementos.append(Spacer(1, 18))

    # ========================================================
    # COLUNAS COM MAIS VAZIOS
    # ========================================================

    elementos.append(Paragraph("3. Principais pontos de atenção", estilo_secao))

    top_vazios = dashboard.get("top_vazios", []) or []

    if top_vazios:
        dados_vazios = [["Coluna", "% preenchido", "Vazios", "Status"]]

        for item in top_vazios:
            dados_vazios.append([
                limitar_texto_relatorio(item.get("coluna", ""), 45),
                f"{item.get('percentual_preenchido', 0)}%",
                str(item.get("vazios", 0)),
                str(item.get("status", ""))
            ])

        elementos.append(
            montar_tabela_pdf(
                dados=dados_vazios,
                col_widths=[230, 95, 70, 105],
                cor_cabecalho="#E30613",
                cor_fundo="#FFF7F7"
            )
        )
    else:
        elementos.append(Paragraph(
            "Nenhuma coluna com campos vazios foi identificada no diagnóstico.",
            estilo_texto
        ))

    elementos.append(Spacer(1, 18))

    # ========================================================
    # COLUNAS MAIS COMPLETAS
    # ========================================================

    elementos.append(Paragraph("4. Colunas com melhor preenchimento", estilo_secao))

    top_completas = dashboard.get("top_completas", []) or []

    if top_completas:
        dados_completas = [["Coluna", "% preenchido", "Vazios", "Status"]]

        for item in top_completas:
            dados_completas.append([
                limitar_texto_relatorio(item.get("coluna", ""), 45),
                f"{item.get('percentual_preenchido', 0)}%",
                str(item.get("vazios", 0)),
                str(item.get("status", ""))
            ])

        elementos.append(
            montar_tabela_pdf(
                dados=dados_completas,
                col_widths=[230, 95, 70, 105],
                cor_cabecalho="#166534",
                cor_fundo="#F0FDF4"
            )
        )
    else:
        elementos.append(Paragraph(
            "Nenhuma coluna completa foi identificada no diagnóstico.",
            estilo_texto
        ))

    elementos.append(PageBreak())

    # ========================================================
    # ALERTAS
    # ========================================================

    elementos.append(Paragraph("5. Alertas identificados", estilo_secao))

    alertas = dashboard.get("alertas", []) or []

    if alertas:
        dados_alertas = [["Tipo", "Título", "Descrição"]]

        for alerta in alertas:
            dados_alertas.append([
                limitar_texto_relatorio(alerta.get("tipo", ""), 20),
                limitar_texto_relatorio(alerta.get("titulo", ""), 45),
                limitar_texto_relatorio(alerta.get("mensagem", ""), 120)
            ])

        elementos.append(
            montar_tabela_pdf(
                dados=dados_alertas,
                col_widths=[80, 155, 265],
                cor_cabecalho="#1F2937",
                cor_fundo="#F9FAFB"
            )
        )
    else:
        elementos.append(Paragraph(
            "Nenhum alerta foi identificado para esta base.",
            estilo_texto
        ))

    elementos.append(Spacer(1, 18))

    # ========================================================
    # RECOMENDAÇÃO FINAL
    # ========================================================

    elementos.append(Paragraph("6. Recomendação final", estilo_secao))

    if linhas_com_erro > 0 or qualidade < 75:
        recomendacao = (
            "Recomenda-se revisar os registros apontados com erro e priorizar a correção das colunas "
            "com maior volume de campos vazios antes de utilizar a base em relatórios oficiais, painéis "
            "gerenciais ou processos decisórios."
        )
    elif qualidade < 90:
        recomendacao = (
            "A base pode ser utilizada, porém recomenda-se uma revisão complementar dos campos com menor "
            "preenchimento para aumentar a confiabilidade das análises futuras."
        )
    else:
        recomendacao = (
            "A base apresenta bom nível de qualidade e pode ser utilizada em relatórios e análises internas. "
            "Ainda assim, recomenda-se manter rotina periódica de validação dos dados."
        )

    elementos.append(Paragraph(recomendacao, estilo_texto))
    elementos.append(Spacer(1, 18))

    elementos.append(Paragraph("7. Observação metodológica", estilo_secao))

    metodologia = (
        "Este relatório foi gerado com base nos arquivos produzidos automaticamente pelo pipeline ETL. "
        "A análise considera o volume de linhas tratadas, linhas com erro, percentual de preenchimento "
        "das colunas e alertas identificados durante o processamento."
    )

    elementos.append(Paragraph(metodologia, estilo_texto))

    doc.build(
        elementos,
        onFirstPage=desenhar_cabecalho_rodape,
        onLaterPages=desenhar_cabecalho_rodape
    )


@app.get("/baixar-relatorio-qualidade")
def baixar_relatorio_qualidade(request: Request, formato: str = "pdf"):
    """
    Baixa o relatório de qualidade no formato escolhido pelo usuário.

    Formatos:
    - pdf: relatório executivo
    - csv: diagnóstico técnico
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    ultimo_job = buscar_ultimo_job_usuario(usuario["id"])

    if ultimo_job is None:
        return {
            "status": "erro",
            "mensagem": "Nenhuma execução encontrada para baixar o relatório de qualidade."
        }

    pasta_job = ultimo_job["pasta_job"] or ""

    if not pasta_job:
        return {
            "status": "erro",
            "mensagem": "A pasta do job não foi localizada."
        }

    pasta_job_resolvida = Path(pasta_job).resolve()
    pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario["id"])

    if not caminho_esta_dentro_da_pasta(
        caminho=pasta_job_resolvida,
        pasta_base=pasta_jobs_usuario
    ):
        return {
            "status": "erro",
            "mensagem": "Relatório de qualidade inválido para o usuário logado."
        }

    formato = str(formato or "pdf").lower().strip()

    if formato == "csv":
        caminho_diagnostico = pasta_job_resolvida / "diagnostico.csv"

        if not caminho_diagnostico.exists():
            return {
                "status": "erro",
                "mensagem": "O diagnóstico do último processamento não foi encontrado."
            }

        return FileResponse(
            path=str(caminho_diagnostico),
            filename="diagnostico_tecnico_qualidade_dados.csv",
            media_type="text/csv"
        )

    dashboard = montar_dashboard_qualidade(
        usuario_id=usuario["id"],
        job=ultimo_job
    )

    if not dashboard.get("existe"):
        return {
            "status": "erro",
            "mensagem": dashboard.get("mensagem", "Não foi possível gerar o PDF de qualidade.")
        }

    caminho_pdf = pasta_job_resolvida / "relatorio_executivo_qualidade_dados.pdf"

    gerar_pdf_executivo_qualidade(
        caminho_pdf=caminho_pdf,
        dashboard=dashboard,
        usuario=usuario
    )

    return FileResponse(
        path=str(caminho_pdf),
        filename="relatorio_executivo_qualidade_dados.pdf",
        media_type="application/pdf"
    )



# ============================================================
# HISTÓRICO DE JOBS DO USUÁRIO
# ============================================================

@app.get("/listar-meus-jobs")
def listar_meus_jobs(request: Request):
    """
    Lista o histórico de jobs do usuário logado.

    Essa rota alimenta a aba Histórico da interface.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "jobs": []
        }

    try:
        jobs = listar_jobs_usuario(
            usuario_id=usuario["id"],
            limite=100
        )

        return {
            "status": "sucesso",
            "mensagem": "Histórico carregado com sucesso.",
            "jobs": jobs
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao listar histórico: {erro}",
            "jobs": []
        }


@app.get("/detalhes-job/{job_id}")
def detalhes_job(request: Request, job_id: str):
    """
    Retorna os detalhes de um job específico do usuário logado.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado.",
            "job": None,
            "dashboard": None
        }

    try:
        job = buscar_job_usuario_por_id(
            usuario_id=usuario["id"],
            job_id=job_id
        )

        if job is None:
            return {
                "status": "erro",
                "mensagem": "Job não encontrado para este usuário.",
                "job": None,
                "dashboard": None
            }

        dashboard = montar_dashboard_qualidade(
            usuario_id=usuario["id"],
            job=job
        )

        return {
            "status": "sucesso",
            "mensagem": "Detalhes do job carregados com sucesso.",
            "job": job,
            "dashboard": dashboard
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao carregar detalhes do job: {erro}",
            "job": None,
            "dashboard": None
        }



@app.post("/limpar-meu-historico")
def limpar_meu_historico(request: Request):
    """
    Limpa o histórico de jobs do usuário logado.

    Remove:
    - registros do banco;
    - pastas físicas dos jobs do usuário.

    Não remove:
    - perfil;
    - preferências;
    - configuração atual;
    - uploads atuais.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    try:
        jobs = listar_jobs_usuario(
            usuario_id=usuario["id"],
            limite=10000
        )

        pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario["id"])
        pastas_removidas = 0

        for job in jobs:
            pasta_job = job.get("pasta_job", "")

            if not pasta_job:
                continue

            caminho_pasta_job = Path(pasta_job).resolve()

            if caminho_esta_dentro_da_pasta(
                caminho=caminho_pasta_job,
                pasta_base=pasta_jobs_usuario
            ):
                if caminho_pasta_job.exists() and caminho_pasta_job.is_dir():
                    shutil.rmtree(caminho_pasta_job)
                    pastas_removidas += 1

        excluir_jobs_usuario(usuario["id"])

        return {
            "status": "sucesso",
            "mensagem": f"Histórico limpo com sucesso. {pastas_removidas} pastas de jobs foram removidas."
        }

    except Exception as erro:
        return {
            "status": "erro",
            "mensagem": f"Erro ao limpar histórico: {erro}"
        }


@app.get("/baixar-relatorio-job/{job_id}")
def baixar_relatorio_job(request: Request, job_id: str):
    """
    Baixa o relatório de um job específico do usuário logado.

    Segurança:
    - exige login;
    - só baixa jobs pertencentes ao usuário;
    - valida se o arquivo está dentro da pasta data/jobs/{usuario_id}.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return RedirectResponse(url="/login", status_code=302)

    job = buscar_job_usuario_por_id(
        usuario_id=usuario["id"],
        job_id=job_id
    )

    if job is None:
        return {
            "status": "erro",
            "mensagem": "Job não encontrado para o usuário logado."
        }

    caminho_relatorio = job["caminho_relatorio"]

    if not caminho_relatorio:
        return {
            "status": "erro",
            "mensagem": "Este job não possui relatório disponível."
        }

    caminho_resolvido = Path(caminho_relatorio).resolve()
    pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario["id"])

    if not caminho_esta_dentro_da_pasta(
        caminho=caminho_resolvido,
        pasta_base=pasta_jobs_usuario
    ):
        return {
            "status": "erro",
            "mensagem": "Relatório inválido para o usuário logado."
        }

    if not caminho_resolvido.exists():
        return {
            "status": "erro",
            "mensagem": "Arquivo de relatório não encontrado."
        }

    formato = str(job["formato_relatorio"] or "").lower().strip()

    if formato == "pdf":
        media_type = "application/pdf"
    elif formato == "csv":
        media_type = "text/csv"
    else:
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return FileResponse(
        path=str(caminho_resolvido),
        filename=caminho_resolvido.name,
        media_type=media_type
    )


# ============================================================
# STATUS DO PIPELINE
# ============================================================

@app.get("/status")
def status_api(request: Request):
    """
    Retorna o status do último job do usuário logado.
    """

    return obter_status_pipeline(request)


def obter_status_pipeline(request: Request = None):
    """
    Monta o status real do pipeline para alimentar a tela.

    No modo web, o status vem do último job do usuário logado.
    Isso evita misturar dados de usuários diferentes ou execuções antigas.
    """

    status = {
        "ultima_execucao": "Ainda não executado",
        "linhas_lidas": 0,
        "linhas_tratadas": 0,
        "linhas_com_erro": 0,
        "arquivo_relatorio_existe": False,
        "status_ultima_execucao": "Aguardando execução",
        "mensagem_status": "Aguardando execução do pipeline",
        "caminho_relatorio": "",
        "formato_relatorio": "excel",
        "job_id": ""
    }

    usuario = None

    if request is not None:
        usuario = exigir_login(request)

    if usuario is None:
        return status

    ultimo_job = buscar_ultimo_job_usuario(usuario["id"])

    if ultimo_job is None:
        return status

    caminho_relatorio = ultimo_job["caminho_relatorio"] or ""
    arquivo_existe = False

    if caminho_relatorio:
        try:
            caminho_resolvido = Path(caminho_relatorio).resolve()
            pasta_jobs_usuario = obter_pasta_jobs_usuario(usuario["id"])

            if caminho_esta_dentro_da_pasta(
                caminho=caminho_resolvido,
                pasta_base=pasta_jobs_usuario
            ):
                arquivo_existe = caminho_resolvido.exists()

        except Exception:
            arquivo_existe = False

    status["ultima_execucao"] = ultimo_job["criado_em"] or "Não informado"
    status["linhas_lidas"] = ultimo_job["linhas_lidas"] or 0
    status["linhas_tratadas"] = ultimo_job["linhas_tratadas"] or 0
    status["linhas_com_erro"] = ultimo_job["linhas_com_erro"] or 0
    status["status_ultima_execucao"] = ultimo_job["status"] or "Aguardando execução"
    status["mensagem_status"] = ultimo_job["mensagem"] or ""
    status["arquivo_relatorio_existe"] = arquivo_existe
    status["caminho_relatorio"] = caminho_relatorio
    status["formato_relatorio"] = ultimo_job["formato_relatorio"] or "excel"
    status["job_id"] = ultimo_job["job_id"] or ""

    return status


# ============================================================
# ROTAS ADMINISTRATIVAS
# ============================================================

@app.post("/reiniciar-log")
def reiniciar_log(request: Request):
    """
    Reinicia arquivos antigos de log.

    Apenas admin pode executar.
    Mantido por compatibilidade com partes antigas do sistema.
    """

    usuario = exigir_login(request)

    if usuario is None:
        return {
            "status": "erro",
            "mensagem": "Usuário não autenticado."
        }

    if not usuario_e_admin(usuario):
        return {
            "status": "erro",
            "mensagem": "Você não tem permissão para reiniciar o log."
        }

    arquivos_para_limpar = [
        CAMINHO_LOG_EXECUCOES,
        CAMINHO_ARQUIVO_ERROS,
        CAMINHO_ARQUIVO_DIAGNOSTICO,
        CAMINHO_RESUMO_ERROS
    ]

    for caminho in arquivos_para_limpar:
        if os.path.exists(caminho):
            os.remove(caminho)

    return {
        "status": "sucesso",
        "mensagem": "Logs reiniciados com sucesso."
    }