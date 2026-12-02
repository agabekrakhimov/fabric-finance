FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY tests ./tests
COPY data ./data

RUN pip install --no-cache-dir ".[dev]"

ENTRYPOINT ["python", "-m"]
CMD ["fabric_finance", "data/transactions.csv"]
