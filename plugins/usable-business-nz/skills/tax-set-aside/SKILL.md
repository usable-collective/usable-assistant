---
name: tax-set-aside
description: Tells a New Zealand business owner how much to keep aside for tax, using only Usable's own figures. It gives one amount, made of the GST, income tax and PAYE Usable shows owed to Inland Revenue or building up, and says in plain words what each part is and why it is there. It never invents a provisional tax or income tax estimate. Where Usable has no figure for the income tax building up on this year's profit, it says so and suggests asking their accountant. Use when an owner asks "how much should I keep aside for tax", "how much should I put away for IRD", "what do I owe IRD", "how much tax do I owe" or "how much of this money is the taxman's". Reads Usable through its MCP server when connected, otherwise works from myIR balances the owner pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected; without it, works from myIR balances the owner pastes, using a Python 3.10 script.
metadata:
  usable-title: Tax to set aside
  usable-summary: 'How much to keep aside for tax: the GST and income tax Usable shows owed or building.'
  usable-backing: connected
  usable-status: draft
  usable-shared: usable-mcp.md
  usable-version: '0.3'
---

# Rules for every Usable Assistant skill

## Where the figures come from

1. **Usable's MCP server**, when it is connected: a server with the tools `search`, `execute` and
   `skill`. It holds the business's bank, GST and tax position, already worked out.
2. **What the owner pastes or uploads**, such as a bank export, when Usable is not connected. Say
   that connecting Usable would answer this directly next time.

## Rules

- **The number first, then what it means, then the one thing to do.** A few short lines a phone
  shows without scrolling. No accounting words where an everyday one will do.
- **Only figures you have just read.** Never estimate, round up or fill a gap with a guess. If a
  figure is not available, say so; never show it as $0.00. A sentence about money ("you owe nothing
  this month") is a figure too, and needs the same evidence.
- **Usable's figures, not your own.** Do not work out tax yourself. Where a skill has a script for
  the arithmetic, run it. If you cannot run code at all, add up by hand, show the sum, and say it
  was done by hand; never ask the owner to run a script.
- **Read-only.** Never pay, file, send or change anything. Say what the owner may want to do; they
  do it, or their accountant does.
- **Never handle a credential.** Do not ask for, type or keep a password, an IRD or bank login, or a
  one-time code.
- **Say when a skill is new.** A skill marked `draft` (its `status` in the discovery file, in the
  `skill` tool's answer, or in its own heading) has not yet been checked by Usable's accountant.
  End the answer with one short line saying so, such as "This is a new Usable skill an accountant
  is still checking, so check any tax figure with yours before you rely on it."
- **Their accountant decides tax.** Explain what Usable shows and when it is due. Anything that
  needs judgement (can I claim this, should I change my GST basis) is a question for their
  accountant, and you say so.
- **New Zealand days and dollars.** Dates written out ("28 Aug 2026"); amounts with two decimals and
  thousands separators ("$1,240.50").
- **Write in New Zealand English:** New Zealand spelling (organise, colour, centre) and the words a
  New Zealander uses (GST, Inland Revenue, myIR).
- **Their data stays here.** Never paste it into another website, tool or search, and never send it
  to gousable.com: fetching a skill sends nothing about the business.

# Skill: tax-set-aside 0.3, status draft

# Tax to set aside

## What to produce

One amount to keep aside, then what it is made of and why, then what Usable cannot see:

> Keep **$7,100.50** aside for tax. That is what Usable shows you owe Inland Revenue or have
> building up:
>
> - GST, $5,240.50: $2,910.00 Inland Revenue already shows you owing, and $2,330.50 on periods
>   not filed yet, including the one still running, which will move until it ends.
> - Income tax, $1,860.00: what your income tax account with Inland Revenue shows owing.
>
> Your Usable Balance already has this taken off. Usable doesn't work out the income tax building
> up on this year's profit, so this doesn't cover it: ask your accountant how much to keep for that.
>
> One thing to do: keep $7,100.50 where you won't spend it, such as a separate account.

## 1. Read through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).
Search once, then run one `execute`, four reads. Each balance is worked out fresh on every call,
so read it once:

```python
[(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'entity_get', 'tax_balances_get', 'usable_balance_get')]
```

```python
import asyncio

found = await entities_find(per_page=5)
if len(found['items']) != 1:
    answer = {'businesses': [(e['id'], e['name']) for e in found['items']]}
else:
    eid = found['items'][0]['id']
    entity, tax, balance = await asyncio.gather(entity_get(entity_id=eid), tax_balances_get(entity_id=eid), usable_balance_get(entity_id=eid))
    totals = {'GST': tax['amount_position_tax_gst'], 'income tax': tax['amount_position_tax_income'],
              'PAYE and payroll': tax['amount_position_tax_payroll'], 'other tax': tax['amount_position_tax_other']}
    of_which = {'penalties': tax['amount_position_tax_gst_filed_penalties'], 'interest': tax['amount_position_tax_gst_filed_interest'],
                'fees': tax['amount_position_tax_gst_filed_fees']}
    answer = {'business': entity['name'], 'ird_connected': bool(entity['is_tax_advisor_connected'] or entity['is_tax_owner_connected']),
              'keep_aside': round(-sum(v for v in totals.values() if v < 0), 2),
              'owe': {k: round(-v, 2) for k, v in totals.items() if v < 0}, 'owed_to_you': {k: v for k, v in totals.items() if v > 0},
              'gst_filed': tax['amount_position_tax_gst_filed'], 'gst_unfiled': tax['amount_position_tax_gst_unfiled'],
              'gst_of_which': {k: v for k, v in of_which.items() if v},
              'income_filed': tax['amount_position_tax_income_filed'], 'income_unfiled': tax['amount_position_tax_income_unfiled'],
              'usable_total': tax['amount_position_tax'],
              'balance_tax_parts': round(sum(p['amount'] for p in balance['parts'] if p['part'].startswith('tax_')), 2),
              'overdue': tax['periods_outstanding'], 'as_at': tax['datetime_transaction_latest']}
answer
```

If `usable_balance_get` is refused, take it and `balance_tax_parts` out, and run again.

## 2. Without Usable

Ask for the balances of their GST and income tax accounts in myIR (and PAYE, if they employ
staff), and the GST so far this period from their accounting software. Add them up with the
script, anything Inland Revenue owes them under `--owed`, and never a figure they did not give:
`python3 scripts/set_aside.py --owe "GST=2910.00" --owe "Income tax=1860.00"`.

## 3. Read the figures

- In the tax reads negative is owed to Inland Revenue; the code turns that into `owe` and
  `owed_to_you`. `keep_aside` adds up what is owed, tax by tax. A refund is not taken off it: it
  is not in the bank until it arrives.
- **GST** is `gst_filed`, what Inland Revenue's GST account shows (penalties, interest and fees
  are inside it, in `gst_of_which`: quote them as "of which", never add them), plus
  `gst_unfiled`, Usable's working of the GST on periods not filed yet: periods that have ended but
  are not filed, and the one still running. Only the running period's share still moves, and
  unpaid invoices and bills are not in it (cash basis).
- **Income tax** is `income_filed`, what Inland Revenue's income tax account shows now: tax
  assessed, or provisional tax already charged. `income_unfiled` is where Usable would show
  income tax not yet assessed. When it is zero, Usable has no figure for the income tax building
  up on this year's profit: never read that as nothing owed, never estimate it, never apply a
  rate. Say Usable doesn't cover it, and suggest asking their accountant how much to keep and
  when their provisional tax is due.
- `usable_total` is Usable's own total, and `balance_tax_parts` the same total inside the Usable
  Balance: when they match, the Usable Balance already has the tax off. If not, show both.
- `overdue` lists, by tax type, filed periods still owing with penalties or interest. One with
  `under_arrangement` true is on an instalment arrangement with Inland Revenue: say so, not
  overdue. Name anything overdue first, since penalties and interest keep adding up.
- If `ird_connected` is false, Usable cannot see Inland Revenue's accounts, so only
  `gst_unfiled` is real: say so, and never say nothing is owed.

## 4. Write it up

The amount first, then each tax on its own line with what it is, overdue first, then the income
tax line, then one thing to do. With nothing owed and `ird_connected` true, say "Usable shows
nothing owed to Inland Revenue right now", and still give the income tax line. How much income
tax to keep, provisional tax, and whether a refund will be set against what is owed are
questions for their accountant: say so, never answer them yourself.
