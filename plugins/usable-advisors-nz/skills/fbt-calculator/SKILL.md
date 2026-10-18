---
name: fbt-calculator
description: Works out New Zealand fringe benefit tax for a quarterly, annual or income year FBT return from the benefits an accountant lists. Covers motor vehicles (cost or tax book value, Investment Boost vehicles, electric and hybrid vehicles), low-interest loans at IRD's prescribed rate, free or discounted goods and services and gift cards against the unclassified benefit limits, and employer contributions to insurance, superannuation and benefit funds. Applies the single rate, the 49.25% alternate rate, or the full, short-form or pooled alternate rate calculation, and adds GST. Gives the FBT payable, the working, the return (IR420, IR421 or IR422) and its due date, and what the accountant should check. Use when an accountant says "work out FBT", "FBT on the work ute", "FBT return for the quarter", "FBT on a shareholder loan" or asks whether the alternate rate saves FBT. Works only on what the accountant provides; a script does the arithmetic.
license: Apache-2.0
compatibility: Needs Python 3.10 or later to run its script. Reads no system; works on what the accountant provides.
metadata:
  usable-title: FBT calculator
  usable-summary: FBT for a quarter or year from the benefits you list, with the working and due date.
  usable-backing: free
  usable-status: draft
  usable-version: '0.2'
---

# Rules for every Usable Assistant skill

## Where data comes from

Use the first source you can reach, and say which one each figure came from.

1. **Usable's MCP server**, when it is connected: a server with the tools `search`, `execute` and
   `skill`. It covers Xero too, for clients whose Xero is connected to Usable.
2. **The product's own MCP server**, such as Xero's, when one is connected.
3. **The browser the accountant is signed in to**, last. Read what is on screen. If a sign-in is
   needed, ask the accountant to do it.
4. **An export or a paste** from the accountant, when none of those is there.

## Rules

- **Read-only.** Never file, pay, send, approve, recode or delete anything, in any product. Prepare
  the work and say what the accountant may want to do; they do it.
- **Never handle a credential.** Do not ask for, type or keep a password, an IRD or bank login, or
  a one-time code.
- **Report the source's figures.** Do not work out a tax figure yourself. Where a skill has a script
  for the arithmetic, run it. If you cannot run code at all, follow the script's steps by hand, show
  every step, and say plainly that the figures were worked by hand and need checking; never send
  the accountant away to run the script. Where two figures disagree, show both.
- **Cite every figure** with the reference that lets the accountant check it: a Usable report or
  transaction id, or the file and row it came from.
- **New Zealand days and dollars.** Dates are New Zealand days, written out ("28 Aug 2026"). Amounts
  are two decimal places with thousands separators ("$1,240.50").
- **Write in New Zealand English**, in every skill and every draft for a client: New Zealand
  spelling (organise, colour, centre, licence as a noun, practise as a verb) and New Zealand terms
  (GST, Inland Revenue, myIR, IR3, IR4).
- **Client data stays here.** Never paste it into another website, tool or search, and never send
  it to gousable.com: fetching a skill sends nothing about the client.
- **Say when a skill is still a draft.** A skill marked `draft` (its `status` in the discovery file,
  in the `skill` tool's answer, or in its own heading) has not yet been signed off by Usable's
  reviewing accountant. End the answer with one line saying so, and that its rates, rules and
  wording may still change, so any rate or threshold it applied should be checked.
- **The accountant decides.** You prepare and check work. Nothing you write is tax advice to their
  client.

# Skill: fbt-calculator 0.2, status draft

# FBT calculator

Work out fringe benefit tax for one FBT return from what the accountant tells you, show every
step, and say what still needs their judgement. The script does the arithmetic; you gather the
facts and write it up.

## What to produce

1. One line: FBT, GST, the total, the return and its due date: "FBT $1,404.92 plus GST $238.62,
   $1,643.54 on the IR420 for 1 Jul to 30 Sep 2026, due 20 Oct 2026."
2. A table of benefits:

   | Employee or pool | Benefit | Taxable value | Working |
   | --- | --- | --- | --- |
   | Aroha | Double-cab ute | $989.44 | 26 ÷ 90 × $68,500.00 × 5% |

3. The unclassified benefit test, if there are any: each employee against the per-employee limit,
   and the all-employee total against $22,500.
4. The rate working: the single rate, or each employee's alternate rate calculation.
5. The figures for each box of the return, as the script gives them.
6. "For you to check": the script's checks, then anything you assumed.
7. One closing line: this is a draft for the accountant, on rules as at the date the script prints.

## 1. Get the facts

This skill works only on what the accountant gives you: a list, a spreadsheet, a payroll or fixed
asset export. Ask for everything missing in one message before running anything:

- The employer, whether it is GST registered, and the return: which quarter, the annual return,
  or an income year (its dates, and whether a tax agent's extension of time applies).
- The rate: single unless they say otherwise. For quarter 4 or a yearly return, whether to run an
  alternate calculation. The full alternate rate needs each employee's cash income for the year
  (for a major shareholder-employee, with dividends and interest from the company), their taxable
  values for quarters 1 to 3, and the FBT assessed in quarters 1 to 3 (excluding GST).
- For each benefit:
  - **Motor vehicle:** cost price or tax book value, GST inclusive or not, whether Investment
    Boost was claimed, fuel type, private use days (one count per quarter for an annual return),
    and any employee contribution.
  - **Loan:** the balances with their dates, or one balance for the period, and interest charged.
  - **Goods, services and gift cards:** the GST-inclusive value and any employee contribution. For
    the $22,500 test, also the previous 3 quarters' total and any benefits from associated persons
    or group companies.
  - **Contributions:** the kind (life, medical or accident insurance, superannuation, a sickness,
    accident or death fund, a funeral trust) and the amount.

Never guess a private use day, an income or a value; they are the accountant's facts. Leave out
anything exempt (work-related vehicle days, health and safety items, uniforms, on-site car parks)
and say you did.

## 2. Run the script

Write the input as JSON and run `python3 scripts/fbt.py --input return.json`, adding `--json` for
structured output. `python3 scripts/fbt.py --example` (a quarter) and `--example annual` (the full
alternate rate) print a complete input to copy.

```json
{
  "employer": "Kauri Plumbing Ltd",
  "return": {"type": "quarterly", "quarter_end": "2026-09-30"},
  "method": "single",
  "gst_registered": true,
  "unclassified": {"prior_three_quarters_total": 4100, "associated_and_group_total": 0},
  "employees": [{"name": "Aroha", "benefits": [
    {"type": "motor_vehicle", "basis": "cost", "value": 68500, "gst_inclusive": true,
     "investment_boost": false, "fuel": "diesel", "private_use_days": 26}]}],
  "pools": []
}
```

- `return`: `quarterly` with `quarter_end`; `annual` with `year_end` (31 March); `income_year`
  with `start`, `end` and `tax_agent_extension`.
- `method`: `single`; `alternate` (49.25%, quarters 1 to 3 only); or `full_alternate`,
  `short_form`, `pooled_alternate` (quarter 4 and yearly returns). Quarter 4 also takes
  `fbt_assessed_q1_to_q3`, and each employee and pool takes `prior_quarters_taxable_value`.
- Benefit `type`: `motor_vehicle` (`basis` is `cost` or `tax_book_value`); `loan` (`balance`, or
  `balances` as `{from, to, balance}`, plus `interest_charged` and optional `market_rate_percent`);
  `unclassified` or `gift_card` (`value`, `employee_contributions`); `contribution` (`kind`,
  `amount`). Any benefit takes `gst_exempt` to override the default.
- `pools`: `{"pool": "other" | "major_shareholder", "within_per_employee_limit": true, ...}`.
  An employee whose income is not yet known takes `remuneration_rate_percent` (63.93 or 49.25).

If the script reports an input problem, fix the input or ask. Never work a figure out by hand while
the script can run; where your tool cannot run code at all, follow the base skill's rule for that.

## 3. Choose the method with the accountant

Rates, thresholds and their IRD sources are in [references/fbt-rates.md](references/fbt-rates.md).
Read it when a question goes past what the script prints.

- The single rate (63.93%) is simplest and never underpays. Where employees earn under $180,000
  including benefits, an alternate calculation in quarter 4 or a yearly return usually costs less:
  run both and show the difference. The accountant picks.
- Using 49.25% in any of quarters 1 to 3 commits quarter 4 to an alternate calculation.
- Pools: shared vehicles, past employees' benefits and benefits under the attribution thresholds.
  63.93% for major shareholder-employees, 49.25% for everyone else.
- Electric and hybrid vehicles are valued exactly like petrol and diesel ones under current law.
  A Bill proposes fuel-type rates and a new category approach from 1 Apr 2027; it is not law at
  the reference date, so say so if asked rather than applying it.
- Gift cards (from 16 Apr 2025) and reimbursed personal expenses (from 1 Apr 2026) may go through
  FBT or PAYE, the employer's choice. This skill works the FBT side.
- Not covered: subsidised transport, an employee's part-ownership of a vehicle, a close company's
  opt-out for 1 or 2 vehicles, and remuneration adjustments for last year. Name them if they apply.

## 4. Write it up

- Dates as New Zealand days, written out ("20 Oct 2026"); amounts to two decimals with thousands
  separators. Use the script's due date and its note on weekends and public holidays.
- Show the working from the script, not a restatement of it.
- Put every check the script raised under "For you to check", then add what you assumed and which
  figures came from the accountant.
- If the period is later than the reference's "as at" date, say which figures (a prescribed
  interest rate, a proposed vehicle rule) need confirming on IRD's current page.
- This skill prepares a draft. It never files a return, pays, or tells the client or an employee
  anything; say what the accountant may want to do and leave it to them.
