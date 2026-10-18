#!/usr/bin/env python3
"""List transaction lines whose posted GST differs from the GST their rate implies, largest first.

    python3 gst_line_check.py lines.csv
    python3 gst_line_check.py < lines.json
    python3 gst_line_check.py --example

Each line needs: id (or the export's row), date, payee, amount (GST inclusive), gst (the GST
posted) and rate (0.15 or 15 for standard-rated, 0 for zero-rated or exempt). A CSV needs those
column headings; JSON is a list of objects with those keys.

The GST a rate implies in a GST-inclusive amount is amount x rate / (1 + rate): 3/23 at 15%,
per https://www.ird.govt.nz/gst/charging-gst (page updated 1 Apr 2026), as at 15 Oct 2026.
The output is a draft for the accountant to check.
"""

import argparse
import csv
import json
import sys
from decimal import ROUND_HALF_UP, Decimal

EXAMPLE = [
    {
        "id": "row 2",
        "date": "3 Jun 2026",
        "payee": "Bunnings",
        "amount": "230.00",
        "gst": "30.00",
        "rate": "15",
    },
    {
        "id": "row 3",
        "date": "9 Jun 2026",
        "payee": "ANZ account fee",
        "amount": "12.50",
        "gst": "1.63",
        "rate": "0",
    },
    {
        "id": "row 4",
        "date": "14 Jun 2026",
        "payee": "Spark",
        "amount": "149.99",
        "gst": "19.56",
        "rate": "15",
    },
    {
        "id": "row 5",
        "date": "21 Jun 2026",
        "payee": "Z Energy",
        "amount": "92.00",
        "gst": "10.00",
        "rate": "15",
    },
]


def money(value) -> Decimal:
    return Decimal(str(value).replace("$", "").replace(",", "").strip() or "0")


def rate_of(value) -> Decimal:
    rate = money(str(value).replace("%", ""))
    return rate / 100 if rate >= 1 else rate


def cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def lines_check(lines: list[dict], tolerance: Decimal) -> dict:
    flagged = []
    for line in lines:
        rate = rate_of(line.get("rate", "0"))
        implied = cents(money(line.get("amount", "0")) * rate / (1 + rate))
        posted = cents(money(line.get("gst", "0")))
        difference = posted - implied
        if abs(difference) > tolerance:
            flagged.append(
                {
                    "id": line.get("id", ""),
                    "date": line.get("date", ""),
                    "payee": line.get("payee", ""),
                    "amount": f"{cents(money(line.get('amount', '0'))):.2f}",
                    "gst_posted": f"{posted:.2f}",
                    "gst_from_rate": f"{implied:.2f}",
                    "difference": f"{difference:.2f}",
                }
            )
    flagged.sort(key=lambda f: -abs(Decimal(f["difference"])))
    total = sum((Decimal(f["difference"]) for f in flagged), Decimal("0"))
    return {
        "checked": len(lines),
        "flagged": len(flagged),
        "difference_total": f"{total:.2f}",
        "lines": flagged,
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
    parser.add_argument(
        "--tolerance",
        default="0.01",
        help="ignore differences up to this, for rounding (default 0.01)",
    )
    parser.add_argument("--example", action="store_true", help="run a worked example")
    args = parser.parse_args()

    lines = EXAMPLE if args.example else lines_read(args.path)
    print(json.dumps(lines_check(lines, money(args.tolerance)), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
