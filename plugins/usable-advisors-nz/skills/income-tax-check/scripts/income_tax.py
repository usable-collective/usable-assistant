#!/usr/bin/env python3
"""Work a New Zealand IR3 (individual) or IR4 (company) income tax computation through to
residual income tax (RIT), in the order IRD's own return worksheets use.

Input is JSON, from a file named on the command line or from stdin. Output is JSON, or a
line-by-line layout with --text. The rates are the ones set out, with their IRD sources, in
references/rates.md; keep the two in step.

    python3 scripts/income_tax.py figures.json
    python3 scripts/income_tax.py --text < figures.json
    python3 scripts/income_tax.py --example

Fields (amounts in dollars; every one but `return`, `year` and `taxable_income` defaults to 0):

  return              "IR3" or "IR4"
  year                the income year, named by the 31 March it ends on (2026 = 1 Apr 2025 to 31 Mar 2026)
  taxable_income      taxable income for the year; a loss is taxed at nil
  overseas_tax_paid   overseas tax that may be claimed, after the per-source limit worked on the IR1261
  imputation_credits  New Zealand imputation credits on dividends received
  provisional_tax_paid

  IR3 only:
  net_income          income after expenses, before losses brought forward; used for the IETC
                      (defaults to taxable_income)
  ietc_months         whole months the person met the IETC conditions (the accountant decides)
  imputation_credits_brought_forward
  pie_tax_to_pay      a PIE calculation outcome that is tax to pay
  pie_tax_overpaid    a PIE calculation outcome that is overpaid PIE tax
  tax_deducted        PAYE less ACC earners' levy ("total tax deducted" on the summary of income)
  schedular_tax, rwt_interest, rwt_dividends, maori_authority_credits, trustee_tax,
  partnership_credits, ltc_credits, aim_credit

  IR4 only:
  schedular_tax, rwt_interest (RWT and NRWT), rwt_dividends, maori_authority_credits,
  partnership_estate_trust_credits, rlwt_credit
"""

import argparse
import json
import sys
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0")

# Bands as (top of band, rate); None is the open top band. Sources: references/rates.md.
BANDS_2022_TO_2024 = [
    (Decimal("14000"), Decimal("0.105")),
    (Decimal("48000"), Decimal("0.175")),
    (Decimal("70000"), Decimal("0.30")),
    (Decimal("180000"), Decimal("0.33")),
    (None, Decimal("0.39")),
]
BANDS_2025_COMPOSITE = [
    (Decimal("14000"), Decimal("0.105")),
    (Decimal("15600"), Decimal("0.1282")),
    (Decimal("48000"), Decimal("0.175")),
    (Decimal("53500"), Decimal("0.2164")),
    (Decimal("70000"), Decimal("0.30")),
    (Decimal("78100"), Decimal("0.3099")),
    (Decimal("180000"), Decimal("0.33")),
    (None, Decimal("0.39")),
]
BANDS_FROM_2026 = [
    (Decimal("15600"), Decimal("0.105")),
    (Decimal("53500"), Decimal("0.175")),
    (Decimal("78100"), Decimal("0.30")),
    (Decimal("180000"), Decimal("0.33")),
    (None, Decimal("0.39")),
]
BANDS_BY_YEAR = {
    2022: ("rates from 1 Apr 2021 (TO CONFIRM for this year)", BANDS_2022_TO_2024),
    2023: ("rates from 1 Apr 2021 (TO CONFIRM for this year)", BANDS_2022_TO_2024),
    2024: ("rates from 1 Apr 2021", BANDS_2022_TO_2024),
    2025: ("2024-25 composite rates", BANDS_2025_COMPOSITE),
    2026: ("rates from 1 Apr 2025", BANDS_FROM_2026),
    2027: (
        "rates from 1 Apr 2025 (TO CONFIRM: 2026-27 annual rates not yet enacted)",
        BANDS_FROM_2026,
    ),
}

RATE_COMPANY = Decimal("0.28")

# The IETC: $520 a year, abating by 13 cents a dollar of net income over the threshold. 2024-25
# splits at 31 July 2024: 121 days under the $44,000 threshold and 244 under $66,000.
IETC_MAX = Decimal("520")
IETC_ABATEMENT = Decimal("0.13")
IETC_INCOME_MIN = Decimal("24000")
IETC_PERIODS_BY_YEAR = {
    2022: [(Decimal("44000"), Decimal(1))],
    2023: [(Decimal("44000"), Decimal(1))],
    2024: [(Decimal("44000"), Decimal(1))],
    2025: [
        (Decimal("44000"), Decimal(121) / Decimal(365)),
        (Decimal("66000"), Decimal(244) / Decimal(365)),
    ],
    2026: [(Decimal("66000"), Decimal(1))],
    2027: [(Decimal("66000"), Decimal(1))],
}

PROVISIONAL_TAX_THRESHOLD = Decimal("5000")

CREDITS_REFUNDABLE = {
    "IR3": [
        ("tax_deducted", "PAYE (less ACC earners' levy)"),
        ("schedular_tax", "Schedular payment tax"),
        ("rwt_interest", "RWT on interest"),
        ("rwt_dividends", "RWT on dividends"),
        ("maori_authority_credits", "Māori authority credits"),
        ("trustee_tax", "Tax paid by trustees"),
        ("partnership_credits", "Partnership tax credits"),
        ("ltc_credits", "Look-through company tax credits"),
        ("aim_credit", "Shareholder AIM tax credit"),
    ],
    "IR4": [
        ("schedular_tax", "Schedular payment tax"),
        ("rwt_interest", "RWT and NRWT on interest"),
        ("rwt_dividends", "RWT on dividends"),
        ("maori_authority_credits", "Māori authority credits"),
        (
            "partnership_estate_trust_credits",
            "Partnership, estate or trust tax credits",
        ),
        ("rlwt_credit", "RLWT credit"),
    ],
}
FIELDS_COMMON = {
    "return",
    "year",
    "taxable_income",
    "overseas_tax_paid",
    "imputation_credits",
    "provisional_tax_paid",
}
FIELDS_IR3 = {
    "net_income",
    "ietc_months",
    "imputation_credits_brought_forward",
    "pie_tax_to_pay",
    "pie_tax_overpaid",
}

EXAMPLES = [
    # Inland Revenue's own example in Provisional tax - IR289 (April 2025): RIT $9,595.32.
    {"return": "IR3", "year": 2025, "taxable_income": 62400, "tax_deducted": 1610},
    {
        "return": "IR4",
        "year": 2026,
        "taxable_income": 150000,
        "imputation_credits": 2000,
        "rwt_interest": 300,
        "provisional_tax_paid": 30000,
    },
]


class InputError(Exception):
    """The figures cannot be computed as given; the message says which and why."""


def cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def money(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def amount_read(
    figures: dict, field: str, *, negative_allowed: bool = False
) -> Decimal:
    raw = figures.get(field, 0)
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        raise InputError(f"`{field}` must be a number")
    try:
        value = Decimal(str(raw))
    except ArithmeticError as error:
        raise InputError(f"`{field}` must be a number, not {raw!r}") from error
    if value < 0 and not negative_allowed:
        raise InputError(f"`{field}` cannot be negative")
    return value


def figures_check(figures: dict) -> tuple[str, int]:
    kind = figures.get("return")
    if kind not in CREDITS_REFUNDABLE:
        raise InputError('`return` must be "IR3" or "IR4"')
    year = figures.get("year")
    if year not in BANDS_BY_YEAR:
        raise InputError(
            f"`year` {year!r} has no rates here; the script holds {min(BANDS_BY_YEAR)} to {max(BANDS_BY_YEAR)}. "
            "Add the year to references/rates.md and this script from IRD's pages first."
        )
    if "taxable_income" not in figures:
        raise InputError("`taxable_income` is required")

    allowed = FIELDS_COMMON | {field for field, _ in CREDITS_REFUNDABLE[kind]}
    if kind == "IR3":
        allowed |= FIELDS_IR3
    unknown = sorted(set(figures) - allowed)
    if unknown:
        raise InputError(f"{kind} does not take {', '.join(unknown)}")

    months = figures.get("ietc_months", 0)
    if not isinstance(months, int) or isinstance(months, bool) or not 0 <= months <= 12:
        raise InputError("`ietc_months` must be a whole number from 0 to 12")
    return kind, year


def bands_tax(income: Decimal, bands: list) -> tuple[Decimal, list]:
    workings = []
    tax = ZERO
    floor = ZERO
    for top, rate in bands:
        if income <= floor:
            break
        band_top = income if top is None else min(income, top)
        taxed = band_top - floor
        band_tax = taxed * rate
        tax += band_tax
        workings.append(
            {
                "from": float(floor),
                "to": float(band_top),
                "rate": f"{float(rate * 100):g}%",
                "tax": float(cents(band_tax)),
            }
        )
        if top is None:
            break
        floor = top
    return cents(tax), workings


def ietc_entitlement(year: int, net_income: Decimal, months: int) -> Decimal:
    """IRD's monthly table truncates to the cent (2 months is $86.66, not $86.67), so this does too."""
    if months == 0 or net_income < IETC_INCOME_MIN:
        return ZERO
    annual = ZERO
    for threshold, share in IETC_PERIODS_BY_YEAR[year]:
        excess_dollars = max(ZERO, net_income - threshold).to_integral_value(
            rounding=ROUND_DOWN
        )
        annual += max(ZERO, IETC_MAX - excess_dollars * IETC_ABATEMENT) * share
    return (annual * months / 12).quantize(CENT, rounding=ROUND_DOWN)


def line(lines: list, label: str, value: Decimal, **extra) -> None:
    lines.append({"line": label, "amount": float(value), **extra})


def compute(figures: dict) -> dict:
    kind, year = figures_check(figures)
    taxable_income = amount_read(figures, "taxable_income", negative_allowed=True)
    rates_label, bands = BANDS_BY_YEAR[year]
    notes = []
    lines = []
    carried = {}

    if taxable_income != taxable_income.to_integral_value():
        notes.append(
            "IRD's return takes taxable income in whole dollars; this one has cents."
        )
    if taxable_income < 0:
        notes.append(
            "Taxable income is a loss, so tax is nil. Losses carried forward are outside this script."
        )

    line(lines, "Taxable income", taxable_income)
    income_taxed = max(ZERO, taxable_income)

    if kind == "IR3":
        tax, workings = bands_tax(income_taxed, bands)
        rates_used = f"Individual {rates_label}"
        line(lines, "Tax on taxable income", tax, bands=workings)
        pie_tax_to_pay = amount_read(figures, "pie_tax_to_pay")
        if pie_tax_to_pay:
            tax += pie_tax_to_pay
            line(lines, "Plus PIE tax to pay", pie_tax_to_pay)
            line(lines, "Tax on taxable income, with PIE", tax)

        net_income = (
            amount_read(figures, "net_income", negative_allowed=True)
            if "net_income" in figures
            else taxable_income
        )
        ietc = ietc_entitlement(year, net_income, figures.get("ietc_months", 0))
        ietc_used = min(ietc, tax)
        remaining = tax - ietc_used
        line(
            lines,
            "Less independent earner tax credit",
            ietc_used,
            entitlement=float(ietc),
        )
        if ietc_used < ietc:
            notes.append(
                f"IETC of {money(ietc - ietc_used)} is more than the tax left and is not used."
            )
    else:
        tax = cents(income_taxed * RATE_COMPANY)
        rates_used = "Company rate 28%"
        line(lines, "Tax on taxable income at 28%", tax)
        remaining = tax

    overseas = amount_read(figures, "overseas_tax_paid")
    overseas_used = min(overseas, remaining)
    remaining -= overseas_used
    line(lines, "Less overseas tax paid", overseas_used)
    if overseas_used < overseas:
        carried["overseas_tax_not_used"] = float(overseas - overseas_used)

    imputation = amount_read(figures, "imputation_credits")
    if kind == "IR3":
        imputation += amount_read(figures, "imputation_credits_brought_forward")
    imputation_used = min(imputation, remaining)
    imputation_excess = imputation - imputation_used
    line(lines, "Less imputation credits", imputation_used)
    if imputation_excess:
        carried["excess_imputation_credits"] = float(imputation_excess)
    if imputation_excess and kind == "IR4":
        carried["tax_loss_from_excess_imputation_credits"] = float(
            cents(imputation_excess / RATE_COMPANY)
        )
    remaining -= imputation_used
    line(lines, "Tax after non-refundable credits", remaining)

    refundable = []
    if kind == "IR3":
        refundable.append(
            ("Overpaid PIE tax", amount_read(figures, "pie_tax_overpaid"))
        )
    refundable += [
        (label, amount_read(figures, field))
        for field, label in CREDITS_REFUNDABLE[kind]
    ]
    for label, value in refundable:
        if value:
            line(lines, f"Less {label}", value)
            remaining -= value

    rit = remaining
    line(
        lines,
        "Residual income tax",
        rit,
        side="debit" if rit >= 0 else "credit",
    )

    provisional = amount_read(figures, "provisional_tax_paid")
    line(lines, "Less provisional tax paid", provisional)
    balance = rit - provisional
    line(lines, "Tax to pay" if balance >= 0 else "Refund", abs(balance))

    if rit > PROVISIONAL_TAX_THRESHOLD:
        notes.append(
            "RIT is more than $5,000, the provisional tax threshold for the next income year."
        )

    return {
        "return": kind,
        "year": year,
        "income_year": f"1 Apr {year - 1} to 31 Mar {year}",
        "rates": f"{rates_used}, references/rates.md",
        "lines": lines,
        "residual_income_tax": float(rit),
        "to_pay": float(balance) if balance >= 0 else 0.0,
        "refund": float(-balance) if balance < 0 else 0.0,
        "carried_forward": carried,
        "notes": notes,
    }


def text_render(result: dict) -> str:
    out = [
        f"{result['return']} income tax, year ended 31 Mar {result['year']} ({result['income_year']})",
        f"Rates: {result['rates']}",
        "",
    ]
    for entry in result["lines"]:
        amount = money(Decimal(str(entry["amount"])))
        label = entry["line"]
        if "side" in entry:
            label = f"{label} ({entry['side']})"
        out.append(f"{label:<52}{amount:>16}")
        for band in entry.get("bands", []):
            working = (
                f"  {money(Decimal(str(band['to'] - band['from'])))} at {band['rate']}"
            )
            out.append(f"{working:<52}{money(Decimal(str(band['tax']))):>16}")
    for name, value in result["carried_forward"].items():
        out.append(
            f"Carried forward, {name.replace('_', ' ')}: {money(Decimal(str(value)))}"
        )
    out += [f"Note: {note}" for note in result["notes"]]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Work an IR3 or IR4 income tax computation through to residual income tax.",
        epilog="Fields are listed at the top of this file. Rates and sources: references/rates.md.",
    )
    parser.add_argument("file", nargs="?", help="JSON file of figures (default: stdin)")
    parser.add_argument(
        "--text",
        action="store_true",
        help="print the computation line by line instead of JSON",
    )
    parser.add_argument(
        "--example",
        action="store_true",
        help="run the worked examples (an IR3 and an IR4)",
    )
    args = parser.parse_args()

    if args.example:
        figures_list = EXAMPLES
    else:
        source = open(args.file, encoding="utf-8") if args.file else sys.stdin
        with source:
            figures_list = [json.load(source)]

    try:
        results = [compute(figures) for figures in figures_list]
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    if args.text:
        print("\n\n".join(text_render(result) for result in results))
    else:
        print(
            json.dumps(
                results if args.example else results[0], indent=2, ensure_ascii=False
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
