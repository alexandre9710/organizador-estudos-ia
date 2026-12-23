# ==============================================================================
# Dockerfile (Multi-stage, Non-Root, Gunicorn) - Organizador de Estudos com IA
# NOTA: Arquivo opcional para implantação em container. NÃO foi executado nem
# validado neste ambiente Windows sem privilégios administrativos/Docker.
# O banco de dados padrão da aplicação local é SQLite (DB_BACKEND=sqlite).
# ==============================================================================

# Etapa 1: Builder (instalação isolada de dependências em wheels/venv)
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir python-dotenv pydantic requests

# Etapa 2: Runtime (imagem enxuta com usuário sem privilégios)
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DB_BACKEND=sqlite \
    DB_PATH=/app/data/organizador_estudos.db

WORKDIR /app

# Cria usuário não-root dedicado
RUN groupadd --gid 10001 appgroup && \
    useradd --uid 10001 --gid appgroup --shell /bin/false --create-home appuser && \
    mkdir -p /app/data && chown -R appuser:appgroup /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appgroup . .

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '5000') + '/login', timeout=3)" || exit 1

CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 60 app:app"]
