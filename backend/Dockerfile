FROM python:3.12-slim
ARG BUILD_CA=/etc/ssl/certs/ca-certificates.crt
RUN --mount=type=secret,id=build_ca PIP_CERT=${BUILD_CA:-/etc/ssl/certs/ca-certificates.crt} python -m pip install --no-cache-dir uv==0.13.9
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH" UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=build_ca SSL_CERT_FILE="$BUILD_CA" UV_NATIVE_TLS=true uv sync --frozen --no-dev --no-install-project
RUN useradd --create-home --uid 10001 devcollab
COPY --chown=devcollab:devcollab . .
USER devcollab
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
