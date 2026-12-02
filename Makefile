VENV := .venv
PYTHON := $(VENV)/bin/python

.PHONY: install test lint run

install: $(PYTHON)

$(PYTHON):
	python3 -m venv $(VENV)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"

test: install
	$(PYTHON) -m pytest

lint: install
	$(PYTHON) -m ruff check src tests

run: install
	$(PYTHON) -m fabric_finance data/transactions.csv
