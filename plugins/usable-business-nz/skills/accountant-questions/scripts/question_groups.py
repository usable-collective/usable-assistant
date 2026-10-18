#!/usr/bin/env python3
"""Group the transactions an accountant asked about by payee, the most money first, so the owner
answers each payee once.

    python3 question_groups.py list.csv
    python3 question_groups.py < transactions.json
    python3 question_groups.py --example

Each transaction needs a date, a payee (or the bank's description) and an amount, negative for
money out. A CSV needs headings naming them (date; payee, description, details or other party;
amount); JSON is a list of objects with the keys date, payee and amount. Dates are read day first,
as New Zealand banks write them, and shown as "3 Oct 2026"; one that cannot be read is kept as
given.

The six groups with the most money are shown, each with its count, total and dates; the rest come
back as a count and a total, for "and 9 more".
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation

GROUPS_SHOWN = 6
DATE_FORMATS = (
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%Y-%m-%d",
    "%d %b %Y",
    "%d %B %Y",
    "%d/%m/%y",
)
HEADINGS_DATE = ("date", "transaction date", "date of transaction")
HEADINGS_PAYEE = (
    "payee",
    "other party",
    "details",
    "description",
    "memo/description",
    "memo",
)
HEADINGS_AMOUNT = ("amount", "value")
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

EXAMPLE = [
    {"date": "3/10/2026", "payee": "POS W/D BUNNINGS-0915", "amount": "-212.40"},
    {"date": "5/08/2026", "payee": "BUNNINGS 9410 MT WELLINGTON", "amount": "-96.15"},
    {"date": "14/09/2026", "payee": "BUNNINGS 9410 MT WELLINGTON", "amount": "-430.00"},
    {"date": "28/08/2026", "payee": "HARBOUR CAFE LTD", "amount": "1,150.00"},
    {"date": "12/09/2026", "payee": "J SMITH", "amount": "-2,000.00"},
    {"date": "18/09/2026", "payee": "VISA PURCHASE SPOTIFY P1A2", "amount": "-25.99"},
    {"date": "18/08/2026", "payee": "VISA PURCHASE SPOTIFY P1A2", "amount": "-25.99"},
    {"date": "21/09/2026", "payee": "TRADE ME", "amount": "-115.00"},
    {"date": "2/09/2026", "payee": "Z ENERGY NEWMARKET", "amount": "-88.60"},
    {"date": "30/09/2026", "payee": "MITRE 10 MEGA", "amount": "-64.30"},
]


def payee_key(text: str) -> str:
    """One key per payee: its first real word, or its first two when that word is short ("new world")."""
    text = re.sub(r"w/d", " ", (text or "").lower())
    words = [w for w in re.sub(r"[^a-z ]+", " ", text).split() if w not in PAYEE_NOISE]
    return " ".join(words[:2] if words and len(words[0]) <= 3 else words[:1])


def money(value) -> Decimal:
    text = str(value).replace("$", "").replace(",", "").strip()
    try:
        return Decimal(text or "0")
    except InvalidOperation:
        return Decimal("0")


def day(text: str) -> tuple[str, str]:
    """(sort key, "3 Oct 2026") for a date as the list gives it; unread dates are kept as given."""
    for date_format in DATE_FORMATS:
        try:
            when = datetime.strptime(str(text).strip(), date_format)
            return when.strftime("%Y-%m-%d"), f"{when.day} {when.strftime('%b %Y')}"
        except ValueError:
            continue
    return str(text), str(text)


def transactions_read(path: str | None) -> list[dict]:
    if not path:
        return json.load(sys.stdin)
    with open(path, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle))
    headings = [h.strip().lower() for h in rows[0]] if rows else []
    pick = {
        key: next((headings.index(h) for h in names if h in headings), None)
        for key, names in (
            ("date", HEADINGS_DATE),
            ("payee", HEADINGS_PAYEE),
            ("amount", HEADINGS_AMOUNT),
        )
    }
    if None in pick.values():
        sys.exit(
            f"Need headings for the date, payee and amount; this file has: {', '.join(rows[0] if rows else [])}"
        )
    return [
        {key: row[index] for key, index in pick.items()}
        for row in rows[1:]
        if len(row) > max(pick.values())
    ]


def groups_build(transactions: list[dict]) -> dict:
    grouped = defaultdict(list)
    for t in transactions:
        amount = money(t.get("amount", "0"))
        if amount:
            key = (amount > 0, payee_key(t.get("payee", "")) or t.get("payee", ""))
            grouped[key].append(
                (
                    day(t.get("date", "")),
                    amount,
                    " ".join(str(t.get("payee", "")).split()),
                )
            )
    ranked = sorted(grouped.items(), key=lambda kv: -sum(abs(a) for _, a, _ in kv[1]))
    shown = []
    for (money_in, _), rows in ranked[:GROUPS_SHOWN]:
        rows.sort()
        shown.append(
            {
                "payee": max(rows, key=lambda r: abs(r[1]))[2],
                "way": "in" if money_in else "out",
                "count": len(rows),
                "total": f"{sum(abs(a) for _, a, _ in rows):,.2f}",
                "first": rows[0][0][1],
                "last": rows[-1][0][1],
            }
        )
    rest = [abs(a) for _, rows in ranked[GROUPS_SHOWN:] for _, a, _ in rows]
    return {
        "transactions": sum(len(rows) for _, rows in ranked),
        "total": f"{sum(abs(a) for _, rows in ranked for _, a, _ in rows):,.2f}",
        "shown": shown,
        "more_payees": len(ranked) - len(shown),
        "more_total": f"{sum(rest, Decimal('0')):,.2f}",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "path", nargs="?", help="a CSV file; without it, JSON is read from stdin"
    )
    parser.add_argument("--example", action="store_true", help="run a worked example")
    args = parser.parse_args()

    transactions = EXAMPLE if args.example else transactions_read(args.path)
    print(json.dumps(groups_build(transactions), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
