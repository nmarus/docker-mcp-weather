# Stage 1: builder — install Python dependencies
FROM python:3.14-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: runtime — minimal image with only app code and installed packages
FROM python:3.14-slim
WORKDIR /app

# Install curl for HEALTHCHECK (not included in python:3.12-slim by default)
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for running the application
RUN groupadd --gid 1001 appgroup \
    && useradd --uid 1001 --gid 1001 --no-create-home --shell /bin/false appuser

# Copy installed Python packages from builder (avoids reinstalling in runtime)
COPY --from=builder /usr/local/lib/python3.12/site-packages \
     /usr/local/lib/python3.12/site-packages
# Copy uvicorn and other installed binaries from builder
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn

# Copy application source
COPY src/ src/
COPY main.py .
COPY requirements.txt .

# Set ownership of application files, then drop to non-root user
RUN chown -R appuser:appgroup /app
USER appuser

# Expose default port
EXPOSE 8000

# HEALTHCHECK probes /health every 30s using curl
# NOTE: HEALTHCHECK uses hardcoded port 8000 — runtime PORT env var is NOT
# available to HEALTHCHECK CMD. If you run with a custom PORT, the health check
# still probes port 8000. This is a known Docker limitation.
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Use ENTRYPOINT + CMD shell form to allow ${PORT:-8000} substitution.
# PORT env var is read by uvicorn's --port via shell expansion in CMD.
# Default port: 8000. Override at runtime: docker run -e PORT=9000 <image>
ENTRYPOINT ["sh", "-c"]
CMD ["python -m uvicorn src.server.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
