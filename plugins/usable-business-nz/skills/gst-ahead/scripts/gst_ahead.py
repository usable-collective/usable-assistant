#!/usr/bin/env python3
"""Where a New Zealand business stands in its GST period: how far through it is, the day the
return and payment are due by Inland Revenue's rule, and how the GST so far compares with last
period's total.

    python3 gst_ahead.py --period-start 2026-10-01 --period-end 2026-11-30
    python3 gst_ahead.py --period-start 2026-10-01 --period-end 2026-11-30 --due 2026-12-28 \\
        --so-far 2330.50 --last 2910.00 --today 2026-10-15
    python3 gst_ahead.py --example

Amounts follow Usable's GST returns: positive is GST to pay, negative is a refund. The script
compares two figures it is given; it never works out GST.

The due date (as at 15 Oct 2026):

- The 28th of the month after the period ends; a period ending 31 March is due 7 May, and one
  ending 30 November is due 15 January. Filing GST, IRD (last updated 23 Jun 2021):
  https://www.ird.govt.nz/gst/filing-and-paying-gst-and-refunds/filing-gst
- A due date on a weekend or public holiday moves to the next working day; a regional
  anniversary day does not move it for an electronic payment. When to pay, IRD (last updated
  1 Apr 2026): https://www.ird.govt.nz/managing-my-tax/make-a-payment/when-to-pay
- National public holidays only: New Year's Day and 2 January, Waitangi Day and Anzac Day
  (Monday when on a weekend), Good Friday, Easter Monday, King's Birthday, Matariki, Labour Day,
  Christmas and Boxing Day. Matariki 2028 to 2030 are from MBIE's published list.

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

MATARIKI = {
    2024: date(2024, 6, 28),
    2025: date(2025, 6, 20),
    2026: date(2026, 7, 10),
    2027: date(2027, 6, 25),
    2028: date(2028, 7, 14),
    2029: date(2029, 7, 6),
    2030: date(2030, 6, 21),
}

EXAMPLE = {
    "period_start": "2026-10-01",
    "period_end": "2026-11-30",
    "due": "2026-12-28",
    "so_far": "2330.50",
    "last": "2910.00",
    "today": "2026-10-15",
}


class InputError(Exception):
    """The input cannot be worked out as given."""


def today_nz() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Pacific/Auckland")).date()
    except Exception:
        return date.today()


def day_parse(value: str | None, field: str) -> date | None:
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise InputError(
            f"{field} must be a date as YYYY-MM-DD, not {value!r}"
        ) from error


def money_parse(value: str | None, field: str) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).replace("$", "").replace(",", ""))
    except InvalidOperation as error:
        raise InputError(f"{field} must be an amount, not {value!r}") from error


def nz_day(day: date) -> str:
    return f"{day.day} {day.strftime('%b')} {day.year}"


def nz_money(value: Decimal) -> str:
    return f"${abs(value):,.2f}"


def gst_words(value: Decimal) -> str:
    if value > 0:
        return f"{nz_money(value)} to pay"
    if value < 0:
        return f"{nz_money(value)} refund"
    return "nothing to pay or refund"


def easter_sunday(year: int) -> date:
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * l) // 433
    month = (h + l - 7 * m + 90) // 25
    return date(year, month, (h + l - 7 * m + 33 * month + 19) % 32)


def nth_monday(year: int, month: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(7 - first.weekday()) % 7 + 7 * (n - 1))


def holidays_national(year: int) -> set[date]:
    days: set[date] = set()
    for pair in (
        (date(year, 1, 1), date(year, 1, 2)),
        (date(year, 12, 25), date(year, 12, 26)),
    ):
        days.update(day for day in pair if day.weekday() < 5)
        for day in (day for day in pair if day.weekday() >= 5):
            moved = day
            while moved.weekday() >= 5 or moved in days:
                moved += timedelta(days=1)
            days.add(moved)
    for fixed in (date(year, 2, 6), date(year, 4, 25)):
        days.add(
            fixed + timedelta(days=(7 - fixed.weekday()) % 7)
            if fixed.weekday() >= 5
            else fixed
        )
    easter = easter_sunday(year)
    days.update({easter - timedelta(days=2), easter + timedelta(days=1)})
    days.update({nth_monday(year, 6, 1), nth_monday(year, 10, 4)})
    if year in MATARIKI:
        days.add(MATARIKI[year])
    return days


def working_day_next(day: date) -> date:
    while day.weekday() >= 5 or day in holidays_national(day.year):
        day += timedelta(days=1)
    return day


def gst_due_rule(period_end: date) -> date:
    if period_end.month == 3:
        return date(period_end.year, 5, 7)
    if period_end.month == 11:
        return date(period_end.year + 1, 1, 15)
    year, month = (
        (period_end.year + 1, 1)
        if period_end.month == 12
        else (period_end.year, period_end.month + 1)
    )
    return date(year, month, 28)


def gst_position(
    period_start: date | None,
    period_end: date,
    today: date,
    due_usable: date | None,
    so_far: Decimal | None,
    last: Decimal | None,
) -> dict:
    rule = gst_due_rule(period_end)
    due = working_day_next(rule)
    result = {
        "period_start": period_start,
        "period_end": period_end,
        "today": today,
        "due_rule": rule,
        "due": due,
        "due_moved": due != rule,
        "due_usable": due_usable,
        "due_agrees": due_usable in (None, rule, due),
        "days_to_due": (due - today).days,
        "ended": today > period_end,
        "so_far": so_far,
        "last": last,
        "change": so_far - last if so_far is not None and last is not None else None,
    }
    if period_start:
        result["day_of_period"] = min(
            max((today - period_start).days + 1, 0),
            (period_end - period_start).days + 1,
        )
        result["days_in_period"] = (period_end - period_start).days + 1
    return result


def report_text(position: dict) -> str:
    lines = []
    end = position["period_end"]
    if position["period_start"]:
        span = f"{nz_day(position['period_start'])} to {nz_day(end)}"
        if position["ended"]:
            lines.append(
                f"Period: {span}, ended {(position['today'] - end).days} days ago"
            )
        else:
            days_left = (end - position["today"]).days
            lines.append(
                f"Period: {span}, day {position['day_of_period']} of {position['days_in_period']} "
                f"({days_left} days to go)"
            )
    due_line = f"Due to Inland Revenue: {nz_day(position['due'])}, {position['days_to_due']} days from today"
    if position["due_moved"]:
        due_line += f" ({nz_day(position['due_rule'])} is not a working day)"
    lines.append(due_line)
    if not position["due_agrees"]:
        lines.append(
            f"Usable shows {nz_day(position['due_usable'])}, which is not IRD's rule for a period ending "
            f"{nz_day(end)}: give {nz_day(position['due'])}."
        )
    if position["so_far"] is not None:
        lines.append(f"So far: {gst_words(position['so_far'])}")
    if position["last"] is not None:
        lines.append(f"Last period's total: {gst_words(position['last'])}")
    change = position["change"]
    if change is not None:
        if change == 0:
            lines.append("So far is the same as last period's whole total.")
        else:
            more_less = "more" if change > 0 else "less"
            lines.append(
                f"So far is {nz_money(change)} {more_less} to pay than last period's whole total."
            )
    return "\n".join(lines)


def report_json(position: dict) -> str:
    return json.dumps(
        {
            key: value.isoformat()
            if isinstance(value, date)
            else f"{value:.2f}"
            if isinstance(value, Decimal)
            else value
            for key, value in position.items()
        },
        indent=2,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A GST period's progress, IRD due date, and GST so far against last period's total."
    )
    parser.add_argument("--period-start", help="first day of the period, YYYY-MM-DD")
    parser.add_argument("--period-end", help="last day of the period, YYYY-MM-DD")
    parser.add_argument(
        "--due",
        help="the due date Usable shows, YYYY-MM-DD, to check against IRD's rule",
    )
    parser.add_argument(
        "--so-far", help="GST so far this period (positive to pay, negative a refund)"
    )
    parser.add_argument(
        "--last", help="last period's GST total (positive to pay, negative a refund)"
    )
    parser.add_argument(
        "--today", help="today as a New Zealand day, YYYY-MM-DD (default: today)"
    )
    parser.add_argument(
        "--json", action="store_true", help="print JSON instead of text"
    )
    parser.add_argument("--example", action="store_true", help="run a built-in example")
    args = parser.parse_args(argv)

    values = (
        dict(EXAMPLE)
        if args.example
        else {
            "period_start": args.period_start,
            "period_end": args.period_end,
            "due": args.due,
            "so_far": args.so_far,
            "last": args.last,
            "today": args.today,
        }
    )
    try:
        period_end = day_parse(values["period_end"], "--period-end")
        if period_end is None:
            raise InputError("--period-end is required")
        period_start = day_parse(values["period_start"], "--period-start")
        if period_start and period_start > period_end:
            raise InputError("--period-start is after --period-end")
        position = gst_position(
            period_start,
            period_end,
            day_parse(values["today"], "--today") or today_nz(),
            day_parse(values["due"], "--due"),
            money_parse(values["so_far"], "--so-far"),
            money_parse(values["last"], "--last"),
        )
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(report_json(position) if args.json else report_text(position))
    return 0


if __name__ == "__main__":
    sys.exit(main())
