REGRAS_QUALIDADE = {
    "financeiro": {
        "obrigatorias": [
            "cpf",
            "banco",
            "agencia",
            "conta"
        ],
        "recomendadas": [
            "pix",
            "valor",
            "pagamento"
        ]
    },

    "patrimonio": {
        "obrigatorias": [
            "plaqueta",
            "equipamento",
            "matricula",
            "colaborador"
        ],
        "recomendadas": [
            "data_de_recebimento",
            "termo",
            "observacao"
        ]
    },

    "pessoas": {
        "obrigatorias": [
            "nome",
            "email",
            "telefone",
            "cpf"
        ],
        "recomendadas": [
            "cidade",
            "escola",
            "curso",
            "modalidade"
        ]
    },

    "worldskills": {
        "obrigatorias": [
            "nome_completo",
            "email",
            "telefone",
            "data_nascimento",
            "modalidade"
        ],
        "recomendadas": [
            "cidade",
            "escola_senai",
            "curso_tecnico",
            "experiencia"
        ]
    },

    "controle_competidores": {
        "obrigatorias": [
            "competidor",
            "modalidade",
            "status"
        ],
        "recomendadas": [
            "fase",
            "observacao",
            "responsavel"
        ]
    },

    "historico_resultados": {
        "obrigatorias": [
            "ano",
            "competicao",
            "modalidade",
            "competidor",
            "resultado"
        ],
        "recomendadas": [
            "medalha",
            "pontuacao",
            "dr"
        ]
    },

    "checklist_infraestrutura": {
        "obrigatorias": [
            "modalidade",
            "item",
            "status"
        ],
        "recomendadas": [
            "equipamento",
            "pendencia",
            "observacao"
        ]
    },

    "calendario": {
        "obrigatorias": [
            "data",
            "atividade"
        ],
        "recomendadas": [
            "responsavel",
            "local",
            "observacao"
        ]
    },

    "generico": {
        "obrigatorias": [],
        "recomendadas": []
    }
}


def classificar_coluna_por_regra(nome_coluna: str, modo_tratamento: str) -> str:
    """
    Classifica a coluna como obrigatória, recomendada ou opcional.
    """

    modo = str(modo_tratamento).strip().lower()
    coluna = str(nome_coluna).strip().lower()

    regras = REGRAS_QUALIDADE.get(modo, REGRAS_QUALIDADE["generico"])

    for obrigatoria in regras["obrigatorias"]:
        if obrigatoria in coluna:
            return "Obrigatória"

    for recomendada in regras["recomendadas"]:
        if recomendada in coluna:
            return "Recomendada"

    return "Opcional"