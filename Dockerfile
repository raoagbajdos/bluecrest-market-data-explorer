FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src ./src
RUN uv sync --locked --no-dev --no-editable
FROM python:3.12-slim
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
COPY --from=build /app/.venv /app/.venv
COPY src ./src
COPY data ./data
COPY assets ./assets
COPY .streamlit ./.streamlit
USER 10001:10001
EXPOSE 8501 9100 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=30s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=2)"]
CMD ["python", "-m", "market_explorer.startup", "--serve"]
