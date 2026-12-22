---
name: client-queries
description: Turns a New Zealand client's uncoded or unclear transactions into a plain-English list of questions the client can answer quickly, grouped so every payment to one payee is asked about once, each with its date, payee and amount, plus a short covering note the accountant can paste into an email. It drafts and never sends. Use when an accountant says "what do I need to ask the client", "draft client queries", "questions for year end", "what's unexplained in Acme's bank account" or "write up the queries for this GST return". Reads Usable through its MCP server when connected, otherwise works from a bank statement export or a list the accountant pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Without it, needs a bank statement export or a pasted list of transactions.
metadata:
  usable-title: Client queries
  usable-summary: Drafts plain-English questions for a client about unexplained transactions.
  usable-backing: connected
  usable-status: draft
  usable-shared: usable-mcp.md
  usable-version: '0.3'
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

# Skill: client-queries 0.3, status draft

# Client queries

Turn the transactions only the client can explain into questions they can answer in one sitting,
on a phone if need be. Group them so each payee is asked about once: a client answers "what are
the Bunnings payments?" far faster than six separate questions.

## What to produce

1. **A covering note** of three to five sentences the accountant can paste into an email: what
   the questions are for, how many there are, that a short reply against each is enough, and a
   placeholder for when they are needed by. Plain English, second person, no jargon.
2. **The questions,** money in first, then money out, the largest group first in each:

   > **Bunnings: 6 payments, $1,284.60, 3 Jun to 27 Jun 2026.** What were these for, and were
   > any of them for you personally rather than the business?
   > 3 Jun $212.40 · 9 Jun $96.15 · 14 Jun $430.00 · 20 Jun $188.05 · 24 Jun $301.20 · 27 Jun $56.80

   One-off transactions go in a table after the groups:

   | Date | Paid to or received from | Amount | Question |
   | --- | --- | --- | --- |
   | 12 Jun 2026 | J Smith | $2,000.00 received | Who is this from, and what was it for? |

   Where Usable holds no receipt for a group, add "If you have the receipts or invoices for
   these, please send them too."
3. **For the accountant only, under the draft:** the transaction ids behind each question, so
   the answers can be applied in Usable. Say clearly that this part is not for the client.

## 1. Read the transactions through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'transactions_uncoded_find', 'transaction_get')]
   ```

2. Read the period's uncoded transactions, group them by payee and direction, and look at one
   transaction per group for a cleaner payee name and whether a receipt is attached, all in one
   `execute`. Usable keeps each day at its New Zealand midnight (11:00 or 12:00 UTC the day
   before), so run from 10:00 UTC the day before the first day to 10:59:59 UTC on the last: a
   year to 31 March 2026 is the `span` below.

   ```python
   import asyncio, re
   from datetime import datetime, timedelta

   def nz_day(instant):  # 13 hours on from NZ midnight lands inside the day, in either season
       t = datetime.fromisoformat(instant) + timedelta(hours=13) if instant else None
       return f"{t.day} {t.strftime('%b %Y')}" if t else None

   NOISE = ('pos', 'eftpos', 'visa', 'debit', 'card', 'purchase', 'direct', 'credit', 'transfer', 'from', 'to', 'the')

   def payee(desc):  # one key per payee: its first real word, two if that one is short ("new world")
       words = [w for w in re.sub(r'[^a-z ]+', ' ', (desc or '').lower()).split() if len(w) > 1 and w not in NOISE]
       return ' '.join(words[:2] if words and len(words[0]) <= 3 else words[:1])

   BANK = ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN')  # a bank-fed account, card or loan
   eid = (await entities_find(search='Acme'))['items'][0]['id']
   span = {'entity_id': eid, 'datetime_from': '2025-03-31T10:00:00Z', 'datetime_to': '2026-03-31T10:59:59Z'}
   lines, page = [], 1
   while page <= 10:
       batch = await transactions_uncoded_find(page=page, per_page=50, **span)
       lines += batch['items']
       if not batch['has_more']:
           break
       page += 1
   txns = {}
   for l in lines:
       t = txns.setdefault(l['transaction_id'], {'when': l['datetime'], 'desc': l['desc'], 'money': None, 'ird': False})
       t['ird'] = t['ird'] or bool(l['match_report_id']) or (l['account_code'] or '').endswith('-IRD')
       if l['account_code'] in BANK or (l['account_code'] == 'L-OWNER-FUNDS-IN' and t['money'] is None):
           t['money'] = l['amount']  # the bank line, else the owner who paid: negative is money out
   groups = {}
   for tid, t in txns.items():
       if t['money'] is not None and not t['ird']:
           key = ('in' if t['money'] > 0 else 'out', payee(t['desc']))
           groups.setdefault(key, []).append((t['when'], nz_day(t['when']), round(t['money'], 2), tid))
   ranked = sorted(groups.items(), key=lambda kv: -sum(abs(x[2]) for x in kv[1]))[:12]
   looks = await asyncio.gather(*[transaction_get(entity_id=eid, transaction_id=rows[0][3]) for _, rows in ranked])
   shown = []
   for ((way, _), rows), t in zip(ranked, looks):
       rows.sort()
       shown.append({'way': way, 'payee': t['counterparty'] or t['desc'], 'count': len(rows), 'total': round(sum(r[2] for r in rows), 2),
                     'from': rows[0][1], 'to': rows[-1][1], 'receipt': t['has_receipt'],
                     'items': [(day, amount, tid) for _, day, amount, tid in rows[:12]]})
   {'transactions': len(txns), 'groups': len(groups), 'shown': shown, 'more_pages': batch['has_more']}
   ```

   When `groups` is more than the 12 shown, or `more_pages` is true, run the rest in another
   `execute` (`[12:24]`, or from `page=11`) before writing anything. A group of more than 12
   gives its count, total and date range rather than every line.

3. Add any other transaction the accountant names as unclear, such as those the coding-review
   skill left for the client: read each with `transaction_get` and list it as a one-off.

## 2. Without Usable

Ask for a bank statement export for the period (date, payee or description, amount), or a
pasted list of the transactions in question. The script groups it the same way and totals each
group:

```bash
python3 scripts/payee_groups.py statement.csv
```

## 3. Write the questions

- Ask what each payment was for and, where it could be either, whether it was for the business
  or personal. For money in, ask who it came from and what it was for.
- One question per group. A group of one is a one-off.
- Use the client's words, not the ledger's: never "uncoded", "tax code", "GST", "rule" or an
  account code. Do not suggest the answer or say how it will be treated for tax.
- Amounts are what moved in the bank, so the client recognises them from their statement.
- New Zealand days ("3 Jun 2026") and amounts to two decimals with thousands separators
  ("$1,284.60"). Shorten the year when every date in a group shares it.

## 4. Hand it over

This skill drafts. It never sends, emails or messages the client, and never pastes client data
into another tool. Give the accountant the note and the questions ready to copy, with the ids
underneath for them alone.
