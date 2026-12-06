# Multi-stage build: React/Vite frontend served by FastAPI/Uvicorn
FROM node:20-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

COPY backend/ ./backend/
COPY data/ ./data/
COPY evals/ ./evals/
COPY .env.example .env.example
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

RUN pip install --no-cache-dir -r backend/requirements.txt

# Ensure seeded DB and offline/ready KB index exist inside image
RUN python -m backend.app.db.seed && python -m backend.app.kb.ingest

EXPOSE 8080
CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8080", "--ws", "websockets"]
