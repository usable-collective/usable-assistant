---
name: spending-check
description: Shows a New Zealand business owner where the money went over a period they name (the last full month unless they say otherwise), giving the total paid out, the five payees that took the most, the accounts it went to (wages, rent, subscriptions and so on), what changed against the month before, and the payments that come out every month at much the same amount, which are likely subscriptions. Use when an owner asks "where did the money go", "what am I spending on", "why is the bank so low", "what went out last month", "what are my biggest costs", "what subscriptions am I paying for" or "why did we spend more this month". Reads Usable through its MCP server when connected, otherwise works from a bank export the owner pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected; without it, works from a bank export the owner pastes, and a busy period needs Python 3.10 for its script.
metadata:
  usable-title: Spending check
  usable-summary: 'Where the money went: biggest payees and costs, what changed, likely subscriptions.'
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

# Skill: spending-check 0.3, status draft

# Spending check

What went out first, then who took most of it, then what changed, then what repeats. For example:

> **$18,420.60 went out in September**, $2,310.15 more than August's $16,110.45.
>
> The biggest: Thankyou Payroll $9,840.00, Inland Revenue $3,120.50, Bunnings $1,284.60, Spark
> $289.00 and Xero $96.00. By account, wages took $9,840.00 and materials $2,960.10.
>
> What changed: the $3,120.50 to Inland Revenue (none in August), and Bunnings up $802.40.
>
> 6 payments come out every month at much the same amount, $512.94 a month in all: Spark $289.00,
> Xero $96.00, Adobe $59.99 and 3 more. Worth checking you still use them all.

## 1. Read through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).
Search once, then run one `execute` over the period in whole months (last month, unless `start`
and `end` say otherwise) and the same length before it. `direction='OUT'` gives each payment's
money line, whose account is the bank; what it was spent on is on the payment's other lines, from
the second read.

```python
[(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'accounts_find', 'transaction_lines_find')]
```

```python
import asyncio, re
from datetime import date, datetime, timedelta, timezone

NZ = timedelta(hours=13)  # Usable stamps a day at its NZ midnight; 13 hours on lands inside that day
def back(d, n):  # the first day of the month n months before d's
    return date(d.year + (d.month - 1 - n) // 12, (d.month - 1 - n) % 12 + 1, 1)
def months(a, b):  # each month from day a to day b, as YYYY-MM
    return [back(b, n).strftime('%Y-%m') for n in range((b.year - a.year) * 12 + b.month - a.month, -1, -1)]
NOISE = ('pos', 'eftpos', 'visa', 'debit', 'card', 'purchase', 'direct', 'credit', 'transfer', 'from', 'to', 'the')
def payee(desc):  # one key per payee: its first real word, two if that one is short ("new world")
    words = [w for w in re.sub(r'[^a-z ]+', ' ', (desc or '').lower().replace('w/d', ' ')).split() if w not in NOISE]
    return ' '.join(words[:2] if words and len(words[0]) <= 3 else words[:1])
async def every(read, pages, **kw):
    rows, page = [], 1
    while True:
        batch = await read(page=page, per_page=50, **kw)
        rows += batch['items']
        if not batch['has_more'] or page == pages:
            return rows, batch['has_more']
        page += 1

end = (datetime.now(timezone.utc) + NZ).date().replace(day=1) - timedelta(days=1)  # the last day of the period
start = end.replace(day=1)  # its first day
NOW = months(start, end)
BEFORE = months(back(start, len(NOW)), start - timedelta(days=1))  # the same length just before
eid = (await entities_find())['items'][0]['id']
first = back(start, len(BEFORE)) if BEFORE else start  # the first day read; parts meet at 11:00 UTC
span = {'entity_id': eid, 'datetime_from': f'{first - timedelta(days=1)}T11:00:00Z', 'datetime_to': f'{end}T10:59:59Z'}
(accounts, _), (out, more_out), (lines, more_lines) = await asyncio.gather(every(accounts_find, 2, entity_id=eid),
    every(transaction_lines_find, 6, direction='OUT', **span), every(transaction_lines_find, 21, **span))
kind = {a['id']: a['classification'] for a in accounts}
money = {l['id'] for l in out}
moved = {l['transaction_id'] for l in lines  # moves between their own accounts
         if l['account_code'] == 'A-BANK-TRANSFER' or (l['account_code'] in ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN') and l['amount'] > 0)}
went = {}  # each payment's other lines, GST aside: the accounts the money went to
for l in lines:
    if l['id'] not in money and l['tax_code'] != 'GST-COMP':
        went.setdefault(l['transaction_id'], []).append(l)
payees, accts, totals = {}, {}, {}
for l in out:
    m, amount = (datetime.fromisoformat(l['datetime']) + NZ).strftime('%Y-%m'), -l['amount']
    if l['transaction_id'] in moved or m not in BEFORE + NOW:
        continue
    totals[m] = round(totals.get(m, 0) + amount, 2)
    p = payees.setdefault(payee(l['desc']), {'name': '', 'big': 0, 'months': {}})
    if amount > p['big']:
        p['name'], p['big'] = (l['desc'] or '').split(' - ')[0][:30], amount
    n, t = p['months'].get(m, [0, 0])
    p['months'][m] = [n + 1, round(t + amount, 2)]
    parts = went.get(l['transaction_id'], [])
    weights = [abs(x['amount']) * (1 + (x['tax_rate'] or 0) % 1) for x in parts]  # % 1 skips the 100% marker codes
    for x, w in zip(parts, weights):  # a payment split across accounts is shared by each line with its GST
        k = f"{m}|{x['account_name']}|{kind.get(x['account_id'])}"
        accts[k] = round(accts.get(k, 0) + amount * w / sum(weights), 2)
    if not sum(weights):
        accts[f'{m}|(not read)|'] = round(accts.get(f'{m}|(not read)|', 0) + amount, 2)
def total(p, ms): return round(sum(p['months'].get(m, [0, 0])[1] for m in ms), 2)
def count(p, ms): return sum(p['months'].get(m, [0, 0])[0] for m in ms)
def once(p): return [t for n, t in p['months'].values() if n == 1]  # amounts of months paid once
spent = {}  # the period's accounts, its months added together
for k, t in accts.items():
    if k[:7] in NOW:
        spent[k[8:]] = round(spent.get(k[8:], 0) + t, 2)
ps = list(payees.values())
out_now, out_before = (round(sum(totals.get(m, 0) for m in ms), 2) for ms in (NOW, BEFORE))
rec = sorted([(p['name'], total(p, NOW[-1:])) for p in ps if len(once(p)) == len(BEFORE + NOW)
              and max(once(p)) <= 1.1 * min(once(p))], key=lambda r: -r[1])
{'more': more_out or more_lines, 'by_month': totals, 'out_now': out_now, 'out_before': out_before,
 'change': round(out_now - out_before, 2), 'payments': sum(count(p, NOW) for p in ps),
 'top': [(p['name'], total(p, NOW), count(p, NOW)) for p in sorted(ps, key=lambda p: -total(p, NOW)) if total(p, NOW)][:5],
 'accounts': sorted([(*k.split('|'), t) for k, t in spent.items()], key=lambda a: -a[2])[:8],
 'changes': [(p['name'], total(p, BEFORE), total(p, NOW), round(total(p, NOW) - total(p, BEFORE), 2))
             for p in sorted(ps, key=lambda p: -abs(total(p, NOW) - total(p, BEFORE))) if total(p, NOW) != total(p, BEFORE)][:4],
 'recurring': rec, 'recurring_month': round(sum(r[1] for r in rec), 2)}
```

With several businesses, ask which by name and pass `search=` to `entities_find`. If `more` is
true the answer is incomplete: run the code once a month instead (`start` and `end` on that month,
`BEFORE = []`, half a month if `truncated` comes back), ending each with this in place of the
answer. Save each result as a JSON file and run
`python3 scripts/spend_groups.py --now 2026-09 --before 2026-08 *.json` for the same answer.

```python
{'payees': {k: [p['name'], p['big'], p['months']] for k, p in payees.items()}, 'accounts': accts, 'totals': totals}
```

## 2. Without Usable

Ask for a CSV export of each business account covering the period and the month before, and
follow the bank-statement-summary skill for the totals by payee and month. There are no accounts
and no GST then, and moves between their own accounts count as money out: say so, and that with
Usable connected this comes worked out.

## 3. Read the figures

- **Money out** is what left the business, positive here, with moves between its own accounts
  left out. Money that came back is not netted off. `change` is `out_now` less `out_before`. A
  month missing from `by_month` had no payments read: if the bank feed was not connected then,
  say so rather than calling it nothing.
- **Accounts** carry their kind: `EXPENSE` is spending, `ASSET` something bought to keep, and
  `LIABILITY` money owed and now paid: tax to Inland Revenue (the `Tax - …` accounts), money paid
  to the owners (`Owner Drawings`), or a loan repaid. Use plain words ("wages", "paid to you"),
  never an account code.
- In `changes`, nothing before means new and nothing now means stopped or not out yet.
  `recurring` was paid once in every month read, within 10% each time: a likely subscription, so
  say "looks like". `(not read)` is money whose other lines were not read; mention it if large.

## 4. Write it up

The total and its change first, then the top payees, the two or three biggest accounts, what
changed and the recurring payments (the biggest three, "and N more", `recurring_month`). End on
one thing to look at. Whether a cost is claimable, or what GST it carries, is for their
accountant. This skill reads only: it cancels and pays nothing.
