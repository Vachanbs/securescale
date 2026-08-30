# Build Stage
FROM python:3.11-slim-bookworm AS builder

WORKDIR /app
RUN pip install --no-cache-dir --prefix=/install fastapi uvicorn prometheus-client pydantic

# Final Hardened Runtime Stage
FROM python:3.11-slim-bookworm

# Apply latest security patches to OS packages
RUN apt-get update && \
    apt-get upgrade -y && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -s /sbin/nologin -d /app appuser

WORKDIR /app

COPY --from=builder /install /usr/local
ENV PYTHONUNBUFFERED=1

COPY security/falco/falco_emulator.py .
COPY security/falco/rules.yaml .

RUN chown -R appuser:appgroup /app
USER 10001:10001

EXPOSE 8765

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8765/healthz')" || exit 1

ENTRYPOINT ["uvicorn", "falco_emulator:app", "--host", "0.0.0.0", "--port", "8765"]
