"""Check finance transactions and roll them up by month."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

CATEGORIES = frozenset({"Revenue", "Expense"})
CENT = Decimal("0.01")
DATE_FORMAT = "%Y-%m-%d"


@dataclass(frozen=True)
class Transaction:
    transaction_id: str
    month: str
    category: str
    amount: Decimal


@dataclass(frozen=True)
class Issue:
    transaction_id: str
    message: str

    def __str__(self) -> str:
        label = self.transaction_id or "(missing id)"
        return f"{label}: {self.message}"


@dataclass(frozen=True)
class MonthTotal:
    month: str
    revenue: Decimal
    expense: Decimal

    @property
    def net(self) -> Decimal:
        return self.revenue - self.expense


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def validate_rows(rows: list[dict[str, str]]) -> tuple[list[Transaction], list[Issue]]:
    seen: set[str] = set()
    valid: list[Transaction] = []
    issues: list[Issue] = []
    for row in rows:
        transaction, row_issues = _validate_row(row, seen)
        issues.extend(row_issues)
        if transaction is None:
            continue
        seen.add(transaction.transaction_id)
        valid.append(transaction)
    return valid, issues


def _field(row: dict[str, str], name: str) -> str:
    return (row.get(name) or "").strip()


def _validate_row(
    row: dict[str, str], seen: set[str]
) -> tuple[Transaction | None, list[Issue]]:
    transaction_id = _field(row, "transaction_id")
    issues: list[Issue] = []

    date_text = _field(row, "date")
    month = ""
    if len(date_text) != 10 or date_text[4] != "-" or date_text[7] != "-":
        issues.append(Issue(transaction_id, "date must be YYYY-MM-DD"))
    else:
        try:
            parsed = datetime.strptime(date_text, DATE_FORMAT)
        except ValueError:
            issues.append(Issue(transaction_id, "date must be YYYY-MM-DD"))
        else:
            month = f"{parsed.year:04d}-{parsed.month:02d}"

    category = _field(row, "category")
    if category not in CATEGORIES:
        issues.append(Issue(transaction_id, "category must be Revenue or Expense"))

    amount: Decimal | None
    try:
        amount = Decimal(_field(row, "amount"))
    except InvalidOperation:
        issues.append(Issue(transaction_id, "amount must be a number"))
        amount = None
    else:
        if amount <= 0:
            issues.append(Issue(transaction_id, "amount must be positive"))
            amount = None

    if transaction_id == "":
        issues.append(Issue(transaction_id, "transaction_id is required"))
    elif transaction_id in seen:
        issues.append(Issue(transaction_id, "duplicate transaction_id"))

    if issues or amount is None or not month or category not in CATEGORIES:
        return None, issues

    return Transaction(transaction_id, month, category, money(amount)), []


def monthly_net(transactions: list[Transaction]) -> list[MonthTotal]:
    totals: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"Revenue": Decimal(0), "Expense": Decimal(0)}
    )
    for transaction in transactions:
        totals[transaction.month][transaction.category] += transaction.amount
    return [
        MonthTotal(month, money(parts["Revenue"]), money(parts["Expense"]))
        for month, parts in sorted(totals.items())
    ]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0] if args else "data/transactions.csv")
    if not path.is_file():
        print(f"No transaction file at {path}", file=sys.stderr)
        return 1

    transactions, issues = validate_rows(load_csv(path))
    for issue in issues:
        print(issue, file=sys.stderr)
    for total in monthly_net(transactions):
        print(
            f"{total.month}  revenue={total.revenue:.2f}  "
            f"expense={total.expense:.2f}  net={total.net:.2f}"
        )
    return 1 if issues else 0
