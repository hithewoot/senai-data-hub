def obter_configuracao_visual(modo_tratamento: str) -> dict:
    """
    Define a aparência do Excel conforme o tipo da planilha.
    """

    modo = str(modo_tratamento).strip().lower()

    estilos = {
        "generico": {
            "cor_cabecalho": "1F4E78",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "F8FAFC"
        },

        "worldskills": {
            "cor_cabecalho": "164194",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "EEF4FF"
        },

        "financeiro": {
            "cor_cabecalho": "0F766E",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "ECFDF5"
        },

        "patrimonio": {
            "cor_cabecalho": "92400E",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "FFF7ED"
        },

        "pessoas": {
            "cor_cabecalho": "4338CA",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "EEF2FF"
        },

        "controle_competidores": {
            "cor_cabecalho": "1A4B9F",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "EAF3FF"
        },

        "historico_resultados": {
            "cor_cabecalho": "7C2D12",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "FFF1E6"
        },

        "resultados_modalidade": {
            "cor_cabecalho": "7C2D12",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "FFF1E6"
        },

        "checklist_infraestrutura": {
            "cor_cabecalho": "374151",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "F3F4F6"
        },

        "calendario": {
            "cor_cabecalho": "0369A1",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "E0F2FE"
        },

        "cronograma": {
            "cor_cabecalho": "0369A1",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "E0F2FE"
        },

        "relatorio_pdf": {
            "cor_cabecalho": "4B5563",
            "cor_texto_cabecalho": "FFFFFF",
            "cor_linha_base": "FFFFFF",
            "cor_linha_alternada": "F9FAFB"
        }
    }

    return estilos.get(modo, estilos["generico"])


def coluna_e_identificador(nome_coluna: str) -> bool:
    nome_coluna = str(nome_coluna).lower().strip()

    termos = [
        "id_",
        "id_linha",
        "cpf",
        "cnpj",
        "telefone",
        "whatsapp",
        "celular",
        "cep",
        "codigo",
        "código",
        "agencia",
        "agência",
        "conta",
        "matricula",
        "matrícula",
        "plaqueta",
        "patrimonio",
        "patrimônio",
        "passaporte",
        "bilhete",
        "localizador"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_e_numero_real(nome_coluna: str) -> bool:
    nome_coluna = str(nome_coluna).lower().strip()

    termos = [
        "qtd_",
        "quantidade",
        "percentual",
        "valor",
        "preco",
        "preço",
        "custo",
        "total",
        "pagamento",
        "bolsa",
        "reembolso",
        "pontuacao",
        "pontuação",
        "resultado",
        "idade"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_e_data(nome_coluna: str) -> bool:
    nome_coluna = str(nome_coluna).lower().strip()

    termos = [
        "data",
        "nascimento",
        "inicio",
        "início",
        "fim",
        "carimbo",
        "timestamp",
        "atualizado",
        "recebimento",
        "entrega",
        "devolucao",
        "devolução"
    ]

    return any(termo in nome_coluna for termo in termos)


def coluna_e_texto_longo(nome_coluna: str) -> bool:
    nome_coluna = str(nome_coluna).lower().strip()

    termos = [
        "observacao",
        "observação",
        "descricao",
        "descrição",
        "motivo",
        "experiencia",
        "experiência",
        "rotina",
        "justificativa",
        "pendencia",
        "pendência",
        "atividade",
        "orientacao",
        "orientação"
    ]

    return any(termo in nome_coluna for termo in termos)