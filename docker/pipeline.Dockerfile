FROM python:3.12-slim AS builder
WORKDIR /app
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
 && find /opt/venv -type d -name "__pycache__" -prune -exec rm -rf {} + \
 && find /opt/venv -type d \( -name "tests" -o -name "test" \) -prune -exec rm -rf {} + \
 && find /opt/venv -name "*.pyi" -delete \
 && rm -rf /opt/venv/lib/python3.12/site-packages/pip \
           /opt/venv/lib/python3.12/site-packages/pip-*.dist-info

FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/Vec-FK/ChurnML"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY src/ ./src/
COPY data/sample/ ./data/sample/
COPY db/schema.sql ./db/schema.sql
RUN useradd --uid 10001 --no-create-home appuser \
 && chown -R 10001:10001 /app
USER 10001
ENTRYPOINT ["python", "-m"]
CMD ["src.load_data"]
