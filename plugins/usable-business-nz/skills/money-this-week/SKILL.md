---
name: money-this-week
description: Tells a New Zealand business owner how the business is doing, in a few lines a phone shows without scrolling. It leads with the Usable Balance (the money they can actually use) and what it is made of, then money in and money out over the last 7 days against the 7 days before, then any GST return due soon or overdue. Use when an owner asks "how's the business doing", "how's the business going", "how much can I spend", "how much do I actually have", "what came in this week", "how was this week" or "is anything due". Reads Usable through its MCP server when connected, otherwise works from bank exports the owner pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected; without it, works from bank exports the owner pastes, using a Python 3.10 script.
metadata:
  usable-title: Money this week
  usable-summary: 'How the business is doing: what you can use, money in and out this week, what''s due.'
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

# Skill: money-this-week 0.3, status draft

# Money this week

## What to produce

The Usable Balance first, then the week's money in and out, then anything due. For example:

> You have **$8,430.50** you can use: $14,900.00 in the bank, less $5,240.50 of GST and $1,229.00
> owed to staff.
>
> In the last 7 days $6,120.00 came in and $4,380.25 went out. The week before, $3,900.00 came in
> and $4,950.00 went out. The biggest was ACME Corp paying $3,450.00 on 12 Oct.
>
> Your GST return for 1 Aug to 30 Sep 2026 is due on 28 Oct 2026, with $2,910.00 to pay. It is
> already taken off the $8,430.50, so plan your spending on that figure, not the bank's.

## 1. Read through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).
Search once, then run one `execute` (at most 29 reads) that does the sums:

```python
[(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'entity_get', 'usable_balance_get', 'transaction_lines_find', 'returns_status_get')]
```

```python
import asyncio
from datetime import datetime, timedelta, timezone

NZ = timedelta(hours=13)  # Usable stamps a day at its NZ midnight; adding 13 hours lands on that day
def day(instant):
    return (datetime.fromisoformat(instant) + NZ).date().isoformat() if instant else None
found = await entities_find(per_page=5)
if len(found['items']) != 1:
    answer = {'businesses': [(e['id'], e['name']) for e in found['items']]}
else:
    eid = found['items'][0]['id']
    today = (datetime.now(timezone.utc) + NZ).date()
    since = datetime(today.year, today.month, today.day, tzinfo=timezone.utc) - NZ - timedelta(days=13)
    lines, more = [], False
    for direction in ('IN', 'OUT'):
        for page in range(1, 14):
            got = await transaction_lines_find(entity_id=eid, datetime_from=since.strftime('%Y-%m-%dT%H:%M:%SZ'), direction=direction, page=page, per_page=50)
            lines += [l for l in got['items'] if l['account_code'] in ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN')]  # not owner's-funds lines
            if not got['has_more']:
                break
        more = more or got['has_more']
    entity, balance, position = await asyncio.gather(entity_get(entity_id=eid), usable_balance_get(entity_id=eid), returns_status_get(entity_id=eid))
    weeks, recent = {'last_7_days': {'in': 0.0, 'out': 0.0}, 'week_before': {'in': 0.0, 'out': 0.0}}, []
    for l in lines:
        age = (today - (datetime.fromisoformat(l['datetime']) + NZ).date()).days
        if 0 <= age < 14:
            week, side = weeks['last_7_days' if age < 7 else 'week_before'], 'out' if l['amount'] < 0 else 'in'
            week[side] = round(week[side] + abs(l['amount']), 2)
            recent += [l] if age < 7 else []
    groups = (('bank', 'bank'), ('GST', 'tax_gst'), ('income tax', 'tax_income'), ('PAYE', 'tax_payroll'), ('other tax', 'tax_other'),
              ('staff claims', 'employee'), ('invoices', 'invoice'))
    parts = {name: round(sum(p['amount'] for p in balance['parts'] if p['part'].startswith(key)), 2) for name, key in groups}
    due = {}
    for r in [position['current'], *position['urgent'], *position['available']]:
        if r and (day(r['datetime_to']) or '9999') < today.isoformat():  # its period has ended
            due[r['report_id']] = {'period': (day(r['datetime_from']), day(r['datetime_to'])), 'due': day(r['datetime_due']),
                                   'amount': r['amount_total'], 'action': r['action'], 'filed': r['is_filed'], 'urgent': r['is_urgent']}
    answer = {'business': entity['name'], 'ird_connected': bool(entity['is_tax_advisor_connected'] or entity['is_tax_owner_connected']),
              'usable_balance': balance['amount_balance'], 'parts': {k: v for k, v in parts.items() if v or k == 'bank'},
              'excluded': {p['part']: p['amount'] for p in balance['excluded'] if p['amount']}, 'latest': day(balance['datetime_transaction_latest']),
              'today': today.isoformat(), 'weeks': weeks, 'more': more, 'due': due,
              'largest': [(day(l['datetime']), l['desc'], l['amount']) for l in sorted(recent, key=lambda l: -abs(l['amount']))[:3]]}
answer
```

If `usable_balance_get` is refused, take it out, run again and say there is no Usable Balance.

## 2. Without Usable

Ask for a CSV export of every business bank account covering the last 14 days, and each
account's balance today, then run `python3 scripts/money_week.py cheque.csv savings.csv`. There is
no Usable Balance then: give the bank balance and say tax and staff claims owed are not taken off.

## 3. Read the figures

- **The Usable Balance** is the bank less what is owed out of it; its `parts` add up to it. GST
  is owed on returns filed plus building up on periods not filed yet; staff claims are expense
  claims to pay back. A negative part is owed: say "less". A null balance means no bank sync yet.
  `excluded` is not in it: mention unpaid invoices (money still to come) only if they are large.
- If `ird_connected` is false, tax already owed to Inland Revenue is not taken off: say so.
- **Money in and out** are bank lines only, and a move between their own accounts counts on both
  sides. `largest` explains a big week. If `latest` is over 2 days before `today`, the bank feed
  may be behind, so the week looks light. If `more` is true, say the totals are incomplete.
- **Due** holds GST returns, by report id, whose period has ended and that Usable has no payment
  for. `urgent` is overdue: lead with it. `action` `pay` is to pay, `refund` a refund owed. A
  report id of all zeros is Usable's own working for a return Inland Revenue has not issued yet:
  give its period and amount, and say the due date will show in myIR.

## 4. Write it up

The balance first, with the bank and the two largest amounts owed, then the week against the
week before, then what is due (overdue first), then one thing to do. Say "nothing is due" only
when `due` is empty and `ird_connected` is true.
