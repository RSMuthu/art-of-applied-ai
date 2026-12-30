# Built from the root of the repository, so it gets the exact versions from uv.lock.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-cache
COPY chapters/20-model-deployment/project/gateway.toml .
COPY chapters/20-model-deployment/project/ai_gateway ai_gateway
RUN mkdir data && chown nobody data
USER nobody
EXPOSE 8000
HEALTHCHECK CMD ["/srv/.venv/bin/python", "-c", \
  "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/metrics', timeout=2)"]
CMD ["/srv/.venv/bin/uvicorn", "ai_gateway.app:app", "--host", "0.0.0.0", "--port", "8000"]
