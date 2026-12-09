# Contexto de construcción: carpeta backend/
FROM python:3.13-slim

WORKDIR /app
ENV PYTHONPATH=/app:/app/common PYTHONUNBUFFERED=1

COPY services/payments/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common ./common
COPY services/payments/payments_service ./payments_service

RUN useradd --create-home appuser && mkdir -p /app/data && chown -R appuser /app/data
USER appuser

EXPOSE 8004
CMD ["uvicorn", "payments_service.main:app", "--host", "0.0.0.0", "--port", "8004"]
