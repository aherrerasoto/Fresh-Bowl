# Contexto de construcción: carpeta backend/
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONPATH=/app:/app/common PYTHONUNBUFFERED=1

COPY gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common ./common
COPY gateway/gateway_service ./gateway_service

RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "gateway_service.main:app", "--host", "0.0.0.0", "--port", "8000"]
