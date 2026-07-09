# Organização do Projeto ETL_PYTHON

Este projeto segue uma estrutura modular para facilitar manutenção, evolução e uso profissional.

## app/api

Contém as rotas da aplicação FastAPI.

As rotas devem apenas receber requisições, validar dados básicos e chamar serviços.

## app/core

Contém configurações centrais do sistema, caminhos, segurança e constantes globais.

## app/db

Contém conexão com banco de dados e repositórios responsáveis por consultar e gravar dados.

## app/services

Contém regras de negócio da aplicação.

Exemplos:
- criação de usuário
- criação de jobs
- execução do pipeline
- geração de relatórios

## app/etl

Contém a lógica de leitura, diagnóstico e transformação dos dados.

## app/reports

Contém a lógica de geração de relatórios Excel, CSV e PDF.

## app/schemas

Contém modelos de dados usados pela aplicação.

## app/utils

Contém funções auxiliares reutilizáveis.

## data/uploads

Arquivos enviados pelos usuários.

## data/jobs

Execuções isoladas por usuário e por job.

Estrutura futura:

data/jobs/{usuario_id}/{job_id}/

## data/processed

Arquivos finais antigos ou compatibilidade temporária.

## data/logs

Logs antigos ou compatibilidade temporária.

## database

Banco SQLite local do sistema.

## templates

Arquivos HTML da interface.

## static

Arquivos CSS, JS e imagens.

## tests

Testes automatizados.

## docs

Documentação técnica do projeto.