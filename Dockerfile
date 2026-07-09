FROM python:3.10-slim

# Instala as dependências de sistema necessárias para conexões SQL Server, pyodbc e criptografia
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    gnupg \
    libgssapi-krb5-2 \
    unixodbc \
    unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copia os requisitos e instala as bibliotecas do Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o resto dos arquivos do projeto
COPY . .

# Cria as pastas que o seu projeto api.py exige
RUN mkdir -p jobs uploads logs data

# Expõe a porta que o Render vai usar
EXPOSE 10000

# Comando para rodar a sua API exatamente como configuramos
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "10000"]