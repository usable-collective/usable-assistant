---
name: accountant-questions
description: Works out what a New Zealand business owner's accountant needs from them. It finds the payments and receipts in Usable that no coding rule matched, groups them by payee so the owner answers each payee once, and asks about each in words they can answer from memory ("What was the $212.40 at Bunnings on 3 Oct for?"), the most money first, as many as fit on a phone, with a count of the rest and one line on why it matters. It asks; it never codes or sends anything. Use when an owner says "what does my accountant need from me", "what is my accountant waiting on", "what do I need to explain", "my accountant keeps asking about transactions", "what are these uncoded transactions" or "help me answer my accountant". Reads Usable through its MCP server when connected, otherwise works from the list the accountant sent.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected; without it, needs the list the accountant sent, and Python 3.10 to group it.
metadata:
  usable-title: Accountant questions
  usable-summary: 'What your accountant needs from you: unexplained payments, as quick questions.'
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

# Skill: accountant-questions 0.3, status draft

# Accountant questions

Turn the payments only the owner can explain into questions they can answer from memory, one per
payee, the most money first. For example:

> **10 payments need a word from you, $4,208.43 in all.** The biggest:
>
> 1. What was the $2,000.00 to J Smith on 12 Sep for?
> 2. What was the $1,150.00 from Harbour Cafe on 28 Aug for?
> 3. What were the 3 payments at Bunnings for? $738.55 in all, 5 Aug to 3 Oct.
> 4. What was the $115.00 to Trade Me on 21 Sep for?
>
> And 3 more payees, $204.88 in all: ask me for those next.
>
> Your accountant can't finish your GST return or your year-end accounts until they know what
> these were. A word or two each is enough, and I can put your answers in a message for them.

## 1. Read through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).
Search once, then run one `execute` (at most 29 reads). It reads this month and the five before,
newest first, while its pages last (raise the 6 for a longer stretch), then opens the biggest
payment of the top six payees for a cleaner name and whether a receipt is attached.

```python
[(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'transactions_uncoded_find', 'transaction_get')]
```

```python
import asyncio, re
from datetime import date, datetime, timedelta, timezone

NZ = timedelta(hours=13)  # Usable stamps a day at its NZ midnight; 13 hours on lands inside that day
def nz_day(instant):
    t = datetime.fromisoformat(instant) + NZ
    return f"{t.day} {t.strftime('%b %Y')}"
NOISE = ('pos', 'eftpos', 'visa', 'debit', 'card', 'purchase', 'direct', 'credit', 'transfer', 'from', 'to', 'the')
def payee(desc):  # one key per payee: its first real word, two if that one is short ("new world")
    words = [w for w in re.sub(r'[^a-z ]+', ' ', (desc or '').lower().replace('w/d', ' ')).split() if w not in NOISE]
    return ' '.join(words[:2] if words and len(words[0]) <= 3 else words[:1])
def back(d, n):  # the first day of the month n months before d's
    return date(d.year + (d.month - 1 - n) // 12, (d.month - 1 - n) % 12 + 1, 1)
BANK = ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN')  # a bank-fed account, card or loan

eid = (await entities_find())['items'][0]['id']
today = (datetime.now(timezone.utc) + NZ).date()
lines, read_from, pages = [], None, 22
for n in range(6):  # this month and the five before, newest first: a busy book loses its oldest months
    window = {'datetime_from': f'{back(today, n) - timedelta(days=1)}T10:00:00Z'}
    if n:
        window['datetime_to'] = f'{back(today, n - 1) - timedelta(days=1)}T10:59:59Z'
    month, page, batch = [], 1, {'has_more': True}
    while pages and batch['has_more']:
        batch = await transactions_uncoded_find(entity_id=eid, page=page, per_page=50, **window)
        month, page, pages = month + batch['items'], page + 1, pages - 1
    if batch['has_more']:
        break  # this month did not fit: leave it out rather than count half of it
    lines, read_from = lines + month, back(today, n)
txns = {}
for l in lines:
    t = txns.setdefault(l['transaction_id'], {'when': l['datetime'], 'desc': l['desc'], 'money': None, 'ird': False})
    t['ird'] = t['ird'] or bool(l['match_report_id']) or (l['account_code'] or '').endswith('-IRD')
    if l['account_code'] in BANK or (l['account_code'] == 'L-OWNER-FUNDS-IN' and t['money'] is None):
        t['money'] = l['amount']  # the bank line, else the owner who paid: negative is money out
groups = {}
for tid, t in txns.items():
    if t['money'] is not None and not t['ird']:
        groups.setdefault((t['money'] > 0, payee(t['desc'])), []).append((t['when'], round(abs(t['money']), 2), tid))
ranked = sorted(groups.items(), key=lambda kv: -sum(r[1] for r in kv[1]))
start = 0  # 6 for the next six payees
top, rest = ranked[start:start + 6], [r[1] for _, rows in ranked[start + 6:] for r in rows]
looks = await asyncio.gather(*[transaction_get(entity_id=eid, transaction_id=max(rows, key=lambda r: r[1])[2]) for _, rows in top])
shown = [{'payee': t['counterparty'] or (t['desc'] or '').split(' - ')[0], 'way': 'in' if money_in else 'out',
          'count': len(rows), 'total': round(sum(r[1] for r in rows), 2), 'first': nz_day(min(rows)[0]),
          'last': nz_day(max(rows)[0]), 'receipt': t['has_receipt']} for ((money_in, _), rows), t in zip(top, looks)]
{'payments': sum(len(rows) for _, rows in ranked), 'total': round(sum(r[1] for _, rows in ranked for r in rows), 2),
 'shown': shown, 'more_payees': len(ranked[start + 6:]), 'more_total': round(sum(rest), 2),
 'read_from': read_from and f"{read_from.day} {read_from.strftime('%b %Y')}"}
```

With several businesses, ask which by name and pass `search=` to `entities_find`. When the owner
asks for the next ones, run it again with `start = 6`.

## 2. Without Usable

Ask for the list the accountant sent (an email, a spreadsheet or a screenshot) with the date,
payee and amount of each, negative for money out. Put it in a CSV with those headings and run
`python3 scripts/question_groups.py list.csv`; it groups and totals it the same way. Say that with
Usable connected, this list is ready whenever they ask.

## 3. Read the figures

- These are payments no coding rule in Usable matched: ones the accountant may need explained,
  not mistakes. Never say "uncoded" or any other ledger word to the owner.
- Amounts are what moved in the bank, as on their statement. `way` `in` is money received.
  Payments to and from Inland Revenue are left out: Usable matches those to returns.
- `read_from` is the first day covered in full. Later than five months back, the book was too busy
  to read further: say "since 1 Jul". Null means this month alone did not fit: say so.
- If a shown group has `receipt` false, end with "If you have receipts for these, send them too."

## 4. Write it up

- The count and total first, then up to six numbered questions. One payment: "What was the $212.40
  at Bunnings on 3 Oct for?" Several: "What were the 3 payments at Bunnings for? $738.55 in all,
  5 Aug to 3 Oct." Money in: "who was it from, and what for?" Drop the year when it is this year.
- Where a payment could be personal (a supermarket, fuel, money to a person), add "Was it for the
  business?" Never suggest what it was or how it will be treated for tax.
- Then "And N more payees, $X in all", and the one line on why it matters. This skill asks: it
  never codes, writes a rule or sends anything, and a message for the accountant is a draft the
  owner sends.
