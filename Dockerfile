FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.13 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# сначала только зависимости: слой кешируется, пока не меняется uv.lock
# --no-default-groups: без dev и research (jupyter, графики)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project

COPY README.md alembic.ini ./
COPY migrations ./migrations
COPY src ./src
# обученная модель; файл создаёт scripts/train_model.py
COPY models ./models
RUN uv sync --frozen --no-default-groups

RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000

# миграции, потом сервер
CMD ["sh", "-c", "alembic upgrade head && uvicorn service.main:app --host 0.0.0.0 --port 8000"]
