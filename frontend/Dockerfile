# syntax=docker/dockerfile:1
# Dev-mode image for local compose (hot reload not required; runs `next dev`).
FROM node:20-slim

WORKDIR /app

# Trust corporate root CAs (Zscaler) so `npm install` can reach the registry.
COPY certs/ /usr/local/share/ca-certificates/extra/
RUN apt-get update \
  && apt-get install -y --no-install-recommends ca-certificates \
  && if ls /usr/local/share/ca-certificates/extra/* >/dev/null 2>&1; then \
       for f in /usr/local/share/ca-certificates/extra/*; do \
         cp "$f" "/usr/local/share/ca-certificates/extra-$(basename "$f").crt"; \
       done; \
     fi \
  && update-ca-certificates \
  && rm -rf /var/lib/apt/lists/*
ENV NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

EXPOSE 3000
CMD ["npm", "run", "dev"]
