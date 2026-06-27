FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml setup.cfg pytest.ini ./
RUN pip install --no-cache-dir -e ".[dev]"

COPY rosa_engine ./rosa_engine
COPY server ./server
COPY client ./client
COPY tests ./tests

RUN mkdir -p /app/data

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
EXPOSE 9020

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "9020"]
