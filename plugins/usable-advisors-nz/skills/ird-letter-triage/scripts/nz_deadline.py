#!/usr/bin/env python3
"""Work out a deadline from an Inland Revenue letter as a New Zealand day.

Adds a period (days, months or working days) to the letter's date of issue, says
whether the result falls on a weekend or a national public holiday, gives the next
working day, and counts the days left from today.

Examples:
    python3 nz_deadline.py --from 2026-10-15 --months 4
    python3 nz_deadline.py --from 2027-02-07            # roll a stated due date
    python3 nz_deadline.py --from 2026-12-01 --working-days 20
    python3 nz_deadline.py --example

National public holidays follow the Holidays Act 2003, with Saturday and Sunday
holidays moved to the Monday (or Tuesday) as that Act sets out, and Matariki from
Schedule 1 of Te Kāhui o Matariki Public Holiday Act 2022 (2022 to 2052).
Regional anniversary days are not included. Sources: references/letter-types.md.
"""

import argparse
import calendar
import json
import sys
from datetime import date, datetime, timedelta

MATARIKI = {
    2022: (6, 24),
    2023: (7, 14),
    2024: (6, 28),
    2025: (6, 20),
    2026: (7, 10),
    2027: (6, 25),
    2028: (7, 14),
    2029: (7, 6),
    2030: (6, 21),
    2031: (7, 11),
    2032: (7, 2),
    2033: (6, 24),
    2034: (7, 7),
    2035: (6, 29),
    2036: (7, 18),
    2037: (7, 10),
    2038: (6, 25),
    2039: (7, 15),
    2040: (7, 6),
    2041: (7, 19),
    2042: (7, 11),
    2043: (7, 3),
    2044: (6, 24),
    2045: (7, 7),
    2046: (6, 29),
    2047: (7, 19),
    2048: (7, 3),
    2049: (6, 25),
    2050: (7, 15),
    2051: (6, 30),
    2052: (6, 21),
}
SATURDAY, SUNDAY = 5, 6


def easter_sunday(year: int) -> date:
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def weekday_nth(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (n - 1))


def holiday_single_observed(day: date) -> date:
    if day.weekday() == SATURDAY:
        return day + timedelta(days=2)
    if day.weekday() == SUNDAY:
        return day + timedelta(days=1)
    return day


def holiday_pair_observed(first: date) -> tuple[date, date]:
    """Observed days for New Year (1 and 2 Jan) or Christmas (25 and 26 Dec)."""
    second = first + timedelta(days=1)
    if first.weekday() == SATURDAY:
        return first + timedelta(days=2), first + timedelta(days=3)
    if first.weekday() == SUNDAY:
        return first + timedelta(days=2), second
    if second.weekday() == SATURDAY:
        return first, second + timedelta(days=2)
    return first, second


def holidays_national(year: int) -> dict[date, str]:
    new_year, new_year_after = holiday_pair_observed(date(year, 1, 1))
    christmas, boxing = holiday_pair_observed(date(year, 12, 25))
    easter = easter_sunday(year)
    days = {
        new_year: "New Year's Day",
        new_year_after: "Day after New Year's Day",
        holiday_single_observed(date(year, 2, 6)): "Waitangi Day",
        easter - timedelta(days=2): "Good Friday",
        easter + timedelta(days=1): "Easter Monday",
        holiday_single_observed(date(year, 4, 25)): "Anzac Day",
        weekday_nth(year, 6, 0, 1): "King's Birthday",
        weekday_nth(year, 10, 0, 4): "Labour Day",
        christmas: "Christmas Day",
        boxing: "Boxing Day",
    }
    if year in MATARIKI:
        days[date(year, *MATARIKI[year])] = "Matariki"
    return days


def day_closed_reason(day: date) -> str | None:
    if day.weekday() == SATURDAY:
        return "Saturday"
    if day.weekday() == SUNDAY:
        return "Sunday"
    return holidays_national(day.year).get(day)


def day_next_working(day: date) -> date:
    while day_closed_reason(day):
        day += timedelta(days=1)
    return day


def date_add_months(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year, month = day.year + month_index // 12, month_index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def date_add_working_days(day: date, count: int) -> date:
    while count > 0:
        day += timedelta(days=1)
        if not day_closed_reason(day):
            count -= 1
    return day


def day_nz(day: date) -> str:
    return f"{day.day} {day.strftime('%b %Y')} ({day.strftime('%a')})"


def today_nz() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Pacific/Auckland")).date()
    except Exception:
        return date.today()


def deadline_work_out(
    start: date,
    today: date,
    days: int | None = None,
    months: int | None = None,
    working_days: int | None = None,
) -> dict:
    notes = []
    if months is not None:
        period_end, period = date_add_months(start, months), f"{months} months"
    elif days is not None:
        period_end, period = start + timedelta(days=days), f"{days} days"
    elif working_days is not None:
        period_end, period = (
            date_add_working_days(start, working_days),
            f"{working_days} working days",
        )
        span_years = range(start.year, period_end.year + 1)
        if any(
            start < date(y, 12, 25) <= period_end
            or start < date(y, 1, 15) <= period_end
            for y in span_years
        ):
            notes.append(
                "The count crosses 25 Dec to 15 Jan. Some tax time limits do not count "
                "these days as working days; check the letter's own wording."
            )
    else:
        period_end, period = start, "none (a stated due date)"

    for year in {start.year, period_end.year}:
        if year not in MATARIKI:
            notes.append(
                f"Matariki for {year} is not in the table, so it was not counted."
            )
    notes.append(
        "Regional anniversary days are not counted. IRD treats an electronic payment "
        "due on an anniversary day as due that day."
    )

    next_working = day_next_working(period_end)
    return {
        "from": day_nz(start),
        "period": period,
        "period_end": day_nz(period_end),
        "period_end_iso": period_end.isoformat(),
        "falls_on": day_closed_reason(period_end),
        "next_working_day": day_nz(next_working),
        "next_working_day_iso": next_working.isoformat(),
        "today": day_nz(today),
        "days_left": (next_working - today).days,
        "notes": notes,
    }


def date_parse(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date in YYYY-MM-DD form")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deadline from an IRD letter as a New Zealand day. Prints JSON."
    )
    parser.add_argument(
        "--from",
        dest="start",
        type=date_parse,
        help="the letter's date of issue, or a stated due date (YYYY-MM-DD)",
    )
    period = parser.add_mutually_exclusive_group()
    period.add_argument("--days", type=int, help="calendar days to add")
    period.add_argument("--months", type=int, help="calendar months to add")
    period.add_argument(
        "--working-days",
        type=int,
        help="working days to add (weekends and national holidays skipped)",
    )
    parser.add_argument(
        "--today",
        type=date_parse,
        help="count days left from this date instead of today in New Zealand",
    )
    parser.add_argument(
        "--example", action="store_true", help="run two worked examples"
    )
    args = parser.parse_args()

    if args.example:
        today = date(2026, 10, 15)
        examples = [
            {
                "case": "Dispute a default assessment dated 15 Oct 2026: 4 months",
                **deadline_work_out(date(2026, 10, 15), today, months=4),
            },
            {
                "case": "Terminal tax due 7 Feb 2027 for a client without an agent",
                **deadline_work_out(date(2027, 2, 7), today),
            },
        ]
        print(json.dumps(examples, indent=2, ensure_ascii=False))
        return 0

    if args.start is None:
        parser.error("--from is required (or use --example)")
    result = deadline_work_out(
        args.start,
        args.today or today_nz(),
        days=args.days,
        months=args.months,
        working_days=args.working_days,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
