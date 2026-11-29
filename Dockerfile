FROM python:3.14-alpine
ENV PYTHONUNBUFFERED=1
ENV DB_PATH=/app/data/bot.sqlite3
WORKDIR /app
COPY bot/ bot/
CMD ["python", "-m", "bot"]
