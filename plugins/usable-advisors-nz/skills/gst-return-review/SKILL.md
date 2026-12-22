---
name: gst-return-review
description: Reviews one New Zealand client's GST return for one period, before or after it is filed. Finds the transactions whose posted GST disagrees with their tax code, what has moved in the period since the return was filed, and whether the payment to Inland Revenue matches the return, then ranks the findings by the GST at stake with the Usable report, transaction and line ids behind each. Use when an accountant says "review this GST return", "anything wrong with Acme's GST", "what changed since we filed", "has the GST been paid" or "check the GST before I file". Reads Usable through its MCP server when connected, otherwise works from the return's figures and a transaction export the accountant provides.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Without it, needs the return's figures and a transaction export showing each line's GST.
metadata:
  usable-title: GST return review
  usable-summary: 'Checks one client''s GST return: GST mismatches, changes since filing, the IRD payment.'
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

# Skill: gst-return-review 0.3, status draft

# GST return review

Check one client's GST return for one period and tell the accountant what is wrong with it,
biggest first. Lead with GST that disagrees with its tax code: the product's transaction view
hides the GST line, so nobody sees that disagreement on screen.

## What to produce

1. **A verdict line:** client, period, report id, status, what the return comes to, and whether
   Inland Revenue has been paid. "Acme Ltd, 1 Jun to 31 Jul 2026 (`0e2d8410-…`): filed
   26 Aug 2026, $1,240.50 to pay, paid 27 Aug 2026. Two findings, $312.40 of GST at stake."
2. **Findings, largest GST at stake first:**

   | # | Finding | Usable's figures | GST at stake | Ids |
   | --- | --- | --- | --- | --- |
   | 1 | GST posted disagrees with the tax code | GST line $26.09, tax code implies $0.00 | $26.09 | transaction `7c1e…`, line `a41c…` |

   Show both figures wherever two disagree. Say "none found" for each check that came back
   clean, so the accountant knows it ran.
3. **What the accountant may want to do,** one line per finding: recode in Usable, correct the
   difference in the next return or amend this one (step 3), or follow up the payment.
4. **One closing line** on what the review cannot see (step 4).

## 1. Read the return through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'gst_returns_find', 'gst_return_get', 'gst_return_provisional_get', 'gst_return_filed_diff', 'gst_return_payments_find', 'transaction_lines_find', 'transaction_get')]
   ```

2. Read the return, what moved, the payment and the period's lines in one `execute`. Pick the
   period the accountant named; otherwise the latest one that has ended. The period still
   running is not in `gst_returns_find`: read it with `gst_return_provisional_get`, whose id is
   all zeros, and skip the diff and the payments, because nothing is filed or paid yet.

   ```python
   import asyncio
   from datetime import datetime, timedelta

   def nz_day(instant):  # Usable keeps a day as its NZ midnight, 11:00 or 12:00 UTC the day before
       t = datetime.fromisoformat(instant) + timedelta(hours=13) if instant else None
       return f"{t.day} {t.strftime('%b %Y')}" if t else None
   BANK = ('A-BANK', 'L-BANK-CREDIT-CARD', 'L-BANK-LOAN')  # a bank-fed account, card or loan
   eid = (await entities_find(search='Acme'))['items'][0]['id']
   r = max((await gst_returns_find(entity_id=eid))['items'], key=lambda x: x['datetime_to'])
   detail, diff, paid = await asyncio.gather(
       gst_return_get(entity_id=eid, report_id=r['id']),
       gst_return_filed_diff(entity_id=eid, report_id=r['id']),
       gst_return_payments_find(entity_id=eid, report_id=r['id'], per_page=50))
   moved = []
   for bucket, d in diff['buckets'].items():
       for kind in ('added', 'removed'):
           moved += [{'bucket': bucket, 'kind': kind, 'line': x['transaction_line_id'], 'txn': x['transaction_id'],
                      'day': nz_day(x['datetime']), 'gst': x['amount_gst_tax'], 'tax_code': x['tax_code']} for x in d[kind]]
       moved += [{'bucket': bucket, 'kind': 'changed', 'line': c['current']['transaction_line_id'], 'txn': c['current']['transaction_id'],
                  'day': nz_day(c['current']['datetime']), 'gst': round(c['current']['amount_gst_tax'] - c['filed']['amount_gst_tax'], 2),
                  'tax_code': f"{c['filed']['tax_code']} to {c['current']['tax_code']}"} for c in d['changed']]
   lines, page = [], 1
   while page <= 20:
       batch = await transaction_lines_find(entity_id=eid, datetime_from=r['datetime_from'], datetime_to=r['datetime_to'], page=page, per_page=50)
       lines += batch['items']
       if not batch['has_more']:
           break
       page += 1
   txns = {}
   for l in lines:
       t = txns.setdefault(l['transaction_id'], {'rated': False, 'component': False, 'bank': 0.0, 'ird': False})
       t['rated'] = t['rated'] or 0 < (l['tax_rate'] or 0) < 1  # a rate a sale or purchase carries
       t['component'] = t['component'] or (l['tax_code'] == 'GST-COMP' and l['account_code'] == 'L-TAX-GST')
       t['bank'] += abs(l['amount']) if l['account_code'] in BANK else 0
       t['ird'] = t['ird'] or bool(l['match_report_id']) or (l['account_code'] or '').endswith('-IRD')
   gst = [(not t['rated'], t['bank'], tid) for tid, t in txns.items() if (t['rated'] or t['component']) and not t['ird']]
   {'return': {k: r[k] for k in ('id', 'name', 'status', 'datetime_from', 'datetime_to', 'datetime_due', 'sales', 'expenses', 'result')},
    'boxes': detail['current'], 'diff': {k: diff[k] for k in ('sales_amount_total', 'expenses_amount_total', 'amount_total')},
    'moved': sorted(moved, key=lambda m: -abs(m['gst']))[:15], 'moved_count': len(moved),
    'payments': [(p['id'], nz_day(p['datetime']), p['account_code'], p['account_name'], p['amount']) for p in paid['items']],
    'gst_transactions': len(gst), 'check': [tid for _, _, tid in sorted(gst, reverse=True)[:25]], 'lines_more': batch['has_more']}
   ```

3. Read `gst_check` on the transactions in `check`: first the ones with a GST line but no rate
   to attribute it to, then the largest. Run a second `execute` with `nz_day` and `BANK` defined
   as above:

   ```python
   import asyncio
   eid, ids = '…', ['…']  # the client, and `check` from the first execute
   found = []
   for t in await asyncio.gather(*[transaction_get(entity_id=eid, transaction_id=i) for i in ids]):
       g = t['gst_check'] or {}
       if g.get('is_agreed') is False:
           found.append({'txn': t['id'], 'day': nz_day(t['datetime']), 'payee': t['counterparty'] or t['desc'],
                         'gst_line': g['amount_gst_component'], 'from_tax_code': g['amount_gst_from_tax_code'],
                         'at_stake': round(abs(g['amount_gst_component'] - g['amount_gst_from_tax_code']), 2),
                         'lines': [(l['id'], l['account_name'], l['tax_code']) for l in t['lines'] if l['tax_code'] != 'GST-COMP' and l['account_code'] not in BANK]})
   sorted(found, key=lambda f: -f['at_stake'])
   ```

   Report how many of `gst_transactions` were checked. If more remain, offer to check the next 25.

## 2. Without Usable

Ask for the return's figures (the IRD return or the software's GST report), the period's
transactions with each line's GST-inclusive amount, posted GST and rate, and the bank lines
paying Inland Revenue. Put the transactions through the script, which lists every line whose
posted GST differs from what its rate implies, largest first. Cite the export's rows as ids.

```bash
python3 scripts/gst_line_check.py lines.csv
```

## 3. Decide what needs attention

- **GST that disagrees with its tax code** (`is_agreed` false) leads. A GST line beside an exempt
  or zero-rated code usually means the coding changed and the GST did not. Transactions with
  Inland Revenue (matched payments, and its own postings on `-IRD` accounts) are left out: their
  marker codes always disagree, which means nothing.
- **Moved since filing:** `diff['amount_total']` is the change in GST to pay (negative: more
  refund). Lines in `moved` say which transactions; a line's `gst` is its change within its
  bucket, so less GST on purchases means more to pay. Totals that moved with every bucket empty
  mean the return was filed outside Usable: Usable knows how much moved, not which lines. An
  unfiled return always diffs to zero.
- **Fix now or later:** for a filed return that moved, ask the script whether IRD lets the
  difference go in the next return. Output tax is the return's `sales.amount_gst_tax`. The rule
  and its source are in [references/ird-gst-rules.md](references/ird-gst-rules.md).

  ```bash
  python3 scripts/correction_route.py --difference 1450.00 --output-tax 92000.00
  ```

- **Paid:** bank lines (`A-BANK`, or a card's `L-BANK-CREDIT-CARD`, in `payments`) are the money
  that moved: negative paid, positive refunded. Compare their total with `result.total` and
  `result.action`, and the date with `datetime_due`. Lines on accounts other than the bank and
  GST (`L-TAX-GST…`) are interest or
  penalties Inland Revenue charged. No bank line means Usable has matched no payment, not that
  none was made.
- To quote a box, read `boxes`: each key ends in the IRD box number.

## 4. Write it up

- New Zealand days ("28 Aug 2026") and amounts to two decimals with thousands separators
  ("$1,240.50"). Every figure carries its report, transaction or line id.
- Report Usable's figures. The only arithmetic is the difference between two figures Usable
  returned, done in the `execute` code.
- Close with what the review cannot see: GST in Usable is cash basis, so unpaid invoices and
  bills are not in it; Inland Revenue updates overnight; and how many GST transactions were
  checked for a disagreement out of how many.
- This skill reads and reports. It never recodes, files, pays or tells the client anything.
