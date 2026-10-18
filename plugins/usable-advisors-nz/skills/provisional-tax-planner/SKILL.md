---
name: provisional-tax-planner
description: Compares New Zealand provisional tax options for one client and income year. Covers the standard method (105% of last year's residual income tax, or 110% of the year before while last year's return is unfiled under an extension of time), the estimation method, the GST ratio method where the client qualifies, and AIM. Gives each option's instalment dates for the client's balance date (including the 15 January and 7 May dates and the ratio's six dates), the amounts, the terminal tax date, the use-of-money interest for a range of results and whether the $60,000 safe harbour applies, then a recommendation framed for the accountant to decide. Use when an accountant asks about "provisional tax options", "should they go on AIM", "when are the instalments", "estimate or standard", "what is the UOMI risk" or "can they use the ratio method". Works only on figures the accountant provides; a script does the arithmetic and the dates.
license: Apache-2.0
compatibility: Needs Python 3.10 or later to run its script. Reads no system; works on what the accountant provides.
metadata:
  usable-title: Provisional tax planner
  usable-summary: 'Standard, estimation, ratio and AIM side by side: dates, amounts and interest risk.'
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

# Skill: provisional-tax-planner 0.2, status draft

# Provisional tax planner

Lay the provisional tax options side by side for one client and one income year, so the
accountant can choose. The script works out the dates, amounts and interest; you gather the
facts, run it, and write the comparison.

## What to produce

1. One line: the client, the income year, the method they are on, the expected residual income
   tax (RIT) and the terminal tax date.
2. A side-by-side table, one column per option that is open, one row per instalment date (an
   option with no instalment that day is left blank), then the year's total and the interest at
   the expected RIT:

   | Date | Standard | Estimation | AIM |
   | --- | --- | --- | --- |
   | 28 Oct 2026 | | | $20,967.00 |
   | 15 Jan 2027 | $21,647.00 | $32,967.00 | $12,000.00 |
   | Interest at expected RIT | $1,402.09 | $308.51 | none |

3. The interest risk: for each option, the interest if the year comes in lower, as expected, and
   higher, and whether the safe harbour applies.
4. Each option that is not open, with its reason in one line.
5. A recommendation of two to four sentences, written for the accountant to decide: what the
   figures favour and why, and the judgement that tips it (how sure the estimate is, cash flow,
   how seasonal the business is). Never "the client should".
6. "For you to check": the script's checks, then what you assumed.

## 1. Get the facts

This skill works only on what the accountant gives you: a paste, the client's tax account
summary, last year's return. Ask for everything missing in one message:

- The balance date of the year being planned, the method the client is on now, and any
  provisional tax already paid this year (dates and amounts).
- Last year's RIT and when the return was filed, or when it will be; whether a tax agent's
  extension of time applies; the RIT from 2 years ago.
- The accountant's estimate of this year's RIT. This is their judgement; never make one up. Other
  results they want tested are welcome.
- The entity type, GST registration and filing frequency.
- For the ratio: the ratio IRD has issued, or the taxable supplies (GST inclusive) for the base
  year; expected supplies by GST period; whether it was elected.
- For AIM: whether annual gross income is under $5,000,000 and whether they use AIM-capable
  software, and any seasonal profit pattern.

## 2. Run the script

Write the input as JSON and run `python3 scripts/provisional_tax.py --input client.json`, adding
`--json` for structured output. `python3 scripts/provisional_tax.py --example` prints a complete
input to copy.

```json
{
  "client": "Totara Joinery Ltd", "entity": "company",
  "balance_date": "2027-03-31", "as_at": "2026-10-15", "current_method": "standard",
  "extension_of_time": true, "rit_two_years_ago": 41000,
  "rit_last_year": 52400, "last_year_return_filed": "2026-09-30",
  "expected_rit": 72000, "payments_made": [{"date": "2026-08-28", "amount": 15033}],
  "gst": {"registered": true, "frequency": "two_monthly", "registered_whole_prior_year": true},
  "ratio": {"elected": false, "taxable_supplies_two_years_ago": 690000, "expected_taxable_supplies": 820000},
  "aim": {"gross_income_under_5m": true, "software": true}
}
```

- Last year not filed yet: give `rit_last_year_expected` and `last_year_return_expected_filing`.
- `rit_scenarios` replaces the default test of 20% lower and 20% higher than expected.
- `gst.frequency` is `monthly`, `two_monthly` or `six_monthly`; `gst.two_monthly_cycle` is `A1`
  when the GST periods end in the other months. `ratio.ratio_percent` or
  `ratio.expected_supplies_by_period` (6 figures) and `aim.profit_share_by_period` (6 or 12) refine
  those options.

If the script reports an input problem, fix the input or ask. Never work a figure out by hand while
the script can run; where your tool cannot run code at all, follow the base skill's rule for that.

## 3. Read the result

The rules and their IRD and legislation sources are in
[references/provisional-tax-rules.md](references/provisional-tax-rules.md). Read it when a
question goes past what the script prints.

- **Safe harbour.** On the standard method with RIT under $60,000 there is no interest before the
  terminal tax date, even if the year beats the uplift. For smaller clients that is the strongest
  reason to stay on standard; say how close the expected RIT is to $60,000.
- **$60,000 or more on standard.** Interest runs from the day after the final instalment on any
  shortfall. The client may pay the final instalment as expected RIT less tax paid and stay on
  standard; the script prints that figure.
- **Interest is lopsided:** 8.97% charged, 2.25% paid at the reference date. Paying a little too
  much costs far less than paying too little.
- **Estimation** lowers payments when income falls, but interest runs from the first instalment if
  the estimate proves low, and an unreasonable estimate risks a shortfall penalty. Switching from
  standard part-way is charged as if estimated all year; the script includes that.
- **GST ratio** must be elected before the year starts; payments follow turnover and carry no
  interest. If it is closed this year, say when to elect for next year.
- **AIM** pays only on profit, with no interest and refunds during the year, but needs AIM
  software and a statement of activity with every instalment. Its amounts here are indicative.
- **Dates.** Instalments that would fall on 28 December or 28 April are due 15 January and 7 May.
  A non-March balance date shifts every date; the script follows schedule 3 of the Income Tax Act.

## 4. Write it up

- Dates as New Zealand days, written out ("15 Jan 2027"), with the script's note when a date
  falls on a weekend or public holiday. Amounts to two decimals with thousands separators.
- Use the script's figures; quote its interest per scenario rather than restating the method.
- Frame the recommendation as the accountant's call: "On these figures, estimation saves about
  $1,100 of interest against standard if the year lands near $72,000, but needs $16,980 more cash
  by 7 May 2027. AIM avoids interest altogether if the client will file a statement of activity
  every two months. You may want to weigh how firm the $72,000 estimate is."
- If the reference's "as at" date is old, say the interest rates and dates need checking on IRD's
  current pages.
- This skill prepares a comparison. It never files an estimate, elects a method, pays, or tells
  the client anything; the accountant does that in myIR or their practice software.
