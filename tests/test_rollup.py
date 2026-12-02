from decimal import Decimal
from pathlib import Path

from fabric_finance.rollup import load_csv, main, monthly_net, validate_rows


def _row(transaction_id, date, category, amount):
    return {
        "transaction_id": transaction_id,
        "date": date,
        "category": category,
        "amount": amount,
    }


def test_monthly_net_sums_revenue_and_expense():
    rows = [
        _row("a", "2024-01-15", "Revenue", "1200.00"),
        _row("b", "2024-01-20", "Expense", "450.50"),
        _row("c", "2024-02-02", "Revenue", "800.00"),
        _row("d", "2024-02-11", "Expense", "125.25"),
        _row("e", "2024-02-18", "Expense", "74.75"),
    ]
    transactions, issues = validate_rows(rows)
    assert issues == []
    totals = monthly_net(transactions)
    assert [(item.month, item.revenue, item.expense, item.net) for item in totals] == [
        ("2024-01", Decimal("1200.00"), Decimal("450.50"), Decimal("749.50")),
        ("2024-02", Decimal("800.00"), Decimal("200.00"), Decimal("600.00")),
    ]


def test_rejects_bad_date_category_amount_and_duplicate():
    rows = [
        _row("ok", "2024-03-01", "Revenue", "10"),
        _row("bad-date", "March 1", "Revenue", "10"),
        _row("bad-cat", "2024-03-01", "Tax", "10"),
        _row("bad-amt", "2024-03-01", "Expense", "0"),
        _row("bad-num", "2024-03-01", "Expense", "n/a"),
        _row("", "2024-03-01", "Expense", "5"),
        _row("ok", "2024-03-02", "Expense", "4"),
    ]
    transactions, issues = validate_rows(rows)
    assert [item.transaction_id for item in transactions] == ["ok"]
    messages = [(issue.transaction_id, issue.message) for issue in issues]
    assert messages == [
        ("bad-date", "date must be YYYY-MM-DD"),
        ("bad-cat", "category must be Revenue or Expense"),
        ("bad-amt", "amount must be positive"),
        ("bad-num", "amount must be a number"),
        ("", "transaction_id is required"),
        ("ok", "duplicate transaction_id"),
    ]


def test_rounds_half_up_to_cents():
    transactions, issues = validate_rows([_row("a", "2024-04-01", "Revenue", "1.005")])
    assert issues == []
    assert transactions[0].amount == Decimal("1.01")


def test_sample_file_is_clean():
    path = Path("data/transactions.csv")
    transactions, issues = validate_rows(load_csv(path))
    assert issues == []
    assert [item.month for item in monthly_net(transactions)] == ["2024-01", "2024-02"]


def test_main_prints_rollup_and_rejects_invalid_rows(tmp_path, capsys):
    good = tmp_path / "good.csv"
    good.write_text(
        "transaction_id,date,category,amount\n"
        "a,2024-03-01,Revenue,10.00\n"
        "b,2024-03-02,Expense,3.50\n",
        encoding="utf-8",
    )
    assert main([str(good)]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == "2024-03  revenue=10.00  expense=3.50  net=6.50"
    assert captured.err == ""

    bad = tmp_path / "bad.csv"
    bad.write_text(
        "transaction_id,date,category,amount\n"
        "a,2024-03-01,Revenue,-1\n",
        encoding="utf-8",
    )
    assert main([str(bad)]) == 1
    captured = capsys.readouterr()
    assert "a: amount must be positive" in captured.err


def test_main_missing_file(capsys):
    assert main(["data/does-not-exist.csv"]) == 1
    assert "No transaction file" in capsys.readouterr().err
