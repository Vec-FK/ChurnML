FROM python:3.12-slim AS builder
WORKDIR /app
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && pip uninstall -y httpx \
 && find /opt/venv -type d -name "__pycache__" -prune -exec rm -rf {} + \
 && find /opt/venv -type d \( -name "tests" -o -name "test" \) -prune -exec rm -rf {} + \
 && find /opt/venv -name "*.pyi" -delete \
 && rm -rf /opt/venv/lib/python3.12/site-packages/pip \
           /opt/venv/lib/python3.12/site-packages/pip-*.dist-info \
 && rm -rf /opt/venv/lib/python3.12/site-packages/tzdata \
           /opt/venv/lib/python3.12/site-packages/tzdata-*.dist-info

FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/Vec-FK/ChurnML"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY api/ ./api/
COPY src/ ./src/
COPY models/ ./models/
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
RUN useradd --uid 10001 --no-create-home appuser
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=30s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]