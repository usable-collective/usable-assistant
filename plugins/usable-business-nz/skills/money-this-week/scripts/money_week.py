#!/usr/bin/env python3
"""Money in and money out of a New Zealand business's bank over the last 7 days, against the 7
days before, from one or more bank exports. For the path without Usable.

    python3 money_week.py export.csv
    python3 money_week.py cheque.csv savings.csv --today 2026-10-15
    python3 money_week.py --example

A CSV needs a date column and either one amount column (money in positive, money out negative)
or separate debit and credit columns. The payee or description column names the largest items.
Dates are read day first (15/10/2026), or as 2026-10-15. "The last 7 days" is today and the six
New Zealand days before it; "the 7 days before" is the week ahead of that.

A move between two of the business's own accounts counts on both sides when both exports are
given. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

DATE_FORMATS = (
    "%d/%m/%Y",
    "%d/%m/%y",
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%d.%m.%Y",
    "%d %b %Y",
    "%d %B %Y",
)
DESCRIPTION_HEADINGS = (
    "payee",
    "other party",
    "description",
    "details",
    "particulars",
    "memo",
    "reference",
)
LARGEST_COUNT = 3

EXAMPLE_TODAY = date(2026, 10, 15)
EXAMPLE_CSV = """Date,Amount,Payee
15/10/2026,-1285.00,INLAND REVENUE GST
14/10/2026,2670.00,J SMITH INV 1042
13/10/2026,-1245.25,TRADE DEPOT
12/10/2026,3450.00,ACME CORP INV 1039
10/10/2026,-1850.00,RENT HIGH ST
08/10/2026,1500.00,B JONES INV 1036
06/10/2026,-2950.00,WAGES
05/10/2026,-2000.00,TRADE DEPOT
03/10/2026,2400.00,ACME CORP INV 1031
01/10/2026,-999.00,OLDER THAN 14 DAYS
,12.00,NO DATE ON THIS ROW
"""


class InputError(Exception):
    """An export cannot be read as given."""


def today_nz() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Pacific/Auckland")).date()
    except Exception:
        return date.today()


def day_parse(text: str) -> date | None:
    text = (text or "").strip()
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue
    return None


def money_parse(text: str) -> Decimal | None:
    text = (text or "").strip().replace("$", "").replace(",", "").replace(" ", "")
    if not text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    try:
        value = Decimal(text.strip("()"))
    except InvalidOperation:
        return None
    return -value if negative else value


def nz_day(day: date) -> str:
    return f"{day.day} {day.strftime('%b')} {day.year}"


def nz_money(value: Decimal) -> str:
    return f"${abs(value):,.2f}"


def heading_find(
    headings: list[str], wanted: tuple[str, ...], exclude: tuple[str, ...] = ()
) -> str | None:
    lowered = {heading: heading.strip().lower() for heading in headings}
    for word in wanted:
        for heading, low in lowered.items():
            if low == word:
                return heading
    for word in wanted:
        for heading, low in lowered.items():
            if word in low and not any(skip in low for skip in exclude):
                return heading
    return None


def rows_read(text: str, source: str) -> tuple[list[dict], int]:
    """``(rows, skipped)``: each row is ``{day, amount, desc, source}``, money in positive."""
    reader = csv.DictReader(io.StringIO(text))
    headings = reader.fieldnames or []
    date_heading = heading_find(headings, ("date", "transaction date"), ("processed",))
    amount_heading = heading_find(headings, ("amount",), ("foreign", "balance"))
    debit_heading = heading_find(headings, ("debit", "withdrawal"))
    credit_heading = heading_find(headings, ("credit", "deposit"))
    desc_heading = heading_find(headings, DESCRIPTION_HEADINGS)
    if not date_heading or not (amount_heading or (debit_heading and credit_heading)):
        raise InputError(
            f"{source}: needs a date column and an amount column (or debit and credit columns); "
            f"found {', '.join(headings) or 'no headings'}"
        )

    rows, skipped = [], 0
    for record in reader:
        day = day_parse(record.get(date_heading, ""))
        if amount_heading:
            amount = money_parse(record.get(amount_heading, ""))
        else:
            credit = money_parse(record.get(credit_heading, "")) or Decimal("0")
            debit = money_parse(record.get(debit_heading, "")) or Decimal("0")
            amount = abs(credit) - abs(debit) if (credit or debit) else None
        if day is None or amount is None:
            skipped += 1
            continue
        rows.append(
            {
                "day": day,
                "amount": amount,
                "desc": (record.get(desc_heading, "") or "").strip()
                if desc_heading
                else "",
                "source": source,
            }
        )
    return rows, skipped


def week_sum(rows: list[dict], first: date, last: date) -> dict:
    inside = [row for row in rows if first <= row["day"] <= last]
    money_in = sum((row["amount"] for row in inside if row["amount"] > 0), Decimal("0"))
    money_out = -sum(
        (row["amount"] for row in inside if row["amount"] < 0), Decimal("0")
    )
    return {
        "from": first,
        "to": last,
        "in": money_in,
        "out": money_out,
        "net": money_in - money_out,
        "count": len(inside),
        "rows": inside,
    }


def weeks_compare(rows: list[dict], today: date) -> dict:
    week = week_sum(rows, today - timedelta(days=6), today)
    before = week_sum(rows, today - timedelta(days=13), today - timedelta(days=7))
    largest = sorted(week["rows"], key=lambda row: -abs(row["amount"]))[:LARGEST_COUNT]
    days = [row["day"] for row in rows]
    return {
        "today": today,
        "week": week,
        "week_before": before,
        "in_change": week["in"] - before["in"],
        "out_change": week["out"] - before["out"],
        "largest": largest,
        "export_from": min(days) if days else None,
        "export_to": max(days) if days else None,
    }


def net_words(net: Decimal) -> str:
    if net > 0:
        return f"{nz_money(net)} more in than out"
    if net < 0:
        return f"{nz_money(net)} more out than in"
    return "as much in as out"


def change_words(label: str, change: Decimal) -> str:
    if change > 0:
        return f"{label} up {nz_money(change)}"
    if change < 0:
        return f"{label} down {nz_money(change)}"
    return f"{label} the same"


def report_text(result: dict, skipped: int) -> str:
    lines = []
    for label, key in (("Last 7 days", "week"), ("7 days before", "week_before")):
        week = result[key]
        lines.append(
            f"{label} ({nz_day(week['from'])} to {nz_day(week['to'])}): {nz_money(week['in'])} in, "
            f"{nz_money(week['out'])} out, {net_words(week['net'])} ({week['count']} {'item' if week['count'] == 1 else 'items'})"
        )
    lines.append(
        "Against the 7 days before: "
        f"{change_words('money in', result['in_change'])}, {change_words('money out', result['out_change'])}"
    )
    if result["largest"]:
        lines.append("Largest in the last 7 days:")
        for row in result["largest"]:
            direction = "in" if row["amount"] > 0 else "out"
            lines.append(
                f"  {nz_day(row['day'])}  {row['desc'] or '(no description)'}  {nz_money(row['amount'])} {direction}"
            )
    if result["export_to"] and result["export_to"] < result["today"]:
        lines.append(
            f"The export ends on {nz_day(result['export_to'])}; anything after that is not counted."
        )
    if result["export_from"] and result["export_from"] > result["week_before"]["from"]:
        lines.append(
            f"The export starts on {nz_day(result['export_from'])}, so the 7 days before are not complete."
        )
    if skipped:
        lines.append(f"Rows skipped (no date or amount): {skipped}")
    return "\n".join(lines)


def week_json(week: dict) -> dict:
    return {
        "from": week["from"].isoformat(),
        "to": week["to"].isoformat(),
        "in": f"{week['in']:.2f}",
        "out": f"{week['out']:.2f}",
        "net": f"{week['net']:.2f}",
        "count": week["count"],
    }


def report_json(result: dict, skipped: int) -> str:
    return json.dumps(
        {
            "week": week_json(result["week"]),
            "week_before": week_json(result["week_before"]),
            "in_change": f"{result['in_change']:.2f}",
            "out_change": f"{result['out_change']:.2f}",
            "largest": [
                {
                    "day": row["day"].isoformat(),
                    "desc": row["desc"],
                    "amount": f"{row['amount']:.2f}",
                }
                for row in result["largest"]
            ],
            "export_to": result["export_to"].isoformat()
            if result["export_to"]
            else None,
            "skipped": skipped,
        },
        indent=2,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Money in and out over the last 7 days against the 7 before, from bank export CSVs."
    )
    parser.add_argument(
        "exports",
        nargs="*",
        help="bank export CSV files; reads stdin when none are given",
    )
    parser.add_argument(
        "--today",
        help="the New Zealand day to count back from, as YYYY-MM-DD (default: today)",
    )
    parser.add_argument(
        "--json", action="store_true", help="print JSON instead of text"
    )
    parser.add_argument(
        "--example", action="store_true", help="run on a built-in example export"
    )
    args = parser.parse_args(argv)

    try:
        if args.example:
            sources, today = [("example", EXAMPLE_CSV)], EXAMPLE_TODAY
        else:
            sources = (
                [
                    (path, open(path, encoding="utf-8-sig").read())
                    for path in args.exports
                ]
                if args.exports
                else [("stdin", sys.stdin.read())]
            )
            today = day_parse(args.today) if args.today else today_nz()
            if today is None:
                raise InputError(
                    f"--today must be a date as YYYY-MM-DD, not {args.today!r}"
                )

        rows, skipped = [], 0
        for source, text in sources:
            source_rows, source_skipped = rows_read(text, source)
            rows += source_rows
            skipped += source_skipped
    except (InputError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    result = weeks_compare(rows, today)
    print(report_json(result, skipped) if args.json else report_text(result, skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
