# syntax=docker/dockerfile:1
FROM python:3.12-slim

WORKDIR /app

# Trust corporate root CAs (e.g. Zscaler) for outbound HTTPS to Yahoo. Drop any
# *.pem/*.crt into ./certs; on a normal network the dir can be empty (no-op).
COPY certs/ /usr/local/share/ca-certificates/extra/
RUN apt-get update \
  && apt-get install -y --no-install-recommends ca-certificates curl \
  && if ls /usr/local/share/ca-certificates/extra/* >/dev/null 2>&1; then \
       for f in /usr/local/share/ca-certificates/extra/*; do \
         cp "$f" "/usr/local/share/ca-certificates/extra-$(basename "$f").crt"; \
       done; \
     fi \
  && update-ca-certificates \
  && rm -rf /var/lib/apt/lists/*

# Make Python's HTTPS stack (used by yfinance/requests) use the system CA bundle.
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --retries=10 \
  CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
