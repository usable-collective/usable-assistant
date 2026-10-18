#!/usr/bin/env python3
"""Compare New Zealand provisional tax options for one client and one income year, as a draft for an accountant.

Options compared: the standard method (105% of last year's residual income tax, or 110% of the year
before while last year's return is not filed under an extension of time), the estimation method,
the GST ratio method and AIM. For each: eligibility, the instalment dates for the client's balance
date (Income Tax Act 2007 schedule 3), the amounts, the terminal tax date, and the use-of-money
interest that would arise for a range of actual results.

Every rate, threshold and date comes from references/provisional-tax-rules.md, which names its
IRD or legislation source. Standard library only. Input is JSON on stdin or --input FILE.

    python3 scripts/provisional_tax.py --example
    python3 scripts/provisional_tax.py --input client.json --json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

RULES_AS_AT = "15 Oct 2026"

PROVISIONAL_THRESHOLD = Decimal("5000")
SAFE_HARBOUR = Decimal("60000")
RATIO_RIT_MAX = Decimal("150000")
UPLIFT_LAST_YEAR = Decimal("1.05")
UPLIFT_TWO_YEARS = Decimal("1.10")
INTEREST_DE_MINIMIS = Decimal("100")

# (first day, rate charged on underpayments, rate paid on overpayments), percent a year.
UOMI_RATES = [
    (date(2022, 8, 30), "7.96", "1.22"),
    (date(2023, 1, 17), "9.21", "2.31"),
    (date(2023, 5, 9), "10.39", "3.53"),
    (date(2023, 8, 29), "10.91", "4.67"),
    (date(2025, 1, 16), "10.88", "4.30"),
    (date(2025, 5, 8), "9.89", "3.27"),
    (date(2026, 1, 16), "8.97", "2.25"),
]

# Schedule 3, part A: column -> month of the income year. Each date is the 28th of that month,
# except that a December date is 15 January and an April date is 7 May.
COLUMNS = {
    "A": 3,
    "A1": 4,
    "B": 5,
    "B1": 6,
    "C": 7,
    "C1": 8,
    "D": 9,
    "D1": 10,
    "E": 11,
    "E1": 12,
    "F": 13,
    "F1": 14,
}

MATARIKI = {
    2024: date(2024, 6, 28),
    2025: date(2025, 6, 20),
    2026: date(2026, 7, 10),
    2027: date(2027, 6, 25),
    2028: date(2028, 7, 14),
    2029: date(2029, 7, 6),
    2030: date(2030, 6, 21),
}

OPTIONS = ("standard", "estimation", "ratio", "aim")
GST_FREQUENCIES = {"monthly", "two_monthly", "six_monthly"}
CENT = Decimal("0.01")


class InputError(Exception):
    """The input cannot be worked out as given."""


def dec(value, field: str) -> Decimal:
    if value is None or isinstance(value, bool):
        raise InputError(f"{field} must be a number")
    try:
        return Decimal(str(value))
    except Exception as error:
        raise InputError(f"{field} must be a number, not {value!r}") from error


def dec_or_none(value, field: str) -> Decimal | None:
    return None if value is None else dec(value, field)


def parse_date(value, field: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise InputError(
            f"{field} must be a date as YYYY-MM-DD, not {value!r}"
        ) from error


def date_or_none(value, field: str) -> date | None:
    return None if value in (None, "") else parse_date(value, field)


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_HALF_UP)


def dollars_down(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), ROUND_DOWN)


def nz_day(day: date) -> str:
    return f"{day.day} {day.strftime('%b')} {day.year}"


def nz_money(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def month_add(year: int, month: int, months: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + months
    return index // 12, index % 12 + 1


def instalment_day(year: int, month: int) -> date:
    if month == 12:
        return date(year + 1, 1, 15)
    if month == 4:
        return date(year, 5, 7)
    return date(year, month, 28)


def column_date(year_start: date, column: str) -> date:
    year, month = month_add(year_start.year, year_start.month, COLUMNS[column] - 1)
    return instalment_day(year, month)


def gst_due_for_period_ending(year: int, month: int) -> date:
    return instalment_day(*month_add(year, month, 1))


def terminal_tax_date(balance_date: date, extension: bool) -> date:
    """Schedule 3 part A, columns G and H, read with section RA 13 of the Income Tax Act 2007."""
    month_g = (
        balance_date.month + 11
        if balance_date.month >= 10 or balance_date.month <= 3
        else 2
    )
    month_g = (month_g - 1) % 12 + 1
    year, month = balance_date.year, balance_date.month
    while True:
        year, month = month_add(year, month, 1)
        if month == month_g:
            break
    if extension:
        year, month = month_add(year, month, 2)
    return date(year, month, 15 if month == 1 else 7)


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
    """National public holidays (Holidays Act 2003 and the Matariki Act 2022); no regional days."""
    days: set[date] = set()
    for pair in (
        (date(year, 1, 1), date(year, 1, 2)),
        (date(year, 12, 25), date(year, 12, 26)),
    ):
        weekend = [day for day in pair if day.weekday() >= 5]
        days.update(day for day in pair if day.weekday() < 5)
        for day in weekend:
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


def working_day_note(day: date) -> str:
    moved = working_day_next(day)
    if moved == day:
        return ""
    reason = day.strftime("%A") if day.weekday() >= 5 else "public holiday"
    return f"{reason}; {nz_day(moved)} counts as on time"


def uomi_rates_on(day: date) -> tuple[Decimal, Decimal]:
    chosen = UOMI_RATES[0]
    for row in UOMI_RATES:
        if day >= row[0]:
            chosen = row
    return Decimal(chosen[1]) / 100, Decimal(chosen[2]) / 100


class Client:
    """The validated input, with the income year's dates worked out."""

    def __init__(self, data: dict) -> None:
        self.name = data.get("client", "")
        self.entity = data.get("entity", "company")
        self.balance_date = parse_date(data.get("balance_date", ""), "balance_date")
        if (self.balance_date + timedelta(days=1)).day != 1:
            raise InputError("balance_date must be the last day of a month")
        start_year, start_month = month_add(
            self.balance_date.year, self.balance_date.month, -11
        )
        self.year_start = date(start_year, start_month, 1)
        self.as_at = date_or_none(data.get("as_at"), "as_at") or today_nz()
        self.extension = bool(data.get("extension_of_time", False))
        self.terminal = terminal_tax_date(self.balance_date, self.extension)

        self.rit_last = dec_or_none(data.get("rit_last_year"), "rit_last_year")
        self.rit_last_expected = dec_or_none(
            data.get("rit_last_year_expected"), "rit_last_year_expected"
        )
        self.rit_two = dec_or_none(data.get("rit_two_years_ago"), "rit_two_years_ago")
        self.filed = date_or_none(
            data.get("last_year_return_filed"), "last_year_return_filed"
        )
        self.filing_expected = date_or_none(
            data.get("last_year_return_expected_filing"),
            "last_year_return_expected_filing",
        )
        self.expected_rit = dec(data.get("expected_rit"), "expected_rit")
        scenarios = data.get("rit_scenarios")
        if scenarios:
            values = sorted(
                {dec(value, "rit_scenarios") for value in scenarios}
                | {self.expected_rit}
            )
            self.scenarios = [
                ("expected" if value == self.expected_rit else "scenario", value)
                for value in values
            ]
        else:
            self.scenarios = [
                ("20% lower", dollars_down(self.expected_rit * Decimal("0.8"))),
                ("expected", self.expected_rit),
                ("20% higher", dollars_down(self.expected_rit * Decimal("1.2"))),
            ]

        self.current_method = data.get("current_method", "standard")
        if self.current_method not in OPTIONS:
            raise InputError(f"current_method must be one of {list(OPTIONS)}")
        self.payments = sorted(
            (
                parse_date(p.get("date", ""), "payments_made.date"),
                dec(p.get("amount"), "payments_made.amount"),
            )
            for p in data.get("payments_made", []) or []
        )
        self.payments_given = "payments_made" in data

        gst = data.get("gst", {}) or {}
        self.gst_registered = bool(gst.get("registered", False))
        self.gst_frequency = (
            gst.get("frequency", "two_monthly") if self.gst_registered else None
        )
        if self.gst_registered and self.gst_frequency not in GST_FREQUENCIES:
            raise InputError(f"gst.frequency must be one of {sorted(GST_FREQUENCIES)}")
        self.gst_whole_prior_year = gst.get("registered_whole_prior_year")
        self.gst_cycle = gst.get("two_monthly_cycle", "A")
        self.ratio = data.get("ratio", {}) or {}
        self.aim = data.get("aim", {}) or {}

    def base_rit_last(self) -> tuple[Decimal | None, str]:
        if self.rit_last is not None:
            return self.rit_last, "last year's RIT"
        if self.rit_last_expected is not None:
            return self.rit_last_expected, "last year's expected RIT (return not filed)"
        return None, ""

    def filing_date(self) -> date | None:
        return self.filed or self.filing_expected


def today_nz() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Pacific/Auckland")).date()
    except Exception:
        return date.today()


def schedule_columns(client: Client, option: str) -> list[tuple[str, date]]:
    if option in ("standard", "estimation"):
        columns = (
            ["C", "F"] if client.gst_frequency == "six_monthly" else ["B", "D", "F"]
        )
        return [(column, column_date(client.year_start, column)) for column in columns]
    if option == "ratio":
        return [
            (column, column_date(client.year_start, column))
            for column in ("A", "B", "C", "D", "E", "F")
        ]
    if client.gst_frequency == "monthly":
        rows = []
        for index in range(12):
            year, month = month_add(
                client.year_start.year, client.year_start.month, index
            )
            rows.append((f"M{index + 1}", gst_due_for_period_ending(year, month)))
        return rows
    columns = (
        ("A1", "B1", "C1", "D1", "E1", "F1")
        if client.gst_cycle == "A1"
        else ("A", "B", "C", "D", "E", "F")
    )
    return [(column, column_date(client.year_start, column)) for column in columns]


def paid_before(payments: list[tuple[date, Decimal]], day: date) -> Decimal:
    return sum((amount for paid_on, amount in payments if paid_on < day), Decimal("0"))


def instalments_from_targets(
    client: Client, rows: list[dict], payments: list[tuple[date, Decimal]]
) -> list[dict]:
    """Turn each instalment's cumulative target into an amount to pay, after what has been paid."""
    paid_so_far = paid_before(payments, client.as_at)
    scheduled = Decimal("0")
    for row in rows:
        row["past"] = row["date"] < client.as_at
        if row["past"]:
            row["to_pay"] = None
            continue
        row["to_pay"] = max(
            Decimal("0"), row["cumulative_target"] - paid_so_far - scheduled
        )
        scheduled += row["to_pay"]
    return rows


def standard_rows(client: Client, checks: list[str]) -> tuple[list[dict], list[str]]:
    notes: list[str] = []
    columns = schedule_columns(client, "standard")
    rit_last, rit_last_label = client.base_rit_last()
    filing = client.filing_date()

    if (
        client.extension
        and client.rit_two is not None
        and client.rit_two <= PROVISIONAL_THRESHOLD
    ):
        first_date = columns[0][1]
        if filing is None or filing > working_day_next(first_date):
            if client.gst_frequency == "six_monthly":
                columns = [c for c in columns if c[0] == "F"]
            else:
                second = column_date(client.year_start, "D")
                columns = (
                    [c for c in columns if c[0] in ("D", "F")]
                    if filing and filing <= working_day_next(second)
                    else [c for c in columns if c[0] == "F"]
                )
            notes.append(
                "RIT two years ago was $5,000 or less and last year's return is not filed by the first "
                f"instalment, so only {len(columns)} instalment(s) are due (sections RC 13 and RC 14)."
            )

    count = len(columns)
    rows, liabilities = [], Decimal("0")
    for number, (column, day) in enumerate(columns, start=1):
        filed_by = filing is not None and filing <= working_day_next(day)
        if client.extension and not filed_by and column != "F":
            if client.rit_two is None:
                raise InputError(
                    "rit_two_years_ago is needed: last year's return is not filed by an instalment date"
                )
            base = dollars_down(client.rit_two * UPLIFT_TWO_YEARS)
            basis = f"110% of RIT two years ago ({nz_money(client.rit_two)})"
        else:
            if rit_last is None:
                raise InputError(
                    "rit_last_year (or rit_last_year_expected) is needed for the standard method"
                )
            base = dollars_down(rit_last * UPLIFT_LAST_YEAR)
            basis = f"105% of {rit_last_label} ({nz_money(rit_last)})"
        target = dollars_down(base * number / count)
        amount = max(Decimal("0"), target - liabilities)
        liabilities += amount
        rows.append(
            {
                "number": number,
                "column": column,
                "date": day,
                "amount": amount,
                "cumulative_target": liabilities,
                "basis": basis,
                "base": base,
            }
        )
    if client.extension and filing is None:
        checks.append(
            "Last year's return has no filing date, so the standard method assumed it is not filed by "
            "any instalment date; give last_year_return_expected_filing to refine this."
        )
    return rows, notes


def estimation_rows(client: Client) -> list[dict]:
    columns = schedule_columns(client, "estimation")
    count, rows, liabilities = len(columns), [], Decimal("0")
    for number, (column, day) in enumerate(columns, start=1):
        target = dollars_down(client.expected_rit * number / count)
        amount = max(Decimal("0"), target - liabilities)
        liabilities += amount
        rows.append(
            {
                "number": number,
                "column": column,
                "date": day,
                "amount": amount,
                "cumulative_target": liabilities,
                "basis": f"estimate {nz_money(client.expected_rit)} × {number}/{count}",
            }
        )
    return rows


def ratio_percent(client: Client) -> tuple[Decimal | None, str, Decimal | None]:
    given = client.ratio.get("ratio_percent")
    if given is not None:
        return dec(given, "ratio.ratio_percent"), "ratio given by IRD", None
    filed_before_start = client.filed is not None and client.filed < client.year_start
    if (
        client.rit_last is not None
        and filed_before_start
        and client.ratio.get("taxable_supplies_last_year")
    ):
        rit, supplies, label = (
            client.rit_last,
            dec(
                client.ratio["taxable_supplies_last_year"],
                "ratio.taxable_supplies_last_year",
            ),
            "last year",
        )
    elif client.rit_two is not None and client.ratio.get(
        "taxable_supplies_two_years_ago"
    ):
        rit, supplies, label = (
            client.rit_two,
            dec(
                client.ratio["taxable_supplies_two_years_ago"],
                "ratio.taxable_supplies_two_years_ago",
            ),
            "two years ago",
        )
    else:
        return None, "", None
    if supplies <= 0:
        return None, "", None
    percent = (rit / supplies * 100).quantize(Decimal("0.1"), ROUND_DOWN)
    return (
        percent,
        f"RIT {nz_money(rit)} ÷ taxable supplies {nz_money(supplies)} ({label}), rounded down",
        rit,
    )


def ratio_rows(client: Client) -> tuple[list[dict], list[str], list[str]]:
    reasons, notes = [], []
    percent, how, base_rit = ratio_percent(client)
    if not client.gst_registered or client.gst_frequency == "six_monthly":
        reasons.append("needs GST registration with monthly or 2-monthly returns")
    if client.gst_whole_prior_year is False:
        reasons.append("needs GST registration for the whole of the previous tax year")
    elif client.gst_whole_prior_year is None:
        notes.append(
            "Confirm the client was GST registered for the whole of the previous tax year."
        )
    if client.entity == "partnership":
        reasons.append("not available to a partnership")
    check_rit = (
        base_rit if base_rit is not None else (client.rit_last or client.rit_two)
    )
    if check_rit is not None and not (
        PROVISIONAL_THRESHOLD < check_rit <= RATIO_RIT_MAX
    ):
        reasons.append(
            f"needs last year's RIT over $5,000 and up to $150,000 (it is {nz_money(check_rit)})"
        )
    if percent is None:
        reasons.append(
            "no ratio: give ratio.ratio_percent, or taxable supplies for the base year"
        )
    elif not (Decimal("0") < percent < Decimal("100")):
        reasons.append(f"the ratio {percent}% must be between 0% and 100%")
    if not client.ratio.get("elected") and client.as_at >= client.year_start:
        reasons.append(
            f"must be elected before the year starts ({nz_day(client.year_start)}); "
            f"the next chance is by {nz_day(client.balance_date)} for the following year"
        )
    if percent is None:
        return [], reasons, notes

    columns = schedule_columns(client, "ratio")
    supplies = client.ratio.get("expected_supplies_by_period")
    if supplies:
        if len(supplies) != 6:
            raise InputError(
                "ratio.expected_supplies_by_period needs 6 two-monthly figures"
            )
        periods = [
            dec(value, "ratio.expected_supplies_by_period") for value in supplies
        ]
    elif client.ratio.get("expected_taxable_supplies") is not None:
        periods = [
            dec(
                client.ratio["expected_taxable_supplies"],
                "ratio.expected_taxable_supplies",
            )
            / 6
        ] * 6
        notes.append(
            "Expected taxable supplies were spread evenly over the 6 GST periods."
        )
    else:
        notes.append(
            "No expected taxable supplies given, so ratio instalments cannot be shown."
        )
        return [], reasons, notes
    rows, cumulative = [], Decimal("0")
    for number, ((column, day), period_supplies) in enumerate(
        zip(columns, periods), start=1
    ):
        amount = (period_supplies * percent / 100).quantize(CENT, ROUND_DOWN)
        cumulative += amount
        rows.append(
            {
                "number": number,
                "column": column,
                "date": day,
                "amount": amount,
                "cumulative_target": cumulative,
                "basis": f"{percent}% × supplies {nz_money(money(period_supplies))}",
            }
        )
    notes.insert(0, f"Ratio {percent}%: {how}.")
    return rows, reasons, notes


def aim_rows(client: Client) -> tuple[list[dict], list[str], list[str]]:
    reasons, notes = [], []
    if client.aim.get("gross_income_under_5m") is False:
        reasons.append(
            "needs annual gross income of $5,000,000 or less (or IRD approval to continue)"
        )
    if client.aim.get("software") is False:
        reasons.append(
            "needs AIM-capable accounting software from an approved provider"
        )
    columns = schedule_columns(client, "aim")
    shares = client.aim.get("profit_share_by_period")
    if shares:
        if len(shares) != len(columns):
            raise InputError(
                f"aim.profit_share_by_period needs {len(columns)} figures for this GST frequency"
            )
        weights = [dec(value, "aim.profit_share_by_period") for value in shares]
    else:
        weights = [Decimal("1")] * len(columns)
        notes.append(
            "Profit was spread evenly over the periods; AIM software works the real amounts from each "
            "period's actual profit."
        )
    total_weight = sum(weights) or Decimal("1")
    rows, cumulative = [], Decimal("0")
    for number, ((column, day), weight) in enumerate(zip(columns, weights), start=1):
        target = dollars_down(
            client.expected_rit * (sum(weights[:number]) / total_weight)
        )
        amount = max(Decimal("0"), target - cumulative)
        cumulative += amount
        rows.append(
            {
                "number": number,
                "column": column,
                "date": day,
                "amount": amount,
                "cumulative_target": cumulative,
                "basis": "share of expected RIT for the period (indicative)",
            }
        )
    return rows, reasons, notes


def switch_rule(client: Client, option: str, rows: list[dict]) -> str:
    """Why an option is not open this year, or '' if it is."""
    if option == client.current_method or not rows:
        return ""
    first, final = rows[0]["date"], rows[-1]["date"]
    started = client.as_at >= client.year_start
    if option == "ratio":
        return ""
    if client.current_method == "aim" and started:
        return "the client is on AIM, which cannot be left during the year"
    if option == "standard":
        if client.current_method in ("estimation", "ratio") and client.as_at > first:
            return f"cannot move from {client.current_method} to standard after the first instalment"
        return ""
    if option == "estimation":
        return "" if client.as_at <= final else "the final instalment date has passed"
    if option == "aim":
        if client.current_method == "estimation" and client.as_at > first:
            return "from the estimation method, AIM must start by the first AIM instalment date"
        if client.as_at > final:
            return "the final instalment date has passed"
    return ""


def interest_for(
    client: Client,
    option: str,
    rows: list[dict],
    payments: list[tuple[date, Decimal]],
    actual: Decimal,
    rit_last_base: Decimal | None,
) -> dict:
    """Use-of-money interest from the first instalment to the terminal tax date, if `actual` is the year's RIT."""
    if not rows:
        return {"debit": Decimal("0"), "credit": Decimal("0"), "note": "no instalments"}
    if option in ("ratio", "aim"):
        note = (
            "none while instalments are paid as the ratio sets them; interest only on tax unpaid after the "
            "terminal tax date"
            if option == "ratio"
            else "none while instalments are paid as the AIM software calculates; no interest is paid on overpayments"
        )
        return {"debit": Decimal("0"), "credit": Decimal("0"), "note": note}
    if option == "standard" and actual < SAFE_HARBOUR:
        return {
            "debit": Decimal("0"),
            "credit": Decimal("0"),
            "note": "none before the terminal tax date (safe harbour: RIT under $60,000)",
        }

    count = len(rows)
    dates = [row["date"] for row in rows]
    if option == "standard":
        targets = []
        for row in rows:
            due = row["cumulative_target"]
            if rit_last_base is not None:
                due = min(
                    due,
                    dollars_down(
                        dollars_down(rit_last_base * UPLIFT_LAST_YEAR)
                        * row["number"]
                        / count
                    ),
                )
            targets.append(min(due, actual * row["number"] / count))
    else:
        targets = [actual * row["number"] / count for row in rows]

    debit = credit = Decimal("0")
    day = dates[0] + timedelta(days=1)
    while day <= client.terminal:
        passed = [index for index, due_day in enumerate(dates) if due_day < day]
        index = passed[-1]
        required = actual if index == count - 1 else targets[index]
        base = required - paid_before(payments, day)
        if abs(base) > INTEREST_DE_MINIMIS:
            charged, paid = uomi_rates_on(day)
            if base > 0:
                debit += base * charged / 365
            elif option == "estimation" or index == count - 1:
                credit += -base * paid / 365
        day += timedelta(days=1)
    return {"debit": money(debit), "credit": money(credit), "note": ""}


def option_result(
    client: Client,
    option: str,
    checks: list[str],
    actual_payments: list[tuple[date, Decimal]],
) -> dict:
    reasons: list[str] = []
    notes: list[str] = []
    if option == "standard":
        rows, notes = standard_rows(client, checks)
        rit_last, _ = client.base_rit_last()
        if rit_last is not None and rit_last <= PROVISIONAL_THRESHOLD:
            reasons.append(
                "last year's RIT was $5,000 or less, so provisional tax is not compulsory, though "
                "voluntary payments are possible"
            )
    elif option == "estimation":
        rows = estimation_rows(client)
    elif option == "ratio":
        rows, reasons, notes = ratio_rows(client)
    else:
        rows, reasons, notes = aim_rows(client)

    rule = switch_rule(client, option, rows)
    if rule:
        reasons.append(rule)
    rows = instalments_from_targets(client, rows, actual_payments)
    future = [
        (row["date"], row["to_pay"])
        for row in rows
        if not row["past"] and row["to_pay"]
    ]
    projected = actual_payments + future
    total = sum((amount for _, amount in projected), Decimal("0"))
    rit_last, _ = client.base_rit_last()
    scenarios = []
    for label, actual in client.scenarios:
        interest = interest_for(client, option, rows, projected, actual, rit_last)
        scenarios.append(
            {
                "label": label,
                "rit": actual,
                "terminal_balance": actual - total,
                **interest,
            }
        )
    return {
        "option": option,
        "available": not reasons,
        "reasons": reasons,
        "notes": notes,
        "instalments": rows,
        "total_paid_in_year": total,
        "scenarios": scenarios,
    }


def considerations(client: Client, results: dict) -> list[str]:
    points = []
    charged, paid = uomi_rates_on(client.as_at)
    points.append(
        f"Interest is charged at {charged * 100:.2f}% on underpaid tax and paid at {paid * 100:.2f}% on "
        "overpaid tax, so paying too little costs far more than paying too much."
    )
    expected = client.expected_rit
    standard = results.get("standard")
    if expected < SAFE_HARBOUR:
        points.append(
            f"Expected RIT {nz_money(expected)} is under the $60,000 safe harbour: on the standard method "
            f"there is no interest before {nz_day(client.terminal)}, whatever the instalments were, "
            "as long as the year's RIT stays under $60,000."
        )
    else:
        points.append(
            f"Expected RIT {nz_money(expected)} is $60,000 or more, so the safe harbour does not apply: "
            "on the standard method interest runs from the day after the final instalment on any shortfall."
        )
    if standard and standard["instalments"]:
        difference = expected - standard["total_paid_in_year"]
        if difference > 0 and expected >= SAFE_HARBOUR:
            final = standard["instalments"][-1]
            top_up = expected - (
                standard["total_paid_in_year"] - (final["to_pay"] or Decimal("0"))
            )
            points.append(
                f"The standard method pays {nz_money(difference)} less than expected RIT. A standard-method "
                f"client expecting RIT of $60,000 or more may pay the final instalment as expected RIT less "
                f"tax already paid (section RC 10(5)): about {nz_money(top_up)} on {nz_day(final['date'])}."
            )
        elif difference < 0:
            points.append(
                f"The standard method pays {nz_money(-difference)} more than expected RIT during the year."
            )
    for option in ("ratio", "aim"):
        result = results.get(option)
        if result and result["available"]:
            points.append(
                f"{'GST ratio' if option == 'ratio' else 'AIM'} is open to this client: no interest while "
                f"instalments are paid as calculated, and payments follow the business's "
                f"{'GST turnover' if option == 'ratio' else 'actual profit'}."
            )
    points.append(
        "Tax pooling can settle shortfalls at a lower cost than IRD's interest; it is a separate decision."
    )
    return points


def calculate(data: dict) -> dict:
    client = Client(data)
    checks: list[str] = []
    standard_preview, _ = (
        standard_rows(client, []) if client.current_method == "standard" else ([], [])
    )

    actual_payments = list(client.payments)
    if not client.payments_given:
        if client.current_method == "standard":
            actual_payments = [
                (row["date"], row["amount"])
                for row in standard_preview
                if row["date"] < client.as_at and row["amount"]
            ]
            if actual_payments:
                checks.append(
                    "No payments were given, so instalments already due were assumed paid in full on time."
                )
        elif any(
            day < client.as_at
            for _, day in schedule_columns(client, client.current_method)
        ):
            checks.append(
                "No payments were given for instalments already due; the figures assume nothing was paid."
            )

    results = {
        option: option_result(client, option, checks, actual_payments)
        for option in OPTIONS
    }
    checks.extend(
        [
            "Instalment and terminal tax dates are the statutory dates; a weekend or national public holiday moves the "
            "date to the next working day, and regional anniversary days are not checked.",
            "Interest projections assume every future instalment is paid in full on its date and the balance on the "
            "terminal tax date, at today's rates; late payment penalties (1%, then 4% after 7 days) are not included.",
            "Interest paid on an overpayment is projected to the terminal tax date; in practice it runs until IRD "
            "refunds or transfers the credit.",
        ]
    )
    if any(
        result["available"] and option == "aim" for option, result in results.items()
    ):
        checks.append(
            "AIM amounts here are indicative; the AIM software sets each instalment from the period's actual "
            "profit, and a statement of activity is filed with every instalment."
        )
    if client.balance_date.month != 3:
        checks.append(
            "Non-standard balance date: confirm the dates against the client's provisional tax account in myIR."
        )
    if client.entity in ("company", "trust") and client.expected_rit >= SAFE_HARBOUR:
        checks.append(
            "The standard method's interest concessions do not apply where an associated company is not "
            "on the standard or ratio method; check the group."
        )
    return {
        "client": client.name,
        "income_year": {
            "start": client.year_start.isoformat(),
            "end": client.balance_date.isoformat(),
            "label": f"{nz_day(client.year_start)} to {nz_day(client.balance_date)}",
        },
        "as_at": client.as_at.isoformat(),
        "current_method": client.current_method,
        "terminal_tax_date": client.terminal.isoformat(),
        "terminal_tax_note": working_day_note(client.terminal),
        "extension_of_time": client.extension,
        "expected_rit": client.expected_rit,
        "options": results,
        "considerations": considerations(client, results),
        "checks": checks,
        "rules_as_at": RULES_AS_AT,
    }


def to_json(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: to_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json(item) for item in value]
    return value


TITLES = {
    "standard": "Standard method",
    "estimation": "Estimation method",
    "ratio": "GST ratio method",
    "aim": "AIM",
}


def render_option(title: str, data: dict) -> list[str]:
    if not data["available"]:
        return [
            f"{title.upper()}: not available ({'; '.join(data['reasons'])}).",
            "",
        ]
    out = [title.upper()]
    out.extend(f"  {note}" for note in data["notes"])
    for row in data["instalments"]:
        moved = working_day_note(row["date"])
        amount = "past" if row["past"] else nz_money(row["to_pay"])
        out.append(
            f"  {row['number']:>2}. {nz_day(row['date']):<12} {amount:>12}   {row['basis']}"
            f"{'  (' + moved + ')' if moved else ''}"
        )
    out.append(
        f"  Paid in the year, including payments already made: {nz_money(data['total_paid_in_year'])}"
    )
    for scenario in data["scenarios"]:
        interest = scenario["note"] or (
            f"interest charged {nz_money(scenario['debit'])}"
            f"{', interest paid ' + nz_money(scenario['credit']) if scenario['credit'] else ''}"
        )
        balance = scenario["terminal_balance"]
        position = (
            f"balance {nz_money(balance)} to pay"
            if balance >= 0
            else f"refund {nz_money(-balance)}"
        )
        out.append(
            f"  If RIT is {nz_money(scenario['rit'])} ({scenario['label']}): {position}; {interest}"
        )
    out.append("")
    return out


def render_text(result: dict) -> str:
    terminal = date.fromisoformat(result["terminal_tax_date"])
    out = [
        f"Provisional tax options{': ' + result['client'] if result['client'] else ''}",
        f"Income year {result['income_year']['label']}. As at {nz_day(date.fromisoformat(result['as_at']))}. "
        f"Current method: {result['current_method']}.",
        f"Expected RIT {nz_money(result['expected_rit'])}. Terminal tax due {nz_day(terminal)}"
        f"{' (' + result['terminal_tax_note'] + ')' if result['terminal_tax_note'] else ''}"
        f"{', with the extension of time' if result['extension_of_time'] else ''}.",
        "",
    ]
    for option, data in result["options"].items():
        out.extend(render_option(TITLES[option], data))
    out.append("Side by side (at expected RIT)")
    out.append(
        f"  {'Option':<18} {'Open':<5} {'Paid in year':>14} {'Interest charged':>17} {'Interest paid':>14}"
    )
    for option, data in result["options"].items():
        if not data["available"]:
            out.append(
                f"  {TITLES[option]:<18} {'no':<5} {'-':>14} {'-':>17} {'-':>14}"
            )
            continue
        row = next(
            (s for s in data["scenarios"] if s["label"] == "expected"),
            data["scenarios"][0],
        )
        out.append(
            f"  {TITLES[option]:<18} {'yes':<5} {nz_money(data['total_paid_in_year']):>14} "
            f"{nz_money(row['debit']):>17} {nz_money(row['credit']):>14}"
        )
    out.append("")
    out.append("For the accountant to weigh")
    out.extend(f"  - {point}" for point in result["considerations"])
    out.append("")
    out.append("For the accountant to check")
    out.extend(f"  - {item}" for item in result["checks"])
    out.append("")
    out.append(
        f"Rules as at {result['rules_as_at']} (references/provisional-tax-rules.md). "
        "A draft for the accountant to decide on."
    )
    return "\n".join(out)


EXAMPLE = {
    "client": "Totara Joinery Ltd",
    "entity": "company",
    "balance_date": "2027-03-31",
    "as_at": "2026-10-15",
    "current_method": "standard",
    "extension_of_time": True,
    "rit_two_years_ago": 41000,
    "rit_last_year": 52400,
    "last_year_return_filed": "2026-09-30",
    "expected_rit": 72000,
    "payments_made": [{"date": "2026-08-28", "amount": 15033}],
    "gst": {
        "registered": True,
        "frequency": "two_monthly",
        "registered_whole_prior_year": True,
    },
    "ratio": {
        "elected": False,
        "taxable_supplies_two_years_ago": 690000,
        "expected_taxable_supplies": 820000,
    },
    "aim": {"gross_income_under_5m": True, "software": True},
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare NZ provisional tax options (standard, estimation, GST ratio, AIM) for one client and year.",
        epilog="Input is JSON on stdin or --input. Run --example to see the shape of the input.",
    )
    parser.add_argument(
        "--input", help="JSON file describing the client (default: stdin)"
    )
    parser.add_argument(
        "--json", action="store_true", help="print JSON instead of text"
    )
    parser.add_argument("--example", action="store_true", help="run a worked example")
    args = parser.parse_args()

    if args.example:
        data = EXAMPLE
    elif args.input:
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle)
    else:
        if sys.stdin.isatty():
            parser.print_help()
            return 2
        data = json.load(sys.stdin)

    try:
        result = calculate(data)
    except InputError as error:
        print(f"Input problem: {error}", file=sys.stderr)
        return 1
    if args.json:
        output = (
            {"input": data, "result": to_json(result)}
            if args.example
            else to_json(result)
        )
        print(json.dumps(output, indent=2))
    elif args.example:
        print("Input:\n" + json.dumps(data, indent=2) + "\n\n" + render_text(result))
    else:
        print(render_text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
