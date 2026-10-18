#!/usr/bin/env python3
"""Screen a transaction export for coding to look at: payees, and accounts, coded more than one way.

    python3 coding_screen.py lines.csv
    python3 coding_screen.py < lines.json
    python3 coding_screen.py --example

Each line needs: id (or the export's row), date, payee, amount, account and tax_code. A CSV
needs those column headings; JSON is a list of objects with those keys.

For each payee, the coding most of its lines share is its usual coding, and every line coded
another way is listed against it. The same is done for each account's tax code. A listed line is
a reason to look, not a finding: the accountant decides the recode.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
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
        "date": "2 Jun 2026",
        "payee": "POS W/D COUNTDOWN-0901",
        "amount": "-84.20",
        "account": "Office",
        "tax_code": "GST-STANDARD-15",
    },
    {
        "id": "row 3",
        "date": "9 Jun 2026",
        "payee": "POS W/D COUNTDOWN-1544",
        "amount": "-61.75",
        "account": "Office",
        "tax_code": "GST-STANDARD-15",
    },
    {
        "id": "row 4",
        "date": "23 Jun 2026",
        "payee": "POS W/D COUNTDOWN-1210",
        "amount": "-212.40",
        "account": "Entertainment",
        "tax_code": "GST-STANDARD-15",
    },
    {
        "id": "row 5",
        "date": "30 Jun 2026",
        "payee": "ANZ ACCOUNT FEE",
        "amount": "-12.50",
        "account": "Fees",
        "tax_code": "GST-STANDARD-15",
    },
    {
        "id": "row 6",
        "date": "31 May 2026",
        "payee": "ANZ ACCOUNT FEE",
        "amount": "-12.50",
        "account": "Fees",
        "tax_code": "GST-STANDARD-15",
    },
    {
        "id": "row 7",
        "date": "15 Jun 2026",
        "payee": "Westpac loan fee",
        "amount": "-25.00",
        "account": "Fees",
        "tax_code": "GST-EXEMPT-0",
    },
    {
        "id": "row 8",
        "date": "20 Jun 2026",
        "payee": "Bank charges",
        "amount": "-8.00",
        "account": "Fees",
        "tax_code": "GST-EXEMPT-0",
    },
    {
        "id": "row 9",
        "date": "28 Jun 2026",
        "payee": "Merchant fee",
        "amount": "-19.30",
        "account": "Fees",
        "tax_code": "GST-EXEMPT-0",
    },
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


def line_brief(line: dict) -> dict:
    return {
        "id": line.get("id", ""),
        "date": line.get("date", ""),
        "payee": line.get("payee", ""),
        "amount": f"{money(line.get('amount', '0')):,.2f}",
        "now": f"{line.get('account', '')}, {line.get('tax_code', '')}",
    }


def outliers(lines: list[dict], key, coding) -> list[dict]:
    """Groups of lines sharing ``key`` whose ``coding`` is not the one most of the group shares."""
    grouped = defaultdict(list)
    for line in lines:
        grouped[key(line)].append(line)

    found = []
    for name, members in grouped.items():
        counts = Counter(coding(line) for line in members)
        if len(counts) < 2:
            continue
        usual, usual_count = counts.most_common(1)[0]
        if usual_count * 2 <= len(members):
            usual = None  # no coding is shared by most of the lines
        others = [line_brief(line) for line in members if coding(line) != usual]
        found.append(
            {
                "group": name,
                "lines": len(members),
                "usual": usual,
                "coded_otherwise": others,
            }
        )
    found.sort(
        key=lambda g: -sum(abs(money(line["amount"])) for line in g["coded_otherwise"])
    )
    return found


def screen(lines: list[dict]) -> dict:
    return {
        "screened": len(lines),
        "payees": outliers(
            lines,
            key=lambda line: payee_key(line.get("payee", "")),
            coding=lambda line: (
                f"{line.get('account', '')}, {line.get('tax_code', '')}"
            ),
        ),
        "accounts": outliers(
            lines,
            key=lambda line: line.get("account", ""),
            coding=lambda line: line.get("tax_code", ""),
        ),
    }


def lines_read(path: str | None) -> list[dict]:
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

    lines = EXAMPLE if args.example else lines_read(args.path)
    print(json.dumps(screen(lines), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
