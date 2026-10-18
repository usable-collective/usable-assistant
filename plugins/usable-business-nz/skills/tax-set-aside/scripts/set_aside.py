#!/usr/bin/env python3
"""Add up the tax a New Zealand business owes, from balances the owner has pasted, into one amount
to keep aside. For the path without Usable.

    python3 set_aside.py --owe "GST=2910.00" --owe "Income tax=1229.00"
    python3 set_aside.py --owe "GST=2910.00" --owed "Income tax=450.00"
    python3 set_aside.py --example

Each --owe is an amount owed to Inland Revenue, and each --owed an amount Inland Revenue owes the
business, as LABEL=AMOUNT, both written as positive amounts. A refund is listed but never taken
off the amount to keep aside: it is not in the bank until it arrives.

The amounts come from the owner (myIR, or their accounting software). The script only adds them
up; it never works out a tax figure. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation

EXAMPLE_OWE = [
    "GST, returns filed=2910.00",
    "GST, period running now=2330.50",
    "Income tax=1229.00",
]
EXAMPLE_OWED = []


class InputError(Exception):
    """An amount cannot be read as given."""


def nz_money(value: Decimal) -> str:
    return f"${value:,.2f}"


def amount_parse(item: str, flag: str) -> tuple[str, Decimal]:
    label, separator, text = item.rpartition("=")
    if not separator or not label.strip():
        raise InputError(f"{flag} needs LABEL=AMOUNT, not {item!r}")
    try:
        amount = Decimal(text.strip().replace("$", "").replace(",", ""))
    except InvalidOperation as error:
        raise InputError(
            f"{flag} {label.strip()!r}: {text!r} is not an amount"
        ) from error
    if amount < 0:
        raise InputError(
            f"{flag} {label.strip()!r}: write amounts as positive; put money coming back under --owed"
        )
    return label.strip(), amount.quantize(Decimal("0.01"))


def set_aside(owe: list[tuple[str, Decimal]], owed: list[tuple[str, Decimal]]) -> dict:
    return {
        "keep_aside": sum((amount for _, amount in owe), Decimal("0.00")),
        "owe": owe,
        "refunds": sum((amount for _, amount in owed), Decimal("0.00")),
        "owed": owed,
    }


def report_text(result: dict) -> str:
    lines = [f"Keep aside: {nz_money(result['keep_aside'])}"]
    width = max((len(label) for label, _ in result["owe"] + result["owed"]), default=0)
    for label, amount in result["owe"]:
        lines.append(f"  {label.ljust(width)}  {nz_money(amount)} you owe")
    if result["owed"]:
        lines.append(
            f"Coming back from Inland Revenue, not taken off: {nz_money(result['refunds'])}"
        )
        for label, amount in result["owed"]:
            lines.append(f"  {label.ljust(width)}  {nz_money(amount)} you are owed")
    return "\n".join(lines)


def report_json(result: dict) -> str:
    return json.dumps(
        {
            "keep_aside": f"{result['keep_aside']:.2f}",
            "owe": [
                {"label": label, "amount": f"{amount:.2f}"}
                for label, amount in result["owe"]
            ],
            "refunds": f"{result['refunds']:.2f}",
            "owed": [
                {"label": label, "amount": f"{amount:.2f}"}
                for label, amount in result["owed"]
            ],
        },
        indent=2,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Add up pasted tax balances into an amount to keep aside."
    )
    parser.add_argument(
        "--owe", action="append", default=[], help="LABEL=AMOUNT owed to Inland Revenue"
    )
    parser.add_argument(
        "--owed",
        action="append",
        default=[],
        help="LABEL=AMOUNT Inland Revenue owes the business",
    )
    parser.add_argument(
        "--json", action="store_true", help="print JSON instead of text"
    )
    parser.add_argument("--example", action="store_true", help="run a built-in example")
    args = parser.parse_args(argv)

    owe_items, owed_items = (
        (EXAMPLE_OWE, EXAMPLE_OWED) if args.example else (args.owe, args.owed)
    )
    try:
        if not owe_items and not owed_items:
            raise InputError("give at least one --owe or --owed")
        result = set_aside(
            [amount_parse(item, "--owe") for item in owe_items],
            [amount_parse(item, "--owed") for item in owed_items],
        )
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(report_json(result) if args.json else report_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
