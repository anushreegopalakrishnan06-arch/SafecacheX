# ==============================================================================
# SafeCache X - Backend Production Dockerfile
# Trust-Aware, Cost-Optimized Semantic Caching Middleware
# ==============================================================================

FROM python:3.11-slim as base

# Set environment flags
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PYTHONPATH=/app

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Create application data directories with non-root ownership
RUN mkdir -p /app/data /app/data/chroma /app/data/storage \
    && useradd -u 1001 -m -s /bin/bash appuser \
    && chown -R appuser:appuser /app

# Copy application source code
COPY --chown=appuser:appuser . /app/

# Switch to unprivileged user
USER appuser

# Expose FastAPI ASGI port
EXPOSE 8000

# Container Healthcheck
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# Launch production Uvicorn server (single worker prevents SQLite/Chroma lock contention)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
