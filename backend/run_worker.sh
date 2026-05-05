#!/usr/bin/env bash
# AI Call worker — host'da ishlaydi (Docker EMAS), chunki SIP/RTP Docker NAT bilan ishlamaydi.
# Postgres/Redis/MinIO esa Docker'da, localhost orqali ulanadi.
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"

# .env yuklash (POSTGRES_HOST/REDIS_HOST'ni localhost'ga override qilamiz)
set -a
# shellcheck disable=SC1091
source "$ROOT/.env"
export POSTGRES_HOST=localhost
export REDIS_HOST=localhost
export MINIO_HOST=localhost
set +a

# Virtualenv (Python 3.11 — Docker bilan bir xil)
if [ ! -d ".venv" ]; then
  uv venv --python 3.11 .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

# Dependencies'ni pyproject'dan to'g'ridan-to'g'ri o'rnatamiz (paket build qilmasdan).
if [ ! -f ".venv/.deps_installed" ]; then
  uv pip install \
    "fastapi>=0.115.0" "uvicorn[standard]>=0.32.0" \
    "pydantic[email]>=2.9.0" "pydantic-settings>=2.5.0" "email-validator>=2.2.0" \
    "sqlalchemy>=2.0.36" "alembic>=1.13.0" "asyncpg>=0.30.0" "psycopg[binary]>=3.2.0" \
    "python-jose[cryptography]>=3.3.0" "passlib[bcrypt]>=1.7.4" "bcrypt<4.0" \
    "python-multipart>=0.0.12" "structlog>=24.4.0" \
    "arq>=0.26.0" "redis>=5.1.0" "minio>=7.2.0" \
    "httpx>=0.28.0" "websockets>=13.0" \
    "google-genai>=0.5.0" "requests>=2.32.0" \
    "numpy>=1.26.0" "scipy>=1.13.0" \
    "cryptography>=43.0.0" "aiosmtplib>=3.0.0" "jinja2>=3.1.0" "python-slugify>=8.0.0"
  touch .venv/.deps_installed
fi

# PYTHONPATH — backend root'i bilan `app` paketi import qilinadi
export PYTHONPATH="$(pwd):${PYTHONPATH:-}"

# Worker
exec arq app.workers.WorkerSettings
