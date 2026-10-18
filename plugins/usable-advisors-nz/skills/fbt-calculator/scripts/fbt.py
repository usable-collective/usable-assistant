#!/usr/bin/env python3
"""Work out New Zealand fringe benefit tax for one FBT return, as a draft for an accountant to check.

Covers quarterly (IR420), annual (IR422) and income year (IR421) returns, and these benefits:
motor vehicles, low-interest loans, unclassified benefits and gift cards (free or discounted goods
and services), and employer contributions to funds and insurance. Rates: the single rate, the
alternate rate in quarters 1 to 3, and the full, short-form and pooled alternate rate calculations.

Every rate, threshold and date below comes from references/fbt-rates.md, which names the IRD page
for each. Standard library only. Input is JSON on stdin or --input FILE; output is text or --json.

    python3 scripts/fbt.py --example            # a quarterly return
    python3 scripts/fbt.py --example annual     # an annual return, full alternate rate
    python3 scripts/fbt.py --input return.json --json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

RULES_AS_AT = "15 Oct 2026"

SINGLE_RATE = Decimal("0.6393")
ALTERNATE_RATE = Decimal("0.4925")

# (basis, investment boost) -> {"quarter" | "year": (GST inclusive, GST exclusive)}
VEHICLE_RATES = {
    ("cost", False): {"quarter": ("0.05", "0.0575"), "year": ("0.20", "0.23")},
    ("cost", True): {"quarter": ("0.05", "0.0575"), "year": ("0.20", "0.23")},
    ("tax_book_value", False): {
        "quarter": ("0.09", "0.1035"),
        "year": ("0.36", "0.4140"),
    },
    ("tax_book_value", True): {
        "quarter": ("0.1035", "0.1190"),
        "year": ("0.4140", "0.4761"),
    },
}
TBV_MINIMUM = {False: Decimal("8333"), True: Decimal("7317")}
INVESTMENT_BOOST_RATES_FROM = date(2026, 4, 1)
VEHICLE_BILL_PROPOSED_FROM = date(2027, 4, 1)
VEHICLE_FUELS = {"petrol", "diesel", "hybrid", "plug_in_hybrid", "electric"}

# (first day, last day or None, percent)
PRESCRIBED_RATES = [
    (date(2023, 1, 1), date(2023, 3, 31), "6.71"),
    (date(2023, 4, 1), date(2023, 9, 30), "7.89"),
    (date(2023, 10, 1), date(2025, 3, 31), "8.41"),
    (date(2025, 4, 1), date(2025, 6, 30), "7.38"),
    (date(2025, 7, 1), date(2025, 9, 30), "6.67"),
    (date(2025, 10, 1), date(2025, 12, 31), "6.29"),
    (date(2026, 1, 1), date(2026, 9, 30), "5.77"),
    (date(2026, 10, 1), None, "6.07"),
]
PRESCRIBED_RATE_PUBLISHED_TO = date(2026, 12, 31)

UNCLASSIFIED_LIMIT_QUARTER = Decimal("300")
UNCLASSIFIED_LIMIT_YEAR = Decimal("1200")
UNCLASSIFIED_LIMIT_ALL = Decimal("22500")
ATTRIBUTION_THRESHOLD = {
    "unclassified": Decimal("2000"),
    "contribution": Decimal("1000"),
}

CONTRIBUTION_KINDS = {
    "life_insurance": True,
    "superannuation": True,
    "medical_insurance": False,
    "accident_insurance": False,
    "sickness_accident_death_fund": False,
    "funeral_trust": False,
}
CONTRIBUTION_GST_TO_CONFIRM = {"sickness_accident_death_fund", "funeral_trust"}

# Bands: (lower bound exclusive, tax at the lower bound, rate). From IR409 April 2026, p39 to 40.
INCOME_TAX_BANDS = {
    "2025": [
        ("0", "0", "0.105"),
        ("14000", "1470.00", "0.1282"),
        ("15600", "1675.12", "0.175"),
        ("48000", "7345.12", "0.2164"),
        ("53500", "8535.32", "0.30"),
        ("70000", "13485.32", "0.3099"),
        ("78100", "15995.51", "0.33"),
        ("180000", "49622.51", "0.39"),
    ],
    "2026": [
        ("0", "0", "0.105"),
        ("15600", "1638.00", "0.175"),
        ("53500", "8270.50", "0.30"),
        ("78100", "15650.50", "0.33"),
        ("180000", "49277.50", "0.39"),
    ],
}
FBT_BANDS = {
    "2025": [
        ("0", "0", "0.1173"),
        ("12530", "1469.76", "0.2121"),
        ("40580", "7419.16", "0.4286"),
        ("55980", "14019.60", "0.4925"),
        ("129680", "50316.85", "0.6393"),
    ],
    "2026": [
        ("0", "0", "0.1173"),
        ("13962", "1637.74", "0.2121"),
        ("45230", "8269.68", "0.4286"),
        ("62450", "15650.17", "0.4925"),
        ("130723", "49274.62", "0.6393"),
    ],
}
POOLED_ALTERNATE = {
    "income_max": Decimal("160000"),
    "benefits_max": Decimal("13400"),
    "remuneration_under": {"2025": Decimal("129681"), "2026": Decimal("130724")},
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

METHODS = {"single", "alternate", "full_alternate", "short_form", "pooled_alternate"}
ALTERNATE_CALCULATIONS = {"full_alternate", "short_form", "pooled_alternate"}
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


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_HALF_UP)


def cents_down(value: Decimal) -> Decimal:
    return value.quantize(CENT, ROUND_DOWN)


def dollars_down(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), ROUND_DOWN)


def parse_date(value, field: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise InputError(
            f"{field} must be a date as YYYY-MM-DD, not {value!r}"
        ) from error


def nz_day(day: date) -> str:
    return f"{day.day} {day.strftime('%b')} {day.year}"


def nz_money(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def percent(rate: Decimal) -> str:
    return f"{(rate * 100).normalize():f}%"


def month_add(year: int, month: int, months: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + months
    return index // 12, index % 12 + 1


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
    return f"falls on a {reason}; paying on {nz_day(moved)} counts as on time"


def band_tax(
    amount_whole_dollars: Decimal, bands: list[tuple[str, str, str]]
) -> Decimal:
    chosen = bands[0]
    for band in bands:
        if amount_whole_dollars > Decimal(band[0]):
            chosen = band
    lower, accumulated, rate = (Decimal(part) for part in chosen)
    return Decimal(accumulated) + cents_down((amount_whole_dollars - lower) * rate)


class Period:
    """The return period: its form, dates, quarter number and due date."""

    def __init__(self, spec: dict) -> None:
        kind = spec.get("type", "")
        self.kind = kind
        self.quarter = 0
        if kind == "quarterly":
            end = parse_date(spec.get("quarter_end", ""), "return.quarter_end")
            quarters = {(6, 30): 1, (9, 30): 2, (12, 31): 3, (3, 31): 4}
            if (end.month, end.day) not in quarters:
                raise InputError(
                    "return.quarter_end must be 30 Jun, 30 Sep, 31 Dec or 31 Mar"
                )
            self.quarter = quarters[(end.month, end.day)]
            start_year, start_month = month_add(end.year, end.month, -2)
            self.start, self.end, self.form = (
                date(start_year, start_month, 1),
                end,
                "IR420",
            )
            due = {
                1: date(end.year, 7, 20),
                2: date(end.year, 10, 20),
                3: date(end.year + 1, 1, 20),
                4: date(end.year, 5, 31),
            }
            self.due = due[self.quarter]
        elif kind == "annual":
            end = parse_date(spec.get("year_end", ""), "return.year_end")
            if (end.month, end.day) != (3, 31):
                raise InputError(
                    "return.year_end must be 31 March for an annual return"
                )
            self.start, self.end, self.form = date(end.year - 1, 4, 1), end, "IR422"
            self.due = date(end.year, 5, 31)
        elif kind == "income_year":
            self.start = parse_date(spec.get("start", ""), "return.start")
            self.end = parse_date(spec.get("end", ""), "return.end")
            if self.end <= self.start:
                raise InputError("return.end must be after return.start")
            self.form = "IR421"
            self.due = terminal_tax_date(
                self.end, bool(spec.get("tax_agent_extension", False))
            )
        else:
            raise InputError("return.type must be quarterly, annual or income_year")
        self.days = (self.end - self.start).days + 1

    @property
    def is_year(self) -> bool:
        return self.kind in ("annual", "income_year")

    def label(self) -> str:
        span = f"{nz_day(self.start)} to {nz_day(self.end)}"
        if self.kind == "quarterly":
            return f"Quarter {self.quarter}, {span}"
        return f"{'Annual' if self.kind == 'annual' else 'Income year'} return, {span}"

    def table_year(self, override: str | None) -> str:
        if override:
            if override not in INCOME_TAX_BANDS:
                raise InputError("alternate_table must be 2025 or 2026")
            return override
        tax_year = self.end.year + 1 if self.end.month >= 10 else self.end.year
        if tax_year < 2025:
            raise InputError(
                "alternate rate tables before the 2025 year are not in this script"
            )
        return "2025" if tax_year == 2025 else "2026"


def vehicle_value(
    benefit: dict, period: Period, checks: list[str]
) -> tuple[Decimal, str]:
    basis = benefit.get("basis", "cost")
    if basis not in ("cost", "tax_book_value"):
        raise InputError("motor_vehicle.basis must be cost or tax_book_value")
    boost = bool(benefit.get("investment_boost", False))
    gst_inclusive = bool(benefit.get("gst_inclusive", True))
    value = dec(benefit.get("value"), "motor_vehicle.value")
    fuel = benefit.get("fuel", "petrol")
    if fuel not in VEHICLE_FUELS:
        raise InputError(f"motor_vehicle.fuel must be one of {sorted(VEHICLE_FUELS)}")

    notes = []
    if basis == "tax_book_value":
        if boost and period.end < INVESTMENT_BOOST_RATES_FROM:
            boost = False
            checks.append(
                "An Investment Boost vehicle before 1 Apr 2026 was valued at the ordinary "
                "tax book value rates here; IRD's Investment Boost rates start 1 Apr 2026."
            )
        if boost and period.start < INVESTMENT_BOOST_RATES_FROM <= period.end:
            checks.append(
                "This period straddles 1 Apr 2026, when the Investment Boost tax book value rates "
                "started; the script used them for the whole period. Confirm with IRD."
            )
        minimum = TBV_MINIMUM[boost]
        if value < minimum:
            notes.append(
                f"tax book value {nz_money(value)} is under the minimum, so {nz_money(minimum)} is used"
            )
            value = minimum
            if not gst_inclusive:
                checks.append(
                    "A GST-exclusive tax book value hit the minimum value: confirm with IRD "
                    "whether the minimum applies unchanged to GST-exclusive values."
                )
    rates = VEHICLE_RATES[(basis, boost)]
    gst_label = "GST incl" if gst_inclusive else "GST excl"

    if period.kind == "quarterly":
        days = int(benefit.get("private_use_days", 0))
        if days < 0 or days > period.days:
            raise InputError(
                f"private_use_days must be 0 to {period.days} for this quarter"
            )
        rate = Decimal(rates["quarter"][0 if gst_inclusive else 1])
        used = min(days, 90)
        taxable = money(Decimal(used) / 90 * value * rate)
        working = f"{used} ÷ 90 × {nz_money(value)} × {percent(rate)} ({gst_label})"
    elif period.kind == "annual":
        days_by_quarter = benefit.get("private_use_days")
        if not isinstance(days_by_quarter, list) or len(days_by_quarter) != 4:
            raise InputError(
                "for an annual return, private_use_days is a list of 4 quarterly day counts"
            )
        rate = Decimal(rates["quarter"][0 if gst_inclusive else 1])
        parts = [min(int(days), 90) for days in days_by_quarter]
        taxable = sum(
            (money(Decimal(days) / 90 * value * rate) for days in parts), Decimal("0")
        )
        working = f"quarters of {', '.join(str(p) for p in parts)} days ÷ 90 × {nz_money(value)} × {percent(rate)} ({gst_label})"
    else:
        days = int(benefit.get("private_use_days", 0))
        if days < 0 or days > period.days:
            raise InputError(
                f"private_use_days must be 0 to {period.days} for this income year"
            )
        rate = Decimal(rates["year"][0 if gst_inclusive else 1])
        taxable = money(Decimal(days) / 365 * value * rate)
        working = f"{days} ÷ 365 × {nz_money(value)} × {percent(rate)} ({gst_label})"

    contributions = dec(
        benefit.get("employee_contributions", 0), "employee_contributions"
    )
    if contributions:
        working += f" less employee contributions {nz_money(contributions)}"
    if notes:
        working += f"; {'; '.join(notes)}"
    if boost:
        working += "; Investment Boost rates"

    if (
        fuel in ("hybrid", "plug_in_hybrid", "electric")
        and period.start < VEHICLE_BILL_PROPOSED_FROM
    ):
        working += f"; {fuel.replace('_', '-')} valued the same as petrol or diesel under current law"
    if period.end >= VEHICLE_BILL_PROPOSED_FROM:
        checks.append(
            "This period reaches 1 Apr 2027, when the 2026 FBT Bill proposes new motor vehicle "
            "rules and fuel-type rates. The script used current law; check whether the Bill passed."
        )
    return max(taxable - contributions, Decimal("0")), working


def prescribed_rate_on(day: date) -> Decimal:
    for first, last, rate in PRESCRIBED_RATES:
        if day >= first and (last is None or day <= last):
            return Decimal(rate) / 100
    raise InputError(
        f"no prescribed interest rate in this script for {nz_day(day)} (before 1 Jan 2023)"
    )


def loan_value(benefit: dict, period: Period, checks: list[str]) -> tuple[Decimal, str]:
    segments = benefit.get("balances")
    if segments is None:
        segments = [
            {
                "from": period.start.isoformat(),
                "to": period.end.isoformat(),
                "balance": benefit.get("balance"),
            }
        ]
    market = benefit.get("market_rate_percent")
    market_rate = (
        dec(market, "market_rate_percent") / 100 if market is not None else None
    )

    interest = Decimal("0")
    pieces = []
    for index, segment in enumerate(segments):
        first = max(
            parse_date(segment.get("from", ""), f"balances[{index}].from"), period.start
        )
        last = min(
            parse_date(segment.get("to", ""), f"balances[{index}].to"), period.end
        )
        balance = dec(segment.get("balance"), f"balances[{index}].balance")
        if last < first:
            continue
        day = first
        while day <= last:
            rate = market_rate if market_rate is not None else prescribed_rate_on(day)
            run_end = day
            while run_end + timedelta(days=1) <= last and (
                market_rate is not None
                or prescribed_rate_on(run_end + timedelta(days=1)) == rate
            ):
                run_end += timedelta(days=1)
            days = (run_end - day).days + 1
            interest += balance * rate * days / 365
            pieces.append(f"{nz_money(balance)} × {percent(rate)} × {days}/365")
            day = run_end + timedelta(days=1)
    if period.end > PRESCRIBED_RATE_PUBLISHED_TO and market_rate is None:
        checks.append(
            f"The prescribed rate after {nz_day(PRESCRIBED_RATE_PUBLISHED_TO)} is not yet published; "
            "the latest rate was carried forward."
        )

    interest = money(interest)
    charged = dec(benefit.get("interest_charged", 0), "interest_charged")
    working = f"{' + '.join(pieces)} = {nz_money(interest)}, less interest charged {nz_money(charged)}"
    return max(interest - charged, Decimal("0")), working


def benefit_line(owner: str, benefit: dict, period: Period, checks: list[str]) -> dict:
    kind = benefit.get("type", "")
    description = benefit.get("description", kind.replace("_", " "))
    if kind == "motor_vehicle":
        taxable, working = vehicle_value(benefit, period, checks)
        category, gst_exempt = "motor_vehicle", False
    elif kind == "loan":
        taxable, working = loan_value(benefit, period, checks)
        category, gst_exempt = "loan", True
    elif kind in ("unclassified", "gift_card"):
        value = dec(benefit.get("value"), f"{kind}.value")
        contributions = dec(
            benefit.get("employee_contributions", 0), "employee_contributions"
        )
        taxable = max(money(value - contributions), Decimal("0"))
        working = (
            f"value {nz_money(value)} less contributions {nz_money(contributions)}"
        )
        category, gst_exempt = "unclassified", False
    elif kind == "contribution":
        contribution_kind = benefit.get("kind", "")
        if contribution_kind not in CONTRIBUTION_KINDS:
            raise InputError(
                f"contribution.kind must be one of {sorted(CONTRIBUTION_KINDS)}"
            )
        taxable = money(dec(benefit.get("amount"), "contribution.amount"))
        working = f"{contribution_kind.replace('_', ' ')} contribution"
        category, gst_exempt = "contribution", CONTRIBUTION_KINDS[contribution_kind]
        if (
            contribution_kind in CONTRIBUTION_GST_TO_CONFIRM
            and "gst_exempt" not in benefit
        ):
            checks.append(
                f"GST was charged on the {contribution_kind.replace('_', ' ')} contribution for "
                f"{owner}; confirm its GST treatment."
            )
    else:
        raise InputError(
            "benefit type must be motor_vehicle, loan, unclassified, gift_card or contribution"
        )
    if "gst_exempt" in benefit:
        gst_exempt = bool(benefit["gst_exempt"])
    return {
        "who": owner,
        "type": kind,
        "category": category,
        "description": description,
        "working": working,
        "value": taxable,
        "taxable_value": taxable,
        "gst_exempt": gst_exempt,
    }


def unclassified_limits(period: Period) -> tuple[Decimal, Decimal]:
    if period.kind == "quarterly":
        return UNCLASSIFIED_LIMIT_QUARTER, UNCLASSIFIED_LIMIT_ALL
    if period.kind == "income_year" and period.days != 365:
        scale = Decimal(period.days) / 365
        return money(UNCLASSIFIED_LIMIT_YEAR * scale), money(
            UNCLASSIFIED_LIMIT_ALL * scale
        )
    return UNCLASSIFIED_LIMIT_YEAR, UNCLASSIFIED_LIMIT_ALL


def apply_unclassified_limits(groups: list[dict], data: dict, period: Period) -> dict:
    per_employee, all_limit = unclassified_limits(period)
    unclassified = data.get("unclassified", {}) or {}
    prior = dec(
        unclassified.get("prior_three_quarters_total", 0),
        "unclassified.prior_three_quarters_total",
    )
    associated = dec(
        unclassified.get("associated_and_group_total", 0),
        "unclassified.associated_and_group_total",
    )
    if period.is_year:
        prior = Decimal("0")

    current = Decimal("0")
    for group in groups:
        group["unclassified_total"] = sum(
            (
                line["value"]
                for line in group["lines"]
                if line["category"] == "unclassified"
            ),
            Decimal("0"),
        )
        current += group["unclassified_total"]
    tested = current + prior + associated
    all_exceeded = tested > all_limit

    rows = []
    for group in groups:
        total = group["unclassified_total"]
        if not total:
            continue
        if all_exceeded:
            taxable, reason = (
                True,
                f"all-employee total {nz_money(tested)} is over {nz_money(all_limit)}",
            )
        elif group["kind"] == "pool":
            taxable = not group.get("within_per_employee_limit", False)
            reason = (
                "pool marked as each employee within the per-employee limit"
                if not taxable
                else "pool not marked as within the per-employee limit"
            )
        else:
            taxable = total > per_employee
            reason = f"{nz_money(total)} {'is over' if taxable else 'is within'} the {nz_money(per_employee)} per-employee limit"
        for line in group["lines"]:
            if line["category"] == "unclassified":
                line["taxable_value"] = line["value"] if taxable else Decimal("0")
        rows.append(
            {
                "who": group["name"],
                "unclassified": total,
                "taxable": taxable,
                "reason": reason,
            }
        )
    return {
        "per_employee_limit": per_employee,
        "all_employee_limit": all_limit,
        "current_period": current,
        "prior_three_quarters": prior,
        "associated_and_group": associated,
        "tested_total": tested,
        "all_employee_limit_exceeded": all_exceeded,
        "rows": rows,
    }


def employee_alternate(
    group: dict, annual: Decimal, method: str, table: str, checks: list[str]
) -> tuple[Decimal, Decimal, str]:
    """FBT for one employee's attributed benefits for the year: (rate used or 0, FBT, working)."""
    income_raw = group.get("income")
    if method == "short_form":
        fbt = money(annual * SINGLE_RATE)
        return SINGLE_RATE, fbt, f"{nz_money(annual)} × 63.93% (short form)"

    if income_raw is None:
        rate_given = group.get("remuneration_rate_percent")
        if rate_given is None:
            if method == "pooled_alternate":
                return (
                    SINGLE_RATE,
                    money(annual * SINGLE_RATE),
                    f"{nz_money(annual)} × 63.93% (income not given)",
                )
            raise InputError(
                f"{group['name']}: income is needed for the full alternate rate, or give "
                "remuneration_rate_percent (63.93 or 49.25) when it is not yet known"
            )
        rate = dec(rate_given, "remuneration_rate_percent") / 100
        if rate not in (SINGLE_RATE, ALTERNATE_RATE):
            raise InputError("remuneration_rate_percent must be 63.93 or 49.25")
        if rate == ALTERNATE_RATE:
            checks.append(
                f"{group['name']}: 49.25% was used with income not known, so next year's return "
                "needs a remuneration adjustment."
            )
        return (
            rate,
            money(annual * rate),
            f"{nz_money(annual)} × {percent(rate)} (income not yet known)",
        )

    income = dec(income_raw, f"{group['name']}.income")
    tax_on_income = band_tax(dollars_down(income), INCOME_TAX_BANDS[table])
    net = income - tax_on_income
    remuneration = net + annual

    if method == "pooled_alternate":
        low = (
            income <= POOLED_ALTERNATE["income_max"]
            and annual <= POOLED_ALTERNATE["benefits_max"]
        ) or remuneration < POOLED_ALTERNATE["remuneration_under"][table]
        rate = ALTERNATE_RATE if low else SINGLE_RATE
        return (
            rate,
            money(annual * rate),
            (
                f"income {nz_money(income)}, total remuneration {nz_money(remuneration)}: "
                f"{percent(rate)} pool, {nz_money(annual)} × {percent(rate)}"
            ),
        )

    tax_on_remuneration = band_tax(dollars_down(remuneration), FBT_BANDS[table])
    tax_on_net = band_tax(dollars_down(net), FBT_BANDS[table])
    fbt = tax_on_remuneration - tax_on_net
    working = (
        f"income {nz_money(income)} less tax {nz_money(tax_on_income)} = net {nz_money(net)}; "
        f"plus benefits {nz_money(annual)} = total remuneration {nz_money(remuneration)}; "
        f"FBT tax on {nz_money(dollars_down(remuneration))} {nz_money(tax_on_remuneration)} "
        f"less on {nz_money(dollars_down(net))} {nz_money(tax_on_net)} ({table} tables)"
    )
    return Decimal("0"), fbt, working


def attribution_checks(groups: list[dict], period: Period, checks: list[str]) -> None:
    if not period.is_year and period.quarter != 4:
        return
    for group in groups:
        if group["kind"] != "pool":
            continue
        for category, threshold in ATTRIBUTION_THRESHOLD.items():
            total = sum(
                (
                    line["value"]
                    for line in group["lines"]
                    if line["category"] == category
                ),
                Decimal("0"),
            )
            if total and total >= threshold:
                checks.append(
                    f"{group['name']} pools {nz_money(total)} of {category} benefits; confirm each "
                    f"employee's share is under the {nz_money(threshold)} attribution threshold."
                )


def calculate(data: dict) -> dict:
    period = Period(data.get("return", {}) or {})
    method = data.get("method", "single")
    if method not in METHODS:
        raise InputError(f"method must be one of {sorted(METHODS)}")
    if method == "alternate" and (period.is_year or period.quarter == 4):
        raise InputError(
            "the 49.25% alternate rate is for quarters 1 to 3; quarter 4 and yearly returns "
            "use single, full_alternate, short_form or pooled_alternate"
        )
    if method in ALTERNATE_CALCULATIONS and not (period.is_year or period.quarter == 4):
        raise InputError(
            "alternate rate calculations are for quarter 4, annual and income year returns"
        )
    checks: list[str] = []

    groups = []
    for index, employee in enumerate(data.get("employees", []) or []):
        name = employee.get("name") or f"Employee {index + 1}"
        lines = [
            benefit_line(name, b, period, checks)
            for b in employee.get("benefits", []) or []
        ]
        groups.append({**employee, "name": name, "kind": "employee", "lines": lines})
    for index, pool in enumerate(data.get("pools", []) or []):
        pool_kind = pool.get("pool", "other")
        if pool_kind not in ("other", "major_shareholder"):
            raise InputError("pools[].pool must be other or major_shareholder")
        name = pool.get("name") or (
            "Pool, major shareholder-employees"
            if pool_kind == "major_shareholder"
            else "Pool, other employees"
        )
        lines = [
            benefit_line(name, b, period, checks)
            for b in pool.get("benefits", []) or []
        ]
        groups.append(
            {**pool, "name": name, "kind": "pool", "pool": pool_kind, "lines": lines}
        )
    if not groups:
        raise InputError("give at least one employee or pool with benefits")

    limits = apply_unclassified_limits(groups, data, period)
    attribution_checks(groups, period, checks)

    for group in groups:
        group["taxable"] = sum(
            (line["taxable_value"] for line in group["lines"]), Decimal("0")
        )
    taxable_total = sum((group["taxable"] for group in groups), Decimal("0"))
    exempt_total = sum(
        (
            line["taxable_value"]
            for group in groups
            for line in group["lines"]
            if line["gst_exempt"]
        ),
        Decimal("0"),
    )

    rate_rows = []
    assessed_earlier = Decimal("0")
    if method == "single":
        fbt = money(taxable_total * SINGLE_RATE)
        rate_rows.append(
            {
                "who": "All benefits",
                "basis": taxable_total,
                "working": f"{nz_money(taxable_total)} × 63.93%",
                "fbt": fbt,
            }
        )
    elif method == "alternate":
        fbt = money(taxable_total * ALTERNATE_RATE)
        rate_rows.append(
            {
                "who": "All benefits",
                "basis": taxable_total,
                "working": f"{nz_money(taxable_total)} × 49.25%",
                "fbt": fbt,
            }
        )
        checks.append(
            "Using 49.25% in quarters 1 to 3 means quarter 4 must use an alternate rate calculation."
        )
    else:
        table = period.table_year(data.get("alternate_table"))
        if (
            period.kind == "income_year"
            and period.end.month != 3
            and not data.get("alternate_table")
        ):
            checks.append(
                f"Income year ending {nz_day(period.end)}: the {table} alternate rate tables were used; "
                "confirm against IRD's IR418 for this income year."
            )
        year_fbt = Decimal("0")
        for group in groups:
            prior = (
                dec(
                    group.get("prior_quarters_taxable_value", 0),
                    f"{group['name']}.prior_quarters_taxable_value",
                )
                if period.quarter == 4
                else Decimal("0")
            )
            annual = group["taxable"] + prior
            if group["kind"] == "pool":
                rate = (
                    SINGLE_RATE
                    if group["pool"] == "major_shareholder"
                    else ALTERNATE_RATE
                )
                group_fbt = money(annual * rate)
                working = f"{nz_money(annual)} × {percent(rate)} (pool)"
            else:
                _, group_fbt, working = employee_alternate(
                    group, annual, method, table, checks
                )
            year_fbt += group_fbt
            rate_rows.append(
                {
                    "who": group["name"],
                    "basis": annual,
                    "working": working,
                    "fbt": group_fbt,
                }
            )
        if period.quarter == 4:
            assessed_earlier = dec(
                data.get("fbt_assessed_q1_to_q3", 0), "fbt_assessed_q1_to_q3"
            )
            fbt = year_fbt - assessed_earlier
            if not data.get("fbt_assessed_q1_to_q3"):
                checks.append(
                    "Quarter 4: no FBT assessed for quarters 1 to 3 was given; confirm it from the "
                    "earlier IR420s (FBT only, excluding GST)."
                )
            if any(not g.get("prior_quarters_taxable_value") for g in groups):
                checks.append(
                    "Quarter 4: each employee's and pool's taxable value for quarters 1 to 3 must be "
                    "included for the year's calculation; one or more were zero or missing."
                )
        else:
            fbt = year_fbt

    gst_registered = bool(data.get("gst_registered", True))
    gst_base = taxable_total - exempt_total
    gst = money(gst_base * 3 / 23) if gst_registered else Decimal("0")
    total = fbt + gst

    boxes = {"box 3 taxable value": taxable_total}
    if period.form == "IR420":
        if method in ALTERNATE_CALCULATIONS:
            boxes["box 6 FBT (alternate rate result)"] = fbt
        boxes["box 7 GST"] = gst
    else:
        if method in ALTERNATE_CALCULATIONS:
            boxes["box 5 FBT (alternate rate result)"] = fbt
        boxes["box 6 GST"] = gst

    checks.extend(standing_checks(groups, period, data))
    return {
        "employer": data.get("employer", ""),
        "return": {
            "form": period.form,
            "period": period.label(),
            "start": period.start.isoformat(),
            "end": period.end.isoformat(),
            "quarter": period.quarter,
        },
        "method": method,
        "benefits": [line for group in groups for line in group["lines"]],
        "unclassified_test": limits,
        "rate_working": rate_rows,
        "fbt_assessed_q1_to_q3": assessed_earlier,
        "totals": {
            "taxable_value": taxable_total,
            "gst_exempt_value": exempt_total,
            "fbt": fbt,
            "gst": gst,
            "total_to_pay": total,
            "gst_registered": gst_registered,
        },
        "boxes": boxes,
        "due": {
            "date": period.due.isoformat(),
            "nz_day": nz_day(period.due),
            "note": working_day_note(period.due),
        },
        "checks": list(dict.fromkeys(checks)),
        "rules_as_at": RULES_AS_AT,
    }


def standing_checks(groups: list[dict], period: Period, data: dict) -> list[str]:
    checks = []
    types = {line["type"] for group in groups for line in group["lines"]}
    if "motor_vehicle" in types:
        checks.append(
            "Private use days are as given: confirm work-related, emergency call-out, business "
            "travel and unavailable days were taken out, with the records IRD expects."
        )
    if "loan" in types:
        checks.append(
            "Loan interest uses the daily balances given at balance × rate × days ÷ 365; check them "
            "against the loan ledger, and that no wage advance under $2,000 is included."
        )
    if "unclassified" in types or "gift_card" in types:
        checks.append(
            "The $22,500 all-employee test must include benefits from associated persons and group "
            "companies; confirm the totals given for them."
        )
    if data.get("gst_registered", True):
        checks.append(
            "GST at 3/23 assumes the employer makes only taxable supplies; adjust if it also makes "
            "exempt supplies."
        )
    if period.kind == "income_year":
        extension = bool((data.get("return") or {}).get("tax_agent_extension", False))
        checks.append(
            "The due date is the company's terminal tax date, worked out "
            + ("with" if extension else "without")
            + " a tax agent's extension of time; confirm that is right for this company."
        )
    return checks


def to_json(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: to_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_json(item) for item in value]
    return value


def render_text(result: dict) -> str:
    out = []
    totals = result["totals"]
    out.append(f"FBT draft{': ' + result['employer'] if result['employer'] else ''}")
    out.append(
        f"{result['return']['form']}, {result['return']['period']}. Method: {result['method'].replace('_', ' ')}."
    )
    out.append("")
    out.append(
        f"FBT {nz_money(totals['fbt'])}  +  GST {nz_money(totals['gst'])}  =  {nz_money(totals['total_to_pay'])} "
        f"{'to pay' if totals['total_to_pay'] >= 0 else 'refund'}"
    )
    due = result["due"]
    out.append(
        f"File and pay by {due['nz_day']}{' (' + due['note'] + ')' if due['note'] else ''}."
    )
    out.append("")
    out.append("Benefits")
    for line in result["benefits"]:
        exempt = ", GST exempt" if line["gst_exempt"] else ""
        held = (
            ""
            if line["taxable_value"] == line["value"]
            else f" (taxable {nz_money(line['taxable_value'])})"
        )
        out.append(
            f"  {line['who']}: {line['description']}: {nz_money(line['value'])}{held}{exempt}"
        )
        out.append(f"      {line['working']}")
    test = result["unclassified_test"]
    if test["rows"]:
        out.append("")
        out.append("Unclassified benefits and gift cards")
        out.append(
            f"  All-employee test: {nz_money(test['current_period'])} this period + {nz_money(test['prior_three_quarters'])} "
            f"previous 3 quarters + {nz_money(test['associated_and_group'])} associated or group = "
            f"{nz_money(test['tested_total'])} against {nz_money(test['all_employee_limit'])}: "
            f"{'over' if test['all_employee_limit_exceeded'] else 'within'}"
        )
        for row in test["rows"]:
            out.append(
                f"  {row['who']}: {nz_money(row['unclassified'])}, {'taxable' if row['taxable'] else 'not taxable'} ({row['reason']})"
            )
    out.append("")
    out.append("FBT")
    for row in result["rate_working"]:
        out.append(f"  {row['who']}: {nz_money(row['fbt'])}  [{row['working']}]")
    if result["return"]["quarter"] == 4 and result["method"] in ALTERNATE_CALCULATIONS:
        out.append(
            f"  Less FBT assessed in quarters 1 to 3: {nz_money(result['fbt_assessed_q1_to_q3'])}"
        )
    out.append(f"  FBT for this return: {nz_money(totals['fbt'])}")
    gst_line = (
        f"  GST: ({nz_money(totals['taxable_value'])} less exempt {nz_money(totals['gst_exempt_value'])}) × 3/23 = {nz_money(totals['gst'])}"
        if totals["gst_registered"]
        else "  GST: not registered, none"
    )
    out.append(gst_line)
    out.append("")
    out.append(
        f"Return {result['return']['form']}: "
        + "; ".join(
            f"{key} {nz_money(value)}" for key, value in result["boxes"].items()
        )
    )
    out.append("")
    out.append("For the accountant to check")
    for item in result["checks"]:
        out.append(f"  - {item}")
    out.append("")
    out.append(
        f"Rules as at {result['rules_as_at']} (references/fbt-rates.md). A draft for the accountant, not a filed return."
    )
    return "\n".join(out)


EXAMPLES = {
    "quarter": {
        "employer": "Kauri Plumbing Ltd",
        "return": {"type": "quarterly", "quarter_end": "2026-09-30"},
        "method": "single",
        "gst_registered": True,
        "unclassified": {
            "prior_three_quarters_total": 4100,
            "associated_and_group_total": 0,
        },
        "employees": [
            {
                "name": "Aroha",
                "benefits": [
                    {
                        "type": "motor_vehicle",
                        "description": "Double-cab ute, weekends only",
                        "basis": "cost",
                        "value": 68500,
                        "gst_inclusive": True,
                        "private_use_days": 26,
                        "fuel": "diesel",
                    },
                    {
                        "type": "gift_card",
                        "description": "Supermarket voucher",
                        "value": 250,
                    },
                    {
                        "type": "contribution",
                        "kind": "life_insurance",
                        "description": "Life cover premiums",
                        "amount": 150,
                    },
                ],
            },
            {
                "name": "Ben",
                "benefits": [
                    {
                        "type": "loan",
                        "description": "Interest-free loan",
                        "balance": 15000,
                        "interest_charged": 0,
                    },
                    {
                        "type": "unclassified",
                        "description": "Discounted tools",
                        "value": 420,
                        "employee_contributions": 60,
                    },
                    {
                        "type": "contribution",
                        "kind": "medical_insurance",
                        "description": "Health insurance",
                        "amount": 480,
                    },
                ],
            },
        ],
    },
    "annual": {
        "employer": "Tim's Tiles Ltd",
        "return": {"type": "annual", "year_end": "2026-03-31"},
        "method": "full_alternate",
        "gst_registered": True,
        "unclassified": {"associated_and_group_total": 22000},
        "employees": [
            {
                "name": "Thomas",
                "income": 70000,
                "benefits": [
                    {
                        "type": "motor_vehicle",
                        "description": "Hatchback",
                        "basis": "cost",
                        "value": 25000,
                        "gst_inclusive": True,
                        "private_use_days": [90, 90, 90, 90],
                        "fuel": "electric",
                    },
                    {
                        "type": "unclassified",
                        "description": "Gym membership",
                        "value": 1000,
                    },
                    {
                        "type": "contribution",
                        "kind": "medical_insurance",
                        "description": "Health insurance",
                        "amount": 2000,
                    },
                ],
            },
        ],
        "pools": [
            {
                "pool": "other",
                "benefits": [
                    {
                        "type": "motor_vehicle",
                        "description": "Pool car",
                        "basis": "cost",
                        "value": 10000,
                        "gst_inclusive": True,
                        "private_use_days": [90, 90, 90, 90],
                    },
                    {
                        "type": "contribution",
                        "kind": "sickness_accident_death_fund",
                        "description": "Staff accident fund",
                        "amount": 1000,
                        "gst_exempt": False,
                    },
                ],
            },
        ],
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Work out NZ fringe benefit tax for one return (IR420, IR421 or IR422) as a draft for an accountant.",
        epilog="Input is JSON on stdin or --input. Run --example to see the shape of the input.",
    )
    parser.add_argument(
        "--input", help="JSON file with the return to work out (default: stdin)"
    )
    parser.add_argument(
        "--json", action="store_true", help="print JSON instead of text"
    )
    parser.add_argument(
        "--example",
        nargs="?",
        const="quarter",
        choices=sorted(EXAMPLES),
        help="run a worked example: quarter (default) or annual",
    )
    args = parser.parse_args()

    if args.example:
        data = EXAMPLES[args.example]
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
