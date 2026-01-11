# Multi-stage build for Bluetooth RAG System
FROM node:18-slim AS frontend-builder

WORKDIR /app/frontend

# Copy frontend files
COPY frontend/package*.json ./
RUN npm install

COPY frontend/ ./
RUN npm run build

# Python runtime stage
FROM python:3.13-slim

WORKDIR /app

# Install curl for healthcheck only
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Copy Python requirements and install (production only - no scraping tools)
COPY requirements-prod.txt .
RUN pip install --no-cache-dir -r requirements-prod.txt

# Copy application code
COPY api/ ./api/
COPY src/ ./src/

# Copy pre-built data (ChromaDB with indexed specs)
COPY data/chroma/ ./data/chroma/

# Copy built frontend from previous stage
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Expose Cloud Run port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# Run the FastAPI server
CMD uvicorn api.server:app --host 0.0.0.0 --port ${PORT}
