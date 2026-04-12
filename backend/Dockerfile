ARG PYTHON_BASE_IMAGE=docker.io/library/python:3.13-slim
FROM ${PYTHON_BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/pyproject.toml /app/backend/pyproject.toml
COPY backend/src /app/backend/src
COPY db /app/db
COPY scripts /app/scripts
COPY .env /app/.env

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e /app/backend

EXPOSE 8000

CMD ["uvicorn", "app_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
