# ── Stage 1 : build du frontend Vite ──────────────────────────────────────────
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build


# ── Stage 2 : application Django ──────────────────────────────────────────────
FROM python:3.12-slim
WORKDIR /app

# Dépendances système minimales
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Dépendances Python
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Code source Django
COPY . .

# Frontend buildé depuis le stage 1
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Collectstatic (les migrations sont lancées à l'exécution via entrypoint.sh)
RUN python manage.py collectstatic --noinput

COPY entrypoint.sh ./
RUN chmod +x entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
