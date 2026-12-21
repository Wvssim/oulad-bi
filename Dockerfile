# Service unique : build Vite puis FastAPI sert tout
# Usage :  docker build -t oulad-bi . && docker run -p 8000:8000 oulad-bi
# Ou via Railway / Render avec une seule URL.

# ── 1. Build du frontend ────────────────────────────────────────────────────
FROM node:22-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --frozen-lockfile

COPY frontend/ ./
# VITE_API_URL vide = même domaine (relatif) ; surcharger si API sur un autre hôte.
# VITE_MODE_DEMO="lecture" par défaut : menu réduit à 4 items, routes sensibles masquées.
# Pour déployer avec toutes les routes : --build-arg VITE_MODE_DEMO=""
ARG VITE_API_URL=""
ARG VITE_MODE_DEMO="lecture"
ARG VITE_POWERBI_EMBED_URL="https://app.powerbi.com/reportEmbed?reportId=48ccc17d-23b2-40c5-a0c4-19bd220116db&autoAuth=true"
ENV VITE_API_URL=${VITE_API_URL}
ENV VITE_MODE_DEMO=${VITE_MODE_DEMO}
ENV VITE_POWERBI_EMBED_URL=${VITE_POWERBI_EMBED_URL}
RUN npm run build

# ── 2. Image finale Python ───────────────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

# Dépendances Python
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Code backend
COPY backend/ ./backend/

# Artefacts ML (joblib + données CSV + metrics.json)
# (déjà copiés via backend/ ci-dessus)

# Build Vite copié depuis l'étape précédente
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

WORKDIR /app/backend

ENV PYTHONPATH=/app/backend

EXPOSE 8000

# Railway injecte $PORT ; on utilise 8000 comme valeur par défaut locale.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
