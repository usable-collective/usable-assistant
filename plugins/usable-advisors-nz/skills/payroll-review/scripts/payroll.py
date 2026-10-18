#!/usr/bin/env python3
"""Recompute a New Zealand payroll and reconcile what was deducted, filed and paid.

Each pay is recomputed with Inland Revenue's Payroll Calculations and Business Rules
Specification for its tax year (2025-26 or 2026-27, chosen by pay date): PAYE including
the ACC earners' levy, student loan, KiwiSaver employee deductions, the compulsory employer
contribution and ESCT. Rates and their sources are in references/payroll-rates.md.

Commands:
    review   JSON on stdin (shape below); prints findings ranked by money at stake
             and the reconciliation of deducted, filed and paid
    pay      recompute one pay from arguments
    esct     the ESCT rate for an ESCT rate threshold amount
    levy     the annual ACC earners' levy on a year's liable earnings
    rates    the rate table for a tax year

Review input:
    {"employer": "Example Ltd",
     "employees": [{"name": "A Worker", "tax_code": "M SL", "frequency": "fortnightly",
                    "kiwisaver_rate": "default",       # a percentage, "default", or null
                    "employer_rate": 3.5,               # optional, percent; default is the minimum
                    "esct_rate": 17.5,                  # or "esct_threshold_amount": 54216
                    "pays": [{"date": "2026-04-09", "gross": 2400.00, "paye": 0.00,
                              "student_loan": 0.00, "kiwisaver_employee": 0.00,
                              "kiwisaver_employer_net": 0.00, "esct": 0.00}]}],
     "filed": {"paye": 0.00, "student_loan": 0.00, "kiwisaver_employee": 0.00,
               "kiwisaver_employer_net": 0.00, "esct": 0.00},
     "paid": 0.00}

Examples:
    python3 payroll.py --example
    python3 payroll.py pay --date 2026-04-09 --code "M SL" --frequency weekly --gross 600
    python3 payroll.py review < payroll.json
"""

import argparse
import json
import sys
from datetime import date
from decimal import ROUND_DOWN, Decimal

CENT = Decimal("0.01")
ROUNDING_TOLERANCE = Decimal("0.01")
PERIODS = {"weekly": 52, "fortnightly": 26, "four-weekly": 13, "monthly": 12}
SECONDARY_CODES = {"SB", "S", "SH", "ST", "SA"}
COMPONENTS = [
    "paye",
    "student_loan",
    "kiwisaver_employee",
    "kiwisaver_employer_net",
    "esct",
]
COMPONENT_LABELS = {
    "paye": "PAYE (including ACC earners' levy)",
    "student_loan": "Student loan",
    "kiwisaver_employee": "KiwiSaver employee deduction",
    "kiwisaver_employer_net": "KiwiSaver employer contribution (net of ESCT)",
    "esct": "ESCT",
}

TAX_BANDS = [  # (upper limit of annual income, rate, amount subtracted), from 1 April 2025
    (15600, "0.105", "0"),
    (53500, "0.175", "1092.00"),
    (78100, "0.30", "7779.50"),
    (180000, "0.33", "10122.50"),
    (None, "0.39", "20922.50"),
]
SECONDARY_RATES = {
    "SB": "0.105",
    "S": "0.175",
    "SH": "0.30",
    "ST": "0.33",
    "SA": "0.39",
    "ND": "0.45",
}
ESCT_BANDS = [
    (18720, "0.105"),
    (64200, "0.175"),
    (93720, "0.30"),
    (216000, "0.33"),
    (None, "0.39"),
]
STUDENT_LOAN_PERIOD = {
    "weekly": "464",
    "fortnightly": "928",
    "four-weekly": "1856",
    "monthly": "2010.66",
}
IETC = {"from": 24000, "full_to": 66000, "to": 70000, "amount": "520", "abate": "0.13"}

RATES = {
    "2025-26": {
        "start": date(2025, 4, 1),
        "end": date(2026, 3, 31),
        "levy_rate": "0.0167",
        "levy_max_earnings": 152790,
        "levy_max": "2551.59",
        "kiwisaver_default": "3",
        "employer_minimum": "3",
    },
    "2026-27": {
        "start": date(2026, 4, 1),
        "end": date(2027, 3, 31),
        "levy_rate": "0.0175",
        "levy_max_earnings": 156641,
        "levy_max": "2741.22",
        "kiwisaver_default": "3.5",
        "employer_minimum": "3.5",
    },
}


class PayrollError(Exception):
    """The input cannot be checked: a missing field, an unknown code, or no rates for a date."""


def cents_truncate(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_DOWN)


def dollars_truncate(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("1"), rounding=ROUND_DOWN)


def money(value) -> Decimal:
    return Decimal(str(value if value is not None else 0))


def money_text(amount: Decimal) -> str:
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def year_for(pay_date: date) -> str:
    for year, rates in RATES.items():
        if rates["start"] <= pay_date <= rates["end"]:
            return year
    raise PayrollError(
        f"no rates for a pay dated {pay_date.isoformat()}; covered: {', '.join(RATES)}"
    )


def esct_rate_for(threshold_amount: Decimal) -> Decimal:
    for upper, rate in ESCT_BANDS:
        if upper is None or threshold_amount <= upper:
            return Decimal(rate)
    raise AssertionError("unreachable")


def levy_annual(earnings: Decimal, year: str) -> Decimal:
    rates = RATES[year]
    if earnings >= rates["levy_max_earnings"]:
        return Decimal(rates["levy_max"])
    return cents_truncate(earnings * Decimal(rates["levy_rate"]))


def code_parse(code: str) -> tuple[str, bool]:
    parts = code.upper().replace("SL", " SL").split()
    return parts[0], "SL" in parts[1:]


def paye_for(code: str, frequency: str, gross: Decimal, year: str) -> Decimal:
    base, _ = code_parse(code)
    rates = RATES[year]
    if base in SECONDARY_RATES:
        rate = Decimal(SECONDARY_RATES[base]) + Decimal(rates["levy_rate"])
        return cents_truncate(dollars_truncate(gross) * rate)
    if base not in {"M", "ME"}:
        raise PayrollError(
            f"tax code {code!r} is not recomputed (tailored, CAE, EDW, NSW or WT)"
        )

    periods = PERIODS[frequency]
    annual = dollars_truncate(gross * periods)
    tax = Decimal(0)
    for upper, rate, subtract in TAX_BANDS:
        if upper is None or annual <= upper:
            tax = annual * Decimal(rate) - Decimal(subtract)
            break
    if annual < rates["levy_max_earnings"]:
        levy = annual * Decimal(rates["levy_rate"])
    else:
        levy = Decimal(rates["levy_max"])
    credit = Decimal(0)
    if base == "ME" and IETC["from"] <= annual < IETC["to"]:
        credit = Decimal(IETC["amount"])
        if annual > IETC["full_to"]:
            credit -= (annual - IETC["full_to"]) * Decimal(IETC["abate"])
    weekly = cents_truncate(max(tax + levy - credit, Decimal(0)) / 52)
    return weekly if periods == 52 else cents_truncate(weekly * 52 / periods)


def student_loan_for(code: str, frequency: str, gross: Decimal) -> Decimal:
    base, student_loan = code_parse(code)
    if not student_loan:
        return Decimal(0)
    pay = dollars_truncate(gross)
    if base in SECONDARY_CODES:
        return cents_truncate(pay * Decimal("0.12"))
    threshold = Decimal(STUDENT_LOAN_PERIOD[frequency])
    return (
        cents_truncate((pay - threshold) * Decimal("0.12"))
        if pay > threshold
        else Decimal(0)
    )


def pay_expected(employee: dict, pay: dict) -> dict:
    pay_date = date.fromisoformat(pay["date"])
    year = year_for(pay_date)
    gross = money(pay.get("gross"))
    frequency = employee.get("frequency", "")
    if frequency not in PERIODS:
        raise PayrollError(
            f"{employee.get('name', '?')}: frequency must be one of {', '.join(PERIODS)}"
        )
    code = employee.get("tax_code", "")
    expected = {
        "year": year,
        "paye": paye_for(code, frequency, gross, year),
        "student_loan": student_loan_for(code, frequency, gross),
        "kiwisaver_employee": Decimal(0),
        "kiwisaver_employer_net": Decimal(0),
        "esct": Decimal(0),
        "esct_rate_estimated": False,
    }

    member_rate = employee.get("kiwisaver_rate")
    if member_rate is None:
        return expected
    if member_rate == "default":
        member_rate = RATES[year]["kiwisaver_default"]
    employer_rate = employee.get("employer_rate", RATES[year]["employer_minimum"])
    expected["kiwisaver_employee"] = cents_truncate(gross * money(member_rate) / 100)

    contribution = cents_truncate(gross * money(employer_rate) / 100)
    if employee.get("esct_rate") is not None:
        esct_rate = money(employee["esct_rate"]) / 100
    elif employee.get("esct_threshold_amount") is not None:
        esct_rate = esct_rate_for(money(employee["esct_threshold_amount"]))
    else:
        esct_rate = esct_rate_for(
            gross * PERIODS[frequency] + contribution * PERIODS[frequency]
        )
        expected["esct_rate_estimated"] = True
    esct = cents_truncate(dollars_truncate(contribution) * esct_rate)
    expected["esct"] = esct
    expected["kiwisaver_employer_net"] = contribution - esct
    return expected


def review(data: dict) -> dict:
    findings, notes = [], []
    deducted = {c: Decimal(0) for c in COMPONENTS}
    rounding_ignored = 0
    pay_dates = []
    years = set()

    for employee in data.get("employees", []):
        name = employee.get("name", "?")
        differences = {
            c: {"deducted": Decimal(0), "expected": Decimal(0), "pays": 0}
            for c in COMPONENTS
        }
        base, _ = code_parse(employee.get("tax_code", "?"))
        if base == "ND":
            findings.append(
                {
                    "employee": name,
                    "component": "Tax code",
                    "money_at_stake": "$0.00",
                    "detail": "On the non-notified rate (ND). Ask for a completed IR330.",
                }
            )
        estimated = False
        unchecked = None
        for pay in employee.get("pays", []):
            pay_dates.append(pay["date"])
            for component in COMPONENTS:
                deducted[component] += money(pay.get(component))
            if unchecked:
                continue
            try:
                expected = pay_expected(employee, pay)
            except PayrollError as error:
                unchecked = str(error)
                findings.append(
                    {
                        "employee": name,
                        "component": "Not recomputed",
                        "money_at_stake": "not checked",
                        "detail": unchecked,
                    }
                )
                continue
            years.add(expected["year"])
            estimated = estimated or expected["esct_rate_estimated"]
            for component in COMPONENTS:
                actual = money(pay.get(component))
                gap = actual - expected[component]
                if abs(gap) <= ROUNDING_TOLERANCE:
                    rounding_ignored += gap != 0
                    continue
                row = differences[component]
                row["deducted"] += actual
                row["expected"] += expected[component]
                row["pays"] += 1
        if estimated:
            notes.append(
                f"{name}: no ESCT rate was given, so it was estimated from the pay rate. "
                "Confirm it from last year's salary and employer contributions."
            )
        for component, row in differences.items():
            if not row["pays"]:
                continue
            gap = row["deducted"] - row["expected"]
            findings.append(
                {
                    "employee": name,
                    "component": COMPONENT_LABELS[component],
                    "pays": row["pays"],
                    "deducted": money_text(row["deducted"]),
                    "expected": money_text(row["expected"]),
                    "difference": money_text(gap),
                    "direction": "under-deducted" if gap < 0 else "over-deducted",
                    "money_at_stake": money_text(abs(gap)),
                    "sort": abs(gap),
                }
            )

    findings.sort(key=lambda f: f.get("sort", Decimal(0)), reverse=True)
    for finding in findings:
        finding.pop("sort", None)

    filed = data.get("filed") or {}
    reconciliation = []
    for component in COMPONENTS:
        row = {
            "component": COMPONENT_LABELS[component],
            "deducted": money_text(deducted[component]),
        }
        if component in filed:
            row["filed"] = money_text(money(filed[component]))
            row["deducted_minus_filed"] = money_text(
                deducted[component] - money(filed[component])
            )
        reconciliation.append(row)
    total_deducted = sum(deducted.values(), Decimal(0))
    total_row = {
        "component": "Total due to Inland Revenue",
        "deducted": money_text(total_deducted),
    }
    if filed:
        total_filed = sum((money(filed.get(c)) for c in COMPONENTS), Decimal(0))
        total_row["filed"] = money_text(total_filed)
        total_row["deducted_minus_filed"] = money_text(total_deducted - total_filed)
    if data.get("paid") is not None:
        total_row["paid"] = money_text(money(data["paid"]))
        compare_to = total_filed if filed else total_deducted
        total_row["filed_minus_paid" if filed else "deducted_minus_paid"] = money_text(
            compare_to - money(data["paid"])
        )
    reconciliation.append(total_row)

    notes.append(
        f"Differences of {money_text(ROUNDING_TOLERANCE)} or less in a pay are treated as rounding "
        f"({rounding_ignored} ignored): IRD's guides round where its specification truncates."
    )
    notes.append(
        "Not recomputed: tailored tax codes, special deduction rates, lump sums, bonuses, "
        "extra pays and child support."
    )
    return {
        "employer": data.get("employer", ""),
        "pays_from": min(pay_dates) if pay_dates else None,
        "pays_to": max(pay_dates) if pay_dates else None,
        "tax_years": sorted(years),
        "findings": findings,
        "reconciliation": reconciliation,
        "notes": notes,
    }


EXAMPLE = {
    "employer": "Example Bakery Ltd",
    "employees": [
        {
            "name": "Aroha",
            "tax_code": "M SL",
            "frequency": "fortnightly",
            "kiwisaver_rate": "default",
            "esct_threshold_amount": 54216,
            "pays": [
                {
                    "date": "2026-04-09",
                    "gross": 2400.00,
                    "paye": 462.78,
                    "student_loan": 176.64,
                    "kiwisaver_employee": 72.00,
                    "kiwisaver_employer_net": 59.40,
                    "esct": 12.60,
                },
                {
                    "date": "2026-04-23",
                    "gross": 2400.00,
                    "paye": 462.78,
                    "student_loan": 176.64,
                    "kiwisaver_employee": 72.00,
                    "kiwisaver_employer_net": 59.40,
                    "esct": 12.60,
                },
            ],
        },
        {
            "name": "Ben",
            "tax_code": "M",
            "frequency": "weekly",
            "kiwisaver_rate": None,
            "pays": [
                {
                    "date": d,
                    "gross": 600.00,
                    "paye": 94.02,
                    "student_loan": 0,
                    "kiwisaver_employee": 0,
                    "kiwisaver_employer_net": 0,
                    "esct": 0,
                }
                for d in (
                    "2026-04-02",
                    "2026-04-09",
                    "2026-04-16",
                    "2026-04-23",
                    "2026-04-30",
                )
            ],
        },
        {
            "name": "Carla",
            "tax_code": "S SL",
            "frequency": "monthly",
            "kiwisaver_rate": 4,
            "esct_rate": 30,
            "pays": [
                {
                    "date": "2026-04-30",
                    "gross": 1500.00,
                    "paye": 288.75,
                    "student_loan": 0.00,
                    "kiwisaver_employee": 60.00,
                    "kiwisaver_employer_net": 36.75,
                    "esct": 15.75,
                }
            ],
        },
    ],
    "filed": {
        "paye": 1590.39,
        "student_loan": 353.28,
        "kiwisaver_employee": 204.00,
        "kiwisaver_employer_net": 155.55,
        "esct": 40.95,
    },
    "paid": 2300.00,
}


def json_default(value):
    if isinstance(value, Decimal):
        return money_text(value)
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("\n\n", 1)[1],
    )
    parser.add_argument(
        "--example", action="store_true", help="review a worked example"
    )
    commands = parser.add_subparsers(dest="command")

    commands.add_parser("review", help="review a payroll from JSON on stdin")

    one = commands.add_parser("pay", help="recompute one pay")
    one.add_argument("--date", required=True, help="pay date, YYYY-MM-DD")
    one.add_argument("--code", required=True, help='tax code, e.g. "M", "ME SL", "S"')
    one.add_argument("--frequency", required=True, choices=list(PERIODS))
    one.add_argument("--gross", required=True, help="gross pay for the period")
    one.add_argument("--kiwisaver-rate", help='employee rate in percent, or "default"')
    one.add_argument(
        "--employer-rate", help="employer rate in percent (default: the minimum)"
    )
    one.add_argument("--esct-rate", help="ESCT rate in percent")
    one.add_argument(
        "--esct-threshold-amount", help="last year's salary plus employer contributions"
    )

    esct = commands.add_parser("esct", help="ESCT rate for a threshold amount")
    esct.add_argument("--threshold-amount", required=True)

    levy = commands.add_parser("levy", help="annual ACC earners' levy")
    levy.add_argument("--earnings", required=True, help="the year's liable earnings")
    levy.add_argument("--year", default="2026-27", choices=list(RATES))

    rates = commands.add_parser("rates", help="print the rate table")
    rates.add_argument("--year", default="2026-27", choices=list(RATES))

    args = parser.parse_args()
    try:
        if args.example:
            result = {"input": EXAMPLE, "review": review(EXAMPLE)}
        elif args.command == "review":
            result = review(json.load(sys.stdin))
        elif args.command == "pay":
            employee = {
                "name": "pay",
                "tax_code": args.code,
                "frequency": args.frequency,
                "kiwisaver_rate": args.kiwisaver_rate,
            }
            if args.employer_rate:
                employee["employer_rate"] = args.employer_rate
            if args.esct_rate:
                employee["esct_rate"] = args.esct_rate
            if args.esct_threshold_amount:
                employee["esct_threshold_amount"] = args.esct_threshold_amount
            result = pay_expected(employee, {"date": args.date, "gross": args.gross})
        elif args.command == "esct":
            result = {
                "esct_rate_percent": str(
                    (esct_rate_for(money(args.threshold_amount)) * 100).quantize(
                        Decimal("0.1")
                    )
                )
            }
        elif args.command == "levy":
            result = {
                "year": args.year,
                "levy": levy_annual(money(args.earnings), args.year),
            }
        elif args.command == "rates":
            result = {
                "year": args.year,
                **RATES[args.year],
                "tax_bands": TAX_BANDS,
                "secondary_rates": SECONDARY_RATES,
                "esct_bands": ESCT_BANDS,
                "student_loan_period_thresholds": STUDENT_LOAN_PERIOD,
                "ietc": IETC,
            }
        else:
            parser.print_help()
            return 1
    except (PayrollError, KeyError, ValueError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2
    print(
        json.dumps(
            result,
            indent=2,
            default=json_default,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
