# ==============================
# CONFIGURAÇÕES DO PROJETO ETL
# BASE: INSCRIÇÕES WORLDSKILLS
# ==============================

from app.core.settings import (
    PASTA_RAW,
    PASTA_PROCESSED,
    PASTA_LOGS
)

# ============================================================
# CAMINHOS PADRÃO DO SISTEMA
# ============================================================

CAMINHO_ARQUIVO_BRUTO = str(PASTA_RAW / "inscricoes_worldskills.xlsx")

ABA_ORIGEM = "Form Responses 1 - wp"

CAMINHO_ARQUIVO_TRATADO = str(PASTA_PROCESSED / "inscricoes_tratadas.csv")

CAMINHO_ARQUIVO_ERROS = str(PASTA_LOGS / "erros_etl.csv")

CAMINHO_ARQUIVO_DIAGNOSTICO = str(PASTA_LOGS / "diagnostico.csv")

CAMINHO_LOG_EXECUCOES = str(PASTA_LOGS / "log_execucoes.csv")

CAMINHO_RELATORIO_EXCEL = str(PASTA_PROCESSED / "relatorio_etl_worldskills.xlsx")

CAMINHO_RESUMO_ERROS = str(PASTA_LOGS / "resumo_erros.csv")

# ============================================================
# COLUNAS OBRIGATÓRIAS
# ============================================================

COLUNAS_OBRIGATORIAS = [
    "data_inscricao",
    "nome_completo",
    "email",
    "telefone",
    "data_nascimento",
    "modalidade"
]

# ============================================================
# MAPA DE COLUNAS
# ============================================================

MAPA_COLUNAS = {
    "timestamp": "data_inscricao",

    "nome_completo": "nome_completo",

    "e_mail_canal_oficial_de_comunicacao": "email",
    "email_canal_oficial_de_comunicacao": "email",
    "e_mail": "email",
    "email": "email",

    "telefone_whatsapp": "telefone",
    "telefone_whats_app": "telefone",

    "cidade_onde_reside": "cidade",

    "data_de_nascimento": "data_nascimento",

    "situacao_escolar_atual": "situacao_escolar",

    "modalidade_ocupacao_pretendida": "modalidade",

    "voce_realiza_ou_realizou_algum_curso_tecnico_se_voce_e_aluno_nem_e_sua_formacao_tecnica_e_foi_pelo_senai_assinale_a_primeira_ou_segunda_opcao": "curso_tecnico_status",

    "em_qual_escola_senai_voce_faz_fez_seu_curso_tecnico_se_voce_e_aluno_nem_e_sua_formacao_tecnica_e_foi_pelo_senai_assinale_a_escola_senai_que_seu_curso_esta_vinculado": "escola_senai",

    "caso_sua_formacao_tecnica_seja_em_outra_instituicao_informe_qual": "outra_instituicao",

    "qual_curso_tecnico_voce_fez_faz": "curso_tecnico",

    "voce_ja_participou_de_projetos_tecnicos_competicoes_ou_olimpiadas": "participou_projetos",

    "se_respondeu_sim_descreva_brevemente_sua_experiencia": "experiencia",

    "qual_a_sua_disponibilidade_diaria_para_realizar_os_treinamentos_no_senai_santo_amaro": "disponibilidade_diaria",

    "descreva_brevemente_sua_rotina_diaria_destacando_seus_compromissos_fixos_ex_horario_de_aulas_de_cursos_e_etc": "rotina_diaria",

    "por_que_voce_deseja_participar_do_ciclo_worldskills": "motivo_participacao",

    "conta_escola": "conta_escola",

    "apto_idade": "apto_idade"
}