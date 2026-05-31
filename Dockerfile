FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN pip install --no-cache-dir flask gunicorn requests

COPY . .

RUN mkdir -p data/sequences logs reports invoices dashboard/clients

EXPOSE 5000 8080

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "api.server:app", "--workers", "2", "--timeout", "120"]
