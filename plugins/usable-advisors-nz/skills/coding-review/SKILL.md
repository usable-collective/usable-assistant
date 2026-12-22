---
name: coding-review
description: Finds a New Zealand client's transactions that look coded to the wrong account or tax code, or that no coding rule matched, and proposes the account and tax code each should move to, with the reason, grouped by where they would go, plus any coding rule worth creating so the same thing does not happen again. It proposes only; a person makes the change in Usable. Use when an accountant says "check the coding", "what's miscoded", "clean up uncoded transactions", "is the GST coding right" or "tidy the coding before I file". Reads Usable through its MCP server when connected, otherwise works from a transaction export showing each line's account and tax code.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Without it, needs a transaction export with each line's account and tax code.
metadata:
  usable-title: Coding review
  usable-summary: Finds miscoded and uncoded transactions and proposes the recode, plus rules to add.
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

# Skill: coding-review 0.3, status draft

# Coding review

Find the lines in a period that look coded to the wrong account or tax code, or that no rule
matched, and propose where each should go. You propose; the accountant makes the change in
Usable. The MCP server is read-only, and a recode is a judgement that is theirs to make.

## What to produce

1. **One line:** client, period, lines screened, proposals made, and lines left for the client.
2. **Proposals grouped by the account they would move to,** biggest group first:

   **To Fees (`E-FEE`), `GST-EXEMPT-0`**

   | Line | Date | Payee | Amount | Now | Proposed | Why |
   | --- | --- | --- | --- | --- | --- | --- |
   | `a41c…` | 3 Jun 2026 | ANZ account fee | $12.50 | Other Expenses (`E-OTHER`), `GST-STANDARD-15` | Fees (`E-FEE`), `GST-EXEMPT-0` | A bank fee is an exempt financial service, so it carries no GST to claim |

   Amount is what moved in the bank. Propose only accounts and tax codes the client has.
3. **Rules worth creating:** "Payee contains `ANZ` and `fee`: Fees, `GST-EXEMPT-0`
   (4 lines this period)". Where a rule exists but did not match, name it and say why.
4. **Left for the client:** lines whose purpose only the client knows. The client-queries
   skill turns them into questions.

## 1. Read the coding through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'accounts_find', 'taxes_find', 'transaction_lines_find', 'transactions_uncoded_find', 'transaction_get', 'rules_find', 'rule_get')]
   ```

2. Screen the period in one `execute`. Usable keeps each day at its New Zealand midnight
   (11:00 or 12:00 UTC the day before), so run from 10:00 UTC the day before the first day to
   10:59:59 UTC on the last: 1 Apr to 30 Jun 2026 is the `span` below. For a book too big for
   the page caps (`lines_more` true), run one month at a time.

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
   async def every(read, pages, **kw):
       rows, page = [], 1
       while True:
           batch = await read(page=page, per_page=50, **kw)
           rows += batch['items']
           if not batch['has_more'] or page == pages:
               return rows, batch['has_more']
           page += 1
   BANK = ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN')  # a bank-fed account, card or loan
   eid = (await entities_find(search='Acme'))['items'][0]['id']
   span = {'entity_id': eid, 'datetime_from': '2026-03-31T10:00:00Z', 'datetime_to': '2026-06-30T10:59:59Z'}
   (accounts, _), taxes, (lines, more), (uncoded, _) = await asyncio.gather(
       every(accounts_find, 3, entity_id=eid), taxes_find(entity_id=eid),
       every(transaction_lines_find, 12, **span), every(transactions_uncoded_find, 10, **span))
   account_tax = {a['id']: a['tax_code'] for a in accounts}
   no_rule = {l['transaction_id'] for l in uncoded}
   txns = {}
   for l in lines:
       txns.setdefault(l['transaction_id'], []).append(l)
   by_payee, screened = {}, 0
   for tid, ls in txns.items():
       if any(l['match_report_id'] or (l['account_code'] or '').endswith('-IRD') for l in ls):
           continue  # a settlement with Inland Revenue, not a coding
       money = [l for l in ls if l['account_code'] in BANK] or [l for l in ls if l['account_code'] == 'L-OWNER-FUNDS-IN']
       moved = round(sum(l['amount'] for l in money), 2)  # negative is money out
       for l in ls:
           if l in money or l['tax_code'] == 'GST-COMP':
               continue
           screened += 1
           now = (l['account_name'], l['account_code'], l['tax_code'])
           by_payee.setdefault(payee(l['desc']), {}).setdefault(now, []).append((l, tid, moved))
   groups = []
   for key, codings in by_payee.items():
       usual = max(codings, key=lambda c: len(codings[c]))
       for now, rows in codings.items():
           l = rows[0][0]
           why = [w for w, hit in (('no rule matched', any(tid in no_rule for _, tid, _ in rows)),
                                   (f'payee usually {usual[1]} {usual[2]}', now != usual),
                                   (f"account usually {account_tax.get(l['account_id'])}", account_tax.get(l['account_id']) not in (None, now[2]))) if hit]
           if why:
               groups.append({'desc': (l['desc'] or '')[:30], 'now': now, 'why': why, 'count': len(rows), 'txn': rows[0][1],
                              'total': round(sum(b for _, _, b in rows), 2),
                              'lines': [(x['id'], nz_day(x['datetime']), b) for x, _, b in rows[:3]]})
   {'screened': screened, 'lines_more': more, 'taxes': [(x['code'], x['rate']) for x in taxes['items']],
    'groups_count': len(groups), 'groups': sorted(groups, key=lambda g: -abs(g['total']))[:12]}
   ```

3. Look closer in a second `execute`, thirty reads at most: the biggest flagged transactions
   (counterparty, matched rule, receipt, `gst_check`), the rules for payees worth one, and the
   accounts the recodes would move to:

   ```python
   import asyncio
   eid = '…'
   ids = ['…']      # `txn` of the biggest groups, at most 18
   payees = ['…']   # one distinctive word per payee worth a rule, at most 6
   targets = ['…']  # a word for each account a recode would move to, at most 6
   txns = await asyncio.gather(*[transaction_get(entity_id=eid, transaction_id=i) for i in ids])
   rules = await asyncio.gather(*[rules_find(entity_id=eid, search=p) for p in payees])
   charts = await asyncio.gather(*[accounts_find(entity_id=eid, search=w) for w in targets])
   {'txns': [(t['id'], t['counterparty'], t['match_rule_desc'], t['has_receipt'], t['gst_check']) for t in txns],
    'rules': {p: [(r['id'], r['desc'], r['account_id']) for r in found['items'][:3]] for p, found in zip(payees, rules)},
    'accounts': {w: [(a['id'], a['code'], a['name'], a['tax_code']) for a in found['items'][:5]] for w, found in zip(targets, charts)}}
   ```

   Where a payee has a rule yet its lines still came back with no rule matched, read the rule
   with `rule_get`: `criteria` says what it matches on and `actions_resolved` what it sets.

## 2. Without Usable

Ask for an export of the period's transactions with date, payee, amount, account and tax code
for each line. The script groups it the same way and lists the payees and accounts coded more
than one way. Cite each line by the export's row instead of a Usable id.

```bash
python3 scripts/coding_screen.py lines.csv
```

## 3. Decide each recode

- **A flag is a reason to look, not a finding.** "No rule matched" includes lines a person coded
  by hand: if the account and tax code fit, leave the line alone and perhaps propose a rule.
- **The payee's usual coding** is the first candidate when most of its lines agree. Otherwise
  choose the account whose name fits what was bought.
- **Tax code:** check the treatment in [references/nz-gst-coding.md](references/nz-gst-coding.md)
  (exempt supplies, zero-rated supplies, what cannot be claimed, records needed to claim). Never
  propose a code with a rate of 1 (`GST-COMP`, `GST-ADJUSTMENT-100`, `GST-PAY-REF-100`): those
  are Usable's internal markers.
- **`gst_check` disagreeing** (`is_agreed` false) means the posted GST no longer matches the tax
  code. Say so in the reason: the GST line is hidden in Usable's transaction view, so the person
  recoding must check it too.
- **Not sure what it was for?** Do not guess. Put it under "Left for the client".
- **Propose a rule** when two or more lines from one payee need the same recode and no rule
  covers them, or when an existing rule points somewhere else.

## 4. Write it up

- New Zealand days and amounts to two decimals with thousands separators. Every proposal cites
  its line id; a group beyond its three lines shown gives its count and total. When
  `groups_count` is over 12, run the screen again with `[12:24]` for the next ones.
- A recode in a period already filed changes that return. Name the period, and suggest the
  gst-return-review skill once the changes are made.
- This skill proposes. It never recodes, creates a rule or tells the client anything.
