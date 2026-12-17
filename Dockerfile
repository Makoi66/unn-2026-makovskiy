FROM python:3.14-alpine AS build
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.14-alpine
ENV PYTHONUNBUFFERED=1
ENV DB_PATH=/app/data/bot.sqlite3
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH=/app
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY bot/ bot/
CMD ["python", "-u", "-m", "bot"]
