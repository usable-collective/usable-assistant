---
name: payroll-review
description: Reviews a New Zealand client's payroll for a period from the payroll summary and the employment information filed with Inland Revenue. Recomputes each pay by script (PAYE and the ACC earners' levy against the tax code, student loan, KiwiSaver employee deductions, the employer contribution and ESCT), checks holiday pay basics, and reconciles what was deducted with what was filed and paid. Gives findings ranked by money at stake, and the reconciliation. Covers the 2025-26 and 2026-27 tax years, including the 3.5% KiwiSaver default from 1 April 2026. Use when an accountant says "review the payroll", "check the PAYE", "KiwiSaver reconciliation", "is the ESCT right", or "do the payroll figures match what was filed". Works on the reports the accountant gives it.
license: Apache-2.0
compatibility: Needs the payroll reports as a paste or export, and Python 3.10 or later for the payroll script.
metadata:
  usable-title: Payroll review
  usable-summary: Recheck a period's PAYE, KiwiSaver, ESCT and student loan, and reconcile to IRD.
  usable-backing: free
  usable-status: draft
  usable-version: '0.1'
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

# Skill: payroll-review 0.1, status draft

# Payroll review

Recheck a client's payroll for a period and show where it differs from Inland Revenue's own
calculation, biggest money first, then whether what was deducted was filed and paid.

## What to produce

1. One line: the employer, the period, how many employees and pays were checked, and the total
   money at stake.
2. Findings, largest first:

   | # | Employee | What | Pays | Deducted | Expected | Difference | Why it matters |
   | --- | --- | --- | --- | --- | --- | --- | --- |
   | 1 | Carla | Student loan | 1 | $0.00 | $180.00 | $180.00 under | Secondary job: 12% of all pay, no threshold |

3. The reconciliation, by component: deducted, filed, paid, and each gap.
4. What was not checked (tailored codes, lump sums, missing data), and the rules checked by
   reading (step 4) with what you found.

## 1. Get the reports

Ask for, as a paste or export:

- **The payroll summary for the period**: each pay per employee with its date, gross, PAYE,
  student loan, KiwiSaver employee deduction, net employer contribution and ESCT.
- **Each employee's tax code, pay frequency and KiwiSaver rate**, and their ESCT rate or last
  year's salary plus employer contributions. Most payroll systems print these on the employee
  details report.
- **The employment information filed** for the same pays (the totals from myIR or the payroll
  system's filing report), and the **payments made** to Inland Revenue for the period.

If a piece is missing, review what you have and say what the missing piece would have let you
check. Never invent a figure to fill a gap.

## 2. Recompute every pay by script

Put the reports into the script's JSON shape (`python3 scripts/payroll.py --help` shows it)
and run:

```sh
python3 scripts/payroll.py review < payroll.json
```

It picks the tax year from each pay date, recomputes PAYE (M, ME, the secondary codes and ND),
student loan, KiwiSaver and ESCT with IRD's specification, treats a one-cent gap as rounding,
and returns findings already ranked and the reconciliation. `kiwisaver_rate: "default"` means
the default rate for that pay date (3% before 1 Apr 2026, 3.5% after). For one pay, use
`payroll.py pay`; for the levy on a year's earnings, `payroll.py levy`. `--example` runs a
worked review. Never work a figure out yourself: if the script cannot check something, say so.

The rates and every source are in [references/payroll-rates.md](references/payroll-rates.md).
Read it when a finding needs explaining, or when a pay falls outside the years the script
covers (it then refuses, and so should you).

## 3. Explain each finding

The script says what differs; say why, in a line the accountant can act on. The usual causes:

- **KiwiSaver still at 3%** after 1 Apr 2026, for the employee, the employer or both, without
  a temporary rate reduction on file.
- **Wrong tax code**: ME claimed outside $24,000 to $70,000, two main codes, a secondary job
  taxed as main, or ND because no IR330 was given.
- **Student loan**: the threshold applied to a secondary job, or an SL code missing.
- **ESCT**: the rate not reset at 1 April, or a rate taken from this year's pay instead of last
  year's salary plus contributions. Where the script estimated the rate, say so.
- **Payroll software on last year's tables** (2025-26 levy of 1.67% on 2026-27 pays shows as
  small PAYE shortfalls on every pay).

Rank by money at stake as the script does. Put "not recomputed" items after the dollar findings
and say what checking them would need.

## 4. Check what the script cannot

Read these against the reports and the rules in the reference: new employees enrolled in
KiwiSaver from their first pay; employer contributions for 16 and 17 year olds from
1 Apr 2026; temporary rate reductions and savings suspensions on file; employment information
filed within 2 working days of payday (electronic) and deductions paid by the 20th (or the
20th and 5th for a large employer); and holiday pay basics (8% pay-as-you-go only for a fixed
term under 12 months or genuinely irregular work, shown as an identifiable amount).

## 5. Write it up

- Lead with the money: "$180.00 of student loan was not deducted from Carla's April pay because
  the threshold was applied to her second job."
- Amounts to two decimals with thousands separators; pay dates as New Zealand days
  ("30 Apr 2026").
- Present everything as a draft for the accountant to check: the script follows IRD's
  specification, but the payroll system is the record.
- This skill corrects nothing. It never changes payroll, files, pays or tells an employee
  anything. Say what the accountant may want to do (correct the next pay, amend the filing,
  talk to the client) and leave it to them.
