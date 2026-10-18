#!/usr/bin/env python3
"""Total a New Zealand bank export: money in and out by month, and the biggest payees each way.

    python3 bank_summary.py export.csv
    python3 bank_summary.py < pasted.txt
    python3 bank_summary.py export.csv --date 1 --description 3 --amount 2
    python3 bank_summary.py --example

Reads the CSV that ANZ, ASB, BNZ, Westpac and Kiwibank internet banking export, including the
lines some banks put above the headings (ASB, a BNZ report) and Kiwibank's layout that has no
headings. Text copied from internet banking works too when its columns are separated by tabs,
commas or runs of spaces.

When it cannot tell which columns hold the date, the description and the amount, it stops with
exit status 2 and shows the first rows with their column numbers. Ask which is which, then run it
again with --date, --description and --amount (a column number from 1, or the heading). For a
debit column and a credit column in place of one amount, use --debit and --credit.

Negative amounts are money out. An ANZ credit card export marks a debit with D instead, and the
script reads that. Dates are read day first (3/10/2026 is 3 Oct 2026), as New Zealand banks write
them.
"""

import argparse
import csv
import io
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

DATE_FORMATS = (
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%Y-%m-%d",
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d/%m/%y",
    "%d-%m-%y",
    "%Y%m%d",
)

# Headings as each bank writes them, lowercased. The first one a layout has is the one used.
HEADINGS_DATE = ("transaction date", "transactiondate", "date of transaction", "date")
HEADINGS_AMOUNT = ("amount",)
HEADINGS_DEBIT = ("amount (debit)", "debit", "debit amount", "withdrawals", "money out")
HEADINGS_CREDIT = ("amount (credit)", "credit", "credit amount", "deposits", "money in")
HEADINGS_PAYEE = (
    "payee",
    "other party",
    "op name",
    "details",
    "memo/description",
    "description",
    "memo",
    "particulars",
    "narrative",
)

# A heading only one bank's export carries, to name the layout in the answer.
BANK_MARKERS = (
    ("ANZ credit card", {"card", "transactiondate", "processeddate"}),
    ("ANZ", {"details", "foreigncurrencyamount"}),
    ("ANZ", {"transaction date", "date processed", "unique id"}),
    ("ASB", {"unique id", "tran type", "memo"}),
    ("BNZ", {"this party account", "other party account"}),
    ("BNZ report", {"ccy", "value date", "trn"}),
    ("Westpac", {"other party", "analysis code"}),
    ("Kiwibank", {"memo/description", "op name"}),
)

ACCOUNT_NUMBER = re.compile(r"^\d{2}-\d{4}-\d{7}-\d{2,3}$")
PAYEE_NOISE = {
    "pos",
    "eftpos",
    "visa",
    "debit",
    "card",
    "purchase",
    "direct",
    "credit",
    "transfer",
    "from",
    "to",
    "the",
}
HEADER_SCAN_ROWS = 15
PAYEES_SHOWN = 8

EXAMPLE = """Created date / time : 1 October 2026 / 09:12:44
Bank 12; Branch 3456; Account 0123456-00 (Business Cheque)
From date 20260801
To date 20260930
Avail Bal : 8,812.35 as of 20260930
Ledger Balance : 8,812.35 as of 20260930
Date,Unique Id,Tran Type,Cheque Number,Payee,Memo,Amount

2026/08/03,2026080301,D/C,,ACME BUILDERS LTD,INV 1042,2300.00
2026/08/05,2026080501,EFTPOS,,BUNNINGS 9410 MT WELLINGTON,EFTPOS,-212.40
2026/08/12,2026081201,DEBIT,,SPARK NZ,Monthly,-95.00
2026/08/19,2026081901,EFTPOS,,BUNNINGS 9410 MT WELLINGTON,EFTPOS,-96.15
2026/08/28,2026082801,D/C,,HARBOUR CAFE LTD,INV 1043,1150.00
2026/09/02,2026090201,EFTPOS,,Z ENERGY NEWMARKET,EFTPOS,-88.60
2026/09/09,2026090901,DEBIT,,SPARK NZ,Monthly,-95.00
2026/09/14,2026091401,EFTPOS,,BUNNINGS 9410 MT WELLINGTON,EFTPOS,-430.00
2026/09/21,2026092101,D/C,,ACME BUILDERS LTD,INV 1051,3450.00
2026/09/25,2026092501,TFR OUT,,INLAND REVENUE,GST,-1240.50
"""


class ColumnsUnknownError(Exception):
    """The export's columns could not be matched to a date, a description and an amount."""


def rows_split(text: str) -> list[list[str]]:
    """Split pasted or exported text into rows, by whichever separator its lines use."""
    lines = [line for line in text.splitlines() if line.strip()]
    sample = lines[: HEADER_SCAN_ROWS + 5]
    counts = {sep: sum(line.count(sep) for line in sample) for sep in ("\t", ",", ";")}
    separator = max(counts, key=counts.get)
    if counts[separator]:
        return [
            [cell.strip() for cell in row]
            for row in csv.reader(io.StringIO("\n".join(lines)), delimiter=separator)
        ]
    return [re.split(r"\s{2,}", line.strip()) for line in lines]


def date_read(text: str) -> date | None:
    text = (text or "").strip().strip('"')
    for candidate in (text, text[:10], text.split(" ")[0], text.split("T")[0]):
        for date_format in DATE_FORMATS:
            try:
                return datetime.strptime(candidate, date_format).date()
            except ValueError:
                continue
    return None


def amount_read(text: str) -> Decimal | None:
    """An amount as the bank writes it: $, commas, NZD, (brackets) or a DR suffix for a debit."""
    text = (
        (text or "")
        .strip()
        .upper()
        .replace("$", "")
        .replace(",", "")
        .replace("NZD", "")
    )
    sign = 1
    if text.endswith("DR"):
        sign, text = -1, text[:-2]
    elif text.endswith("CR"):
        text = text[:-2]
    if text.startswith("(") and text.endswith(")"):
        sign, text = -sign, text[1:-1]
    try:
        return sign * Decimal(text.strip()) if text.strip() else None
    except InvalidOperation:
        return None


def column_find(headings: list[str], wanted: tuple[str, ...]) -> int | None:
    for name in wanted:
        if name in headings:
            return headings.index(name)
    return None


def column_pick(headings: list[str], choice: str | None) -> int | None:
    """A column the person named: a number from 1, or a heading."""
    if choice is None:
        return None
    if choice.isdigit():
        return int(choice) - 1
    return (
        headings.index(choice.strip().lower())
        if choice.strip().lower() in headings
        else None
    )


def layout_find(rows: list[list[str]], choices: dict) -> dict:
    """Which row holds the headings, which columns to read, and the bank whose layout it is.

    Raises:
        ColumnsUnknownError: no row in the first few looks like headings and no columns were named.
    """
    first = rows[0] if rows else []
    if first and ACCOUNT_NUMBER.match(first[0]) and not any(first[1:]):
        # Kiwibank's short export: the account number, then date, description, blank, amount, balance.
        return {
            "bank": "Kiwibank",
            "start": 1,
            "date": 0,
            "payee": [1],
            "amount": 3,
            "debit": None,
            "credit": None,
        }

    named = any(
        choices.get(key) for key in ("date", "description", "amount", "debit", "credit")
    )
    for index, row in enumerate(rows[:HEADER_SCAN_ROWS]):
        headings = [cell.strip().lower() for cell in row]
        if named and not any(date_read(cell) for cell in row):
            columns = {
                key: column_pick(headings, choices.get(key))
                for key in ("date", "amount", "debit", "credit")
            }
            payee = column_pick(headings, choices.get("description"))
            if (
                columns["date"] is not None
                and payee is not None
                and (columns["amount"] is not None or columns["debit"] is not None)
            ):
                return {
                    "bank": "as named",
                    "start": index + 1,
                    "payee": [payee],
                    **columns,
                }
        date_column = column_find(headings, HEADINGS_DATE)
        amount = column_find(headings, HEADINGS_AMOUNT)
        debit = column_find(headings, HEADINGS_DEBIT)
        credit = column_find(headings, HEADINGS_CREDIT)
        payee = [headings.index(name) for name in HEADINGS_PAYEE if name in headings]
        if (
            date_column is not None
            and payee
            and (amount is not None or debit is not None)
        ):
            bank = next(
                (name for name, marks in BANK_MARKERS if marks <= set(headings)),
                "unknown",
            )
            return {
                "bank": bank,
                "start": index + 1,
                "date": date_column,
                "payee": payee,
                "amount": amount,
                "debit": debit if amount is None else None,
                "credit": credit if amount is None else None,
                "type": headings.index("type") if bank == "ANZ credit card" else None,
            }

    if named:
        # Columns named for an export with no heading row: read every row.
        columns = {
            key: column_pick([], choices.get(key))
            for key in ("date", "amount", "debit", "credit")
        }
        payee = column_pick([], choices.get("description"))
        if columns["date"] is not None and payee is not None:
            return {"bank": "as named", "start": 0, "payee": [payee], **columns}
    raise ColumnsUnknownError


def cell(row: list[str], index: int | None) -> str:
    return row[index] if index is not None and index < len(row) else ""


def transactions_read(rows: list[list[str]], layout: dict) -> tuple[list[dict], int]:
    """Each row as {date, payee, amount}, negative for money out. Rows with no date or amount
    (totals, footers, blank lines) are skipped and counted."""
    transactions, skipped = [], 0
    for row in rows[layout["start"] :]:
        when = date_read(cell(row, layout["date"]))
        if layout.get("amount") is not None:
            amount = amount_read(cell(row, layout["amount"]))
            if amount is not None and layout.get("type") is not None:
                amount = (
                    -abs(amount)
                    if cell(row, layout["type"]).upper() == "D"
                    else abs(amount)
                )
        else:
            debit = amount_read(cell(row, layout.get("debit"))) or Decimal("0")
            credit = amount_read(cell(row, layout.get("credit"))) or Decimal("0")
            amount = credit - abs(debit) if (debit or credit) else None
        if when is None or amount is None:
            skipped += 1
            continue
        payee = next((cell(row, i) for i in layout["payee"] if cell(row, i)), "")
        transactions.append(
            {
                "date": when,
                "payee": " ".join(payee.split()).strip(" ;"),
                "amount": amount,
            }
        )
    return transactions, skipped


def payee_key(text: str) -> str:
    """One key per payee: its first real word, or its first two when that word is short ("new world")."""
    text = re.sub(r"w/d", " ", (text or "").lower())
    words = [w for w in re.sub(r"[^a-z ]+", " ", text).split() if w not in PAYEE_NOISE]
    return " ".join(words[:2] if words and len(words[0]) <= 3 else words[:1])


def money(value: Decimal) -> str:
    return f"{abs(value):,.2f}"


def day(value: date) -> str:
    return f"{value.day} {value.strftime('%b %Y')}"


def payees_rank(transactions: list[dict]) -> dict:
    groups = defaultdict(list)
    for transaction in transactions:
        groups[payee_key(transaction["payee"]) or transaction["payee"]].append(
            transaction
        )
    ranked = sorted(groups.values(), key=lambda g: -sum(abs(t["amount"]) for t in g))
    shown = [
        {
            "payee": max(group, key=lambda t: abs(t["amount"]))["payee"][:32],
            "count": len(group),
            "total": money(sum((t["amount"] for t in group), Decimal("0"))),
        }
        for group in ranked[:PAYEES_SHOWN]
    ]
    rest = [t for group in ranked[PAYEES_SHOWN:] for t in group]
    return {
        "shown": shown,
        "more_payees": len(ranked) - len(shown),
        "more_total": money(sum((t["amount"] for t in rest), Decimal("0"))),
    }


def summary_build(transactions: list[dict], layout: dict, skipped: int) -> dict:
    money_in = [t for t in transactions if t["amount"] > 0]
    money_out = [t for t in transactions if t["amount"] < 0]
    months = defaultdict(lambda: {"in": Decimal("0"), "out": Decimal("0")})
    for t in transactions:
        months[(t["date"].year, t["date"].month)][
            "in" if t["amount"] > 0 else "out"
        ] += t["amount"]
    return {
        "bank": layout["bank"],
        "transactions": len(transactions),
        "rows_skipped": skipped,
        "first": day(min(t["date"] for t in transactions)) if transactions else None,
        "last": day(max(t["date"] for t in transactions)) if transactions else None,
        "money_in": money(sum((t["amount"] for t in money_in), Decimal("0"))),
        "money_out": money(sum((t["amount"] for t in money_out), Decimal("0"))),
        "months": [
            {
                "month": date(year, month, 1).strftime("%b %Y"),
                "in": money(totals["in"]),
                "out": money(totals["out"]),
            }
            for (year, month), totals in sorted(months.items())
        ],
        "payees_out": payees_rank(money_out),
        "payees_in": payees_rank(money_in),
    }


def preview(rows: list[list[str]]) -> str:
    lines = [
        "Which columns hold the date, the description and the amount? The first rows:"
    ]
    for row in rows[:6]:
        lines.append(
            "  " + " | ".join(f"{i + 1}: {value[:24]}" for i, value in enumerate(row))
        )
    lines.append(
        "Run again with --date N --description N --amount N (or --debit N --credit N)."
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "path", nargs="?", help="the export; without it, text is read from stdin"
    )
    parser.add_argument(
        "--date", help="the date column: a number from 1, or its heading"
    )
    parser.add_argument("--description", help="the payee or description column")
    parser.add_argument("--amount", help="the amount column, negative for money out")
    parser.add_argument(
        "--debit", help="a money-out column, when there is no single amount"
    )
    parser.add_argument(
        "--credit", help="a money-in column, when there is no single amount"
    )
    parser.add_argument(
        "--example", action="store_true", help="run a worked example (an ASB export)"
    )
    args = parser.parse_args()

    if args.example:
        text = EXAMPLE
    elif args.path:
        with open(args.path, encoding="utf-8-sig", errors="replace") as handle:
            text = handle.read()
    else:
        text = sys.stdin.read()

    rows = rows_split(text)
    choices = {
        key: getattr(args, key)
        for key in ("date", "description", "amount", "debit", "credit")
    }
    try:
        layout = layout_find(rows, choices)
    except ColumnsUnknownError:
        print(preview(rows))
        return 2

    transactions, skipped = transactions_read(rows, layout)
    if not transactions:
        print(preview(rows))
        return 2
    print(json.dumps(summary_build(transactions, layout, skipped), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
