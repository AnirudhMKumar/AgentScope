FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system agentscope && adduser --system --ingroup agentscope agentscope

COPY pyproject.toml ./
COPY app ./app
COPY simulator ./simulator
COPY alembic.ini ./
COPY alembic ./alembic
COPY mvp_verify ./mvp_verify

RUN pip install --upgrade pip && pip install .

USER agentscope

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]

