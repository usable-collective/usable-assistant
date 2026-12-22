#!/usr/bin/env python3
"""Merge the spending-check `execute` results for a period read in parts, and answer from them.

    python3 spend_groups.py aug.json sep.json
    python3 spend_groups.py --now 2026-07,2026-08,2026-09 --before 2026-04,2026-05,2026-06 *.json
    python3 spend_groups.py --example

Each file is one `execute` result from the skill, run over part of the window: an object with
`payees`, `accounts` and `totals`, as the skill's code builds them. A payee is
[name, biggest payment, {month: [payments, total]}]. Money is positive, and every figure is a
payment out of the business with moves between its own accounts already left out.

--now is the months asked about and --before the same number of months just before them, each as
YYYY-MM, comma-separated. Left out, --now is the latest month in the files and --before the one
before it.

Prints the answer the skill's code gives when everything fits in one `execute`: money out each
month, the biggest five payees and the accounts the money went to in the period, the payees that
changed most against the months before, and the payments made once in every month at much the same
amount (within 10%), which are likely subscriptions.
"""

import argparse
import json
import sys
from datetime import date, timedelta

TOP_PAYEES = 5
TOP_ACCOUNTS = 8
TOP_CHANGES = 4
RECURRING_SPREAD = 1.1

EXAMPLE = [
    {
        "totals": {"2026-08": 1000.00},
        "payees": {
            "spark": ["Spark NZ", 95.00, {"2026-08": [1, 95.00]}],
            "bunnings": ["Bunnings", 212.40, {"2026-08": [2, 308.55]}],
            "xero": ["Xero", 75.00, {"2026-08": [1, 75.00]}],
            "inland": ["Inland Revenue", 521.45, {"2026-08": [1, 521.45]}],
        },
        "accounts": {
            "2026-08|Telephone|EXPENSE": 95.00,
            "2026-08|Repairs|EXPENSE": 308.55,
            "2026-08|Subscriptions|EXPENSE": 75.00,
            "2026-08|Tax - GST|LIABILITY": 521.45,
        },
    },
    {
        "totals": {"2026-09": 1394.10},
        "payees": {
            "spark": ["Spark NZ", 95.00, {"2026-09": [1, 95.00]}],
            "bunnings": ["Bunnings", 430.00, {"2026-09": [1, 430.00]}],
            "xero": ["Xero", 78.00, {"2026-09": [1, 78.00]}],
            "z energy": ["Z Energy", 301.20, {"2026-09": [3, 791.10]}],
        },
        "accounts": {
            "2026-09|Telephone|EXPENSE": 95.00,
            "2026-09|Repairs|EXPENSE": 430.00,
            "2026-09|Subscriptions|EXPENSE": 78.00,
            "2026-09|Motor Vehicle|EXPENSE": 791.10,
        },
    },
]


def payee_read(payee) -> tuple[str, float, dict]:
    """A payee as the skill returns it: a list, or the dict its code keeps while running."""
    if isinstance(payee, dict):
        return payee.get("name", ""), payee.get("big", 0), payee.get("months") or {}
    name, big, months = payee
    return name, big, months or {}


def parts_merge(parts: list[dict]) -> tuple[dict, dict, dict]:
    """Add the parts together: a payee's payments and total per month, each account's total."""
    payees, accounts, totals = {}, {}, {}
    for part in parts:
        for month, amount in (part.get("totals") or {}).items():
            totals[month] = round(totals.get(month, 0) + amount, 2)
        for key, amount in (part.get("accounts") or {}).items():
            accounts[key] = round(accounts.get(key, 0) + amount, 2)
        for key, payee in (part.get("payees") or {}).items():
            name, big, months = payee_read(payee)
            merged = payees.setdefault(key, {"name": name, "big": 0, "months": {}})
            if big > merged["big"]:
                merged["name"], merged["big"] = name, big
            for month, (count, amount) in months.items():
                was = merged["months"].get(month, [0, 0])
                merged["months"][month] = [was[0] + count, round(was[1] + amount, 2)]
    return payees, accounts, totals


def total(payee: dict, months: list[str]) -> float:
    return round(sum(payee["months"].get(m, [0, 0])[1] for m in months), 2)


def count(payee: dict, months: list[str]) -> int:
    return sum(payee["months"].get(m, [0, 0])[0] for m in months)


def recurs(payee: dict, months: list[str]) -> bool:
    """Paid once in every month of the window, each time within 10% of the others."""
    seen = payee["months"]
    if sorted(seen) != sorted(months) or any(n != 1 for n, _ in seen.values()):
        return False
    amounts = [t for _, t in seen.values()]
    return max(amounts) <= RECURRING_SPREAD * min(amounts)


def answer_build(
    payees: dict, accounts: dict, totals: dict, now: list[str], before: list[str]
) -> dict:
    ps = list(payees.values())
    by_account = {}
    for key, amount in accounts.items():
        month, name, kind = key.split("|")
        if month in now:
            by_account[(name, kind)] = round(
                by_account.get((name, kind), 0) + amount, 2
            )
    out_now = round(sum(totals.get(m, 0) for m in now), 2)
    out_before = round(sum(totals.get(m, 0) for m in before), 2)
    recurring = sorted(
        [(p["name"], total(p, now[-1:])) for p in ps if recurs(p, before + now)],
        key=lambda r: -r[1],
    )
    return {
        "by_month": {m: totals[m] for m in before + now if m in totals},
        "out_now": out_now,
        "out_before": out_before,
        "change": round(out_now - out_before, 2),
        "payments": sum(count(p, now) for p in ps),
        "top": [
            (p["name"], total(p, now), count(p, now))
            for p in sorted(ps, key=lambda p: -total(p, now))
            if total(p, now)
        ][:TOP_PAYEES],
        "accounts": sorted(
            [(name, kind, amount) for (name, kind), amount in by_account.items()],
            key=lambda a: -a[2],
        )[:TOP_ACCOUNTS],
        "changes": [
            (
                p["name"],
                total(p, before),
                total(p, now),
                round(total(p, now) - total(p, before), 2),
            )
            for p in sorted(ps, key=lambda p: -abs(total(p, now) - total(p, before)))
            if total(p, now) != total(p, before)
        ][:TOP_CHANGES],
        "recurring": recurring,
        "recurring_month": round(sum(amount for _, amount in recurring), 2),
    }


def month_before(month: str) -> str:
    year, number = (int(x) for x in month.split("-"))
    return (date(year, number, 1) - timedelta(days=1)).strftime("%Y-%m")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "paths", nargs="*", help="the execute results, one JSON file each"
    )
    parser.add_argument(
        "--now", help="the months asked about, YYYY-MM, comma-separated"
    )
    parser.add_argument(
        "--before", help="the months to compare with, YYYY-MM, comma-separated"
    )
    parser.add_argument("--example", action="store_true", help="run a worked example")
    args = parser.parse_args()

    if args.example:
        parts = EXAMPLE
    elif args.paths:
        parts = []
        for path in args.paths:
            with open(path, encoding="utf-8") as handle:
                parts.append(json.load(handle))
    else:
        parser.error("give the execute results as JSON files, or --example")

    payees, accounts, totals = parts_merge(parts)
    if not totals:
        print(json.dumps({"error": "no payments in these results"}))
        return 1
    now = args.now.split(",") if args.now else [max(totals)]
    before = args.before.split(",") if args.before else [month_before(now[0])]
    print(json.dumps(answer_build(payees, accounts, totals, now, before), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
