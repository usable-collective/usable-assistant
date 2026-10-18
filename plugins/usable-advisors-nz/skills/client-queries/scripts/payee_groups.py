#!/usr/bin/env python3
"""Group bank transactions by payee and direction, so a client is asked about each payee once.

    python3 payee_groups.py statement.csv
    python3 payee_groups.py < transactions.json
    python3 payee_groups.py --example

Each transaction needs: date, payee (or the bank's description) and amount, negative for money
out. An id column is carried through when there is one. A CSV needs those column headings; JSON
is a list of objects with those keys. Dates are kept as the export gives them.

Groups come out money in first, then money out, the largest total first in each. A group of one
transaction is a one-off.
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal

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
    {
        "id": "row 2",
        "date": "3 Jun 2026",
        "payee": "POS W/D BUNNINGS-0915",
        "amount": "-212.40",
    },
    {
        "id": "row 3",
        "date": "9 Jun 2026",
        "payee": "POS W/D BUNNINGS-1302",
        "amount": "-96.15",
    },
    {"id": "row 4", "date": "12 Jun 2026", "payee": "J SMITH", "amount": "2000.00"},
    {
        "id": "row 5",
        "date": "14 Jun 2026",
        "payee": "BUNNINGS 9410 MT WELL",
        "amount": "-430.00",
    },
    {
        "id": "row 6",
        "date": "18 Jun 2026",
        "payee": "VISA PURCHASE SPOTIFY P1A2",
        "amount": "-25.99",
    },
    {"id": "row 7", "date": "21 Jun 2026", "payee": "TRADE ME", "amount": "-1,150.00"},
]


def payee_key(text: str) -> str:
    """The payee's first real word, or its first two when that word is short ("new world")."""
    words = [
        w
        for w in re.sub(r"[^a-z ]+", " ", (text or "").lower()).split()
        if len(w) > 1 and w not in PAYEE_NOISE
    ]
    return " ".join(words[:2] if words and len(words[0]) <= 3 else words[:1])


def money(value) -> Decimal:
    return Decimal(str(value).replace("$", "").replace(",", "").strip() or "0")


def groups_build(transactions: list[dict]) -> dict:
    grouped = defaultdict(list)
    for transaction in transactions:
        amount = money(transaction.get("amount", "0"))
        way = "in" if amount > 0 else "out"
        grouped[(way, payee_key(transaction.get("payee", "")))].append(
            (transaction, amount)
        )

    groups = []
    for (way, key), members in grouped.items():
        total = sum((amount for _, amount in members), Decimal("0"))
        groups.append(
            {
                "way": way,
                "payee": members[0][0].get("payee", "") if len(members) == 1 else key,
                "count": len(members),
                "total": f"{abs(total):,.2f}",
                "items": [
                    {
                        "id": t.get("id", ""),
                        "date": t.get("date", ""),
                        "amount": f"{abs(amount):,.2f}",
                    }
                    for t, amount in members
                ],
            }
        )
    groups.sort(key=lambda g: (g["way"] != "in", -money(g["total"])))

    return {
        "transactions": len(transactions),
        "groups": [g for g in groups if g["count"] > 1],
        "one_offs": [g for g in groups if g["count"] == 1],
    }


def transactions_read(path: str | None) -> list[dict]:
    if path:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    return json.load(sys.stdin)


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
