FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --all-extras --no-install-project
COPY . .
RUN uv sync --locked --no-dev --all-extras

ENV PATH="/app/.venv/bin:$PATH"
CMD ["airflow", "standalone"]
