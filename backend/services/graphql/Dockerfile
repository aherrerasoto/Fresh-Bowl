# Contexto de construcción: carpeta backend/
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONPATH=/app:/app/common PYTHONUNBUFFERED=1

COPY services/graphql/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common ./common
COPY services/graphql/graphql_service ./graphql_service

RUN useradd --create-home appuser
USER appuser

EXPOSE 8005
CMD ["uvicorn", "graphql_service.main:app", "--host", "0.0.0.0", "--port", "8005"]
