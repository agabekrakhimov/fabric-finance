# fabric-finance

Checks finance transactions and prints a monthly net from revenue and expense rows.

## Quick start

Python 3.11 or newer. On Debian or Ubuntu, install `python3-venv` so Make can create a virtualenv.

```bash
make install
make test
make lint
make run
```

`make install` creates `.venv` and installs the package with pytest and ruff. `make test` runs the unit tests. `make lint` runs ruff. `make run` prints the monthly rollup for `data/transactions.csv`.

The same rollup and tests run in Docker. The image entrypoint is `python -m`, so the default command runs the rollup and `pytest` runs the suite.

```bash
docker build -t fabric-finance .
docker run --rm fabric-finance
docker run --rm fabric-finance pytest
```

## Transactions

`data/transactions.csv` has `transaction_id`, `date` (`YYYY-MM-DD`), `category` (`Revenue` or `Expense`), and `amount` (a positive number). Rows with a bad date, an unknown category, a non-positive or non-numeric amount, a missing id, or a repeated id are reported and left out of the rollup. Amounts are rounded half up to cents.
