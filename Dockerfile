FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
ARG APP_COMMIT_SHA=unavailable
ENV APP_COMMIT_SHA=$APP_COMMIT_SHA
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src ./src
# Fresh bounded gateway workers must not repeatedly parse the entire SDK stack.
# Compile trusted locked packages during build; the runtime filesystem stays read-only.
RUN uv sync --locked --no-dev --no-editable --compile-bytecode
RUN .venv/bin/python -m market_explorer.agent_release build-record --output /app/agent-build-record.json
FROM python:3.12-slim
ARG APP_COMMIT_SHA=unavailable
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
ENV APP_COMMIT_SHA=$APP_COMMIT_SHA EVAL_REPORT_DIR=/app/evals/reports AGENT_BUILD_RECORD=/app/agent-build-record.json
COPY --from=build /app/.venv /app/.venv
COPY --from=build /app/agent-build-record.json /app/agent-build-record.json
COPY src ./src
COPY data ./data
COPY evals ./evals
COPY assets ./assets
COPY .streamlit ./.streamlit
USER 10001:10001
EXPOSE 8501 9100 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=30s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=2)"]
CMD ["python", "-m", "market_explorer.startup", "--serve"]
