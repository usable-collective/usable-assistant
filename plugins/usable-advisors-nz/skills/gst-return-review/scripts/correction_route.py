#!/usr/bin/env python3
"""Say whether a mistake in a filed GST return may be fixed in the next return, under IRD's limits.

    python3 correction_route.py --difference 1450.00 --output-tax 92000.00
    python3 correction_route.py --example

--difference is the tax difference the mistakes caused, either sign: in Usable, the
`amount_total` of gst_return_filed_diff. --output-tax is the GST output tax of the return period
that holds the mistakes: in Usable, that return's `sales.amount_gst_tax`.

The limits are IRD's, from https://www.ird.govt.nz/managing-my-tax/fixing-mistakes-in-my-return
(page updated 4 Jun 2026), as at 15 Oct 2026. The result is a draft for the accountant to check.
"""

import argparse
import json
import sys
from decimal import ROUND_HALF_UP, Decimal

LIMIT_FLAT = Decimal("1000.00")
LIMIT_CAP = Decimal("10000.00")
LIMIT_SHARE = Decimal("0.02")
CONDITION = "Only if the correction is not being made in the next return mainly to delay paying tax."

EXAMPLES = [
    {"difference": "-640.25", "output_tax": "18500.00"},
    {"difference": "1450.00", "output_tax": "92000.00"},
    {"difference": "2600.00", "output_tax": "92000.00"},
]


def cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def route(difference: Decimal, output_tax: Decimal) -> dict:
    size = abs(difference)
    limit_share = cents(min(LIMIT_CAP, LIMIT_SHARE * abs(output_tax)))

    if size <= LIMIT_FLAT:
        result, reason = (
            "next_return",
            f"The tax difference is {LIMIT_FLAT:,.2f} or less.",
        )
    elif size <= limit_share:
        result, reason = (
            "next_return",
            f"The tax difference is within the lower of {LIMIT_CAP:,.2f} and 2% of output tax ({limit_share:,.2f}).",
        )
    else:
        result, reason = (
            "amend",
            "Over both limits: fix the original return in myIR, or ask Inland Revenue to change it. "
            "Telling Inland Revenue first is a voluntary disclosure.",
        )

    return {
        "difference": f"{cents(difference):.2f}",
        "output_tax": f"{cents(output_tax):.2f}",
        "limit_flat": f"{LIMIT_FLAT:.2f}",
        "limit_share": f"{limit_share:.2f}",
        "route": result,
        "reason": reason,
        "condition": CONDITION,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--difference",
        help="tax difference the mistakes caused, in dollars, either sign",
    )
    parser.add_argument(
        "--output-tax",
        help="GST output tax of the return period with the mistakes, in dollars",
    )
    parser.add_argument(
        "--example", action="store_true", help="run three worked examples"
    )
    args = parser.parse_args()

    if args.example:
        results = [
            route(Decimal(e["difference"]), Decimal(e["output_tax"])) for e in EXAMPLES
        ]
        print(json.dumps(results, indent=2))
        return 0

    if args.difference is None or args.output_tax is None:
        parser.error("give --difference and --output-tax, or --example")

    print(
        json.dumps(route(Decimal(args.difference), Decimal(args.output_tax)), indent=2)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
