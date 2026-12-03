# Imagem de um módulo do Flora Explorer JP. Uma imagem por módulo, só com o pacote dele:
#   docker build -f infra/docker/Dockerfile --build-arg MODULO=mapa -t flora-mapa .
ARG PYTHON=python:3.12-slim

FROM ghcr.io/astral-sh/uv:0.11.11 AS uv

FROM ${PYTHON} AS build
ARG MODULO
RUN test -n "$MODULO" || (echo "defina --build-arg MODULO=<captura|identificacao|catalogo|mapa>" && exit 1)
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /src
COPY pyproject.toml uv.lock .python-version ./
COPY modulos ./modulos
RUN uv sync --locked --no-dev --no-editable --package "flora-${MODULO}"

FROM ${PYTHON}
ARG MODULO
LABEL org.opencontainers.image.source="https://github.com/ddea-ufpb/flora-explorer-jp" \
      org.opencontainers.image.description="Flora Explorer JP - módulo ${MODULO}" \
      org.opencontainers.image.licenses="MIT"
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    MODULO=${MODULO}
WORKDIR /app
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/saude', timeout=2)"]
CMD ["sh", "-c", "exec uvicorn \"flora_${MODULO}.app:app\" --host 0.0.0.0 --port 8000"]
