#!/usr/bin/env python3
"""Add up tax balances across the businesses in a group.

Input is JSON, from a file named on the command line or from stdin: a list of rows, one per
business, each with a `business` name and any number of amount columns. Every amount column is
summed down into a totals row. With --row-total, the named columns are also summed across each
row into `total`, and those totals summed too. Output is JSON.

    python3 scripts/group_totals.py rows.json
    python3 scripts/group_totals.py --row-total gst,income_tax,payroll,other < rows.json
    python3 scripts/group_totals.py --example

A column missing from a row counts as nil for that row. Text and true/false values are carried
through and never summed. Amounts keep their sign: in Usable, negative is owed to Inland Revenue.
"""

import argparse
import json
import sys
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")

EXAMPLE = [
    {
        "business": "Smith Holdings Ltd",
        "gst": -4210.55,
        "income_tax": -12880.00,
        "payroll": -1960.40,
        "other": 0,
    },
    {
        "business": "Smith Family Trust",
        "gst": 0,
        "income_tax": -3150.25,
        "payroll": 0,
        "other": 0,
    },
    {
        "business": "Smith Contracting Ltd",
        "gst": 615.30,
        "income_tax": 1200.00,
        "payroll": -880.00,
        "other": -45.00,
    },
]


class InputError(Exception):
    """The rows cannot be added up as given; the message says which and why."""


def amount_column(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def cents(value: Decimal) -> float:
    return float(value.quantize(CENT, rounding=ROUND_HALF_UP))


def totals_compute(rows: list, row_total_columns: list[str]) -> dict:
    if (
        not isinstance(rows, list)
        or not rows
        or not all(isinstance(row, dict) for row in rows)
    ):
        raise InputError("the input must be a non-empty list of rows, each an object")

    columns = []
    for row in rows:
        if not row.get("business"):
            raise InputError(f"a row has no `business`: {row}")
        for key, value in row.items():
            if amount_column(value) and key not in columns:
                columns.append(key)

    unknown = [column for column in row_total_columns if column not in columns]
    if unknown:
        raise InputError(f"--row-total names {', '.join(unknown)}, which no row has")

    totals = {column: Decimal("0") for column in columns}
    rows_out = []
    for row in rows:
        row_out = dict(row)
        for column in columns:
            value = row.get(column, 0)
            if not amount_column(value):
                raise InputError(f"{row['business']}: `{column}` is not a number")
            totals[column] += Decimal(str(value))
        if row_total_columns:
            row_out["total"] = cents(
                sum(
                    (Decimal(str(row.get(column, 0))) for column in row_total_columns),
                    Decimal("0"),
                )
            )
        rows_out.append(row_out)

    totals_out = {column: cents(total) for column, total in totals.items()}
    if row_total_columns:
        totals_out["total"] = cents(
            sum((totals[column] for column in row_total_columns), Decimal("0"))
        )
    return {"rows": rows_out, "totals": totals_out, "businesses": len(rows)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Add up tax balances across the businesses in a group."
    )
    parser.add_argument("file", nargs="?", help="JSON file of rows (default: stdin)")
    parser.add_argument(
        "--row-total",
        default="",
        help="comma-separated columns to add across each row into `total`",
    )
    parser.add_argument(
        "--example",
        action="store_true",
        help="run a worked example of three businesses",
    )
    args = parser.parse_args()

    row_total_columns = [
        column.strip() for column in args.row_total.split(",") if column.strip()
    ]
    if args.example:
        rows = EXAMPLE
        row_total_columns = row_total_columns or [
            "gst",
            "income_tax",
            "payroll",
            "other",
        ]
    else:
        source = open(args.file, encoding="utf-8") if args.file else sys.stdin
        with source:
            rows = json.load(source)

    try:
        result = totals_compute(rows, row_total_columns)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
