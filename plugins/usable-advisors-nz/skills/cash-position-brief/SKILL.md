---
name: cash-position-brief
description: Prepares a one-page brief on one New Zealand client's money position before a client conversation. It gives their Usable Balance and what it is made of (bank, less the GST, income tax, payroll and staff claims owed), the tax they owe Inland Revenue or are owed, and the GST return due next, as three or four plain sentences a client would follow, then every figure with its source. Use when an accountant says "how is Acme placed", "prep me for a call with the client", "what's their cash position", "how much do they actually have" or "brief me before I ring them". Reads Usable through its MCP server when connected, otherwise works from bank and IRD balances the accountant pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Works without it from bank and IRD balances the accountant provides.
metadata:
  usable-title: Cash position brief
  usable-summary: One client's Usable Balance, tax owed and next GST due, briefed for a client call.
  usable-backing: connected
  usable-status: draft
  usable-shared: usable-mcp.md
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

# Skill: cash-position-brief 0.2, status draft

# Cash position brief

Before a client call the accountant needs the money position in words the client will follow,
with the figures behind them to hand if the client asks.

## What to produce

1. Three or four sentences the accountant could say to the client: what the business can use,
   the largest amounts owed out of it, where it stands with Inland Revenue, and the GST return
   due next. For example:

   > Acme has $12,430.50 it can use: $18,900.00 in the bank, less $5,240.50 of GST and $1,229.00
   > owed to staff. Nothing is overdue with Inland Revenue. Its next GST return, for 1 Aug to
   > 30 Sep 2026, is due on 28 Oct 2026 with $2,910.00 to pay.

2. The figures, each with its source:

   | Figure | Amount | Source |
   | --- | --- | --- |
   | Usable Balance | $12,430.50 | `usable_balance_get`, as at 13 Oct 2026 |
   | GST owed | $5,240.50 | `tax_balances_get`, `amount_position_tax_gst` |
   | Next GST return, 1 Aug to 30 Sep 2026 | $2,910.00 to pay, due 28 Oct 2026 | report `0e2d8410-…` |

3. One closing line on what the brief cannot see (see step 4).

## 1. Read the client through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once for the five reads this needs:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'entity_get', 'usable_balance_get', 'tax_balances_get', 'returns_status_get')]
   ```

2. Run one `execute` that finds the client and reads everything, five reads. Each balance read is
   recomputed on every call, so read it once:

   ```python
   import asyncio

   found = await entities_find(search='Acme', per_page=5)
   if len(found['items']) != 1:
       answer = {'candidates': [(e['id'], e['name'], e['ird_number']) for e in found['items']]}
   else:
       entity_id = found['items'][0]['id']
       entity, balance, tax, position = await asyncio.gather(
           entity_get(entity_id=entity_id),
           usable_balance_get(entity_id=entity_id),
           tax_balances_get(entity_id=entity_id),
           returns_status_get(entity_id=entity_id),
       )
       returns, seen = [], set()
       for r in [position['current'], *position['urgent'], *position['available']]:
           if r and (not r['is_filed'] or r['is_urgent']) and r['report_id'] not in seen:
               seen.add(r['report_id'])
               returns.append(r)
       answer = {
           'client': entity['name'], 'entity_id': entity_id,
           'ird_connected': bool(entity['is_tax_advisor_connected'] or entity['is_tax_owner_connected']),
           'usable_balance': balance['amount_balance'], 'parts': balance['parts'],
           'excluded': balance['excluded'], 'as_at': balance['datetime_transaction_latest'],
           'tax': {k: v for k, v in tax.items() if k.startswith('amount_') and v},
           'periods_owing': tax['periods_outstanding'],
           'returns_open': sorted(returns, key=lambda r: r['datetime_due'] or ''),
       }
   answer
   ```

   With more than one match, show the candidates and ask which; run again with its id. If
   `usable_balance_get` is refused (it is, to a user who cannot see the business's bank accounts),
   run again without it and say the brief has no Usable Balance.

## 2. Without Usable

Ask for the bank balances with their date, the GST and income tax account balances from myIR,
and the next GST period and due date, as a paste or a screenshot. There is no Usable Balance
then: show the bank and the tax owed side by side, and never net one off the other yourself.

## 3. Read the figures

- **The Usable Balance** is the bank less the tax and staff claims owed out of it. Its `parts`
  add up to it: `bank`, then what is owed, such as `tax_gst_filed`, `tax_income_filed` and
  `employee`. `excluded` is what an owner might expect in it and is not: owner funds, and unpaid
  invoices unless the business counts them. Mention an excluded amount only if it is large.
- `amount_balance` is null before the first bank sync: say there is no balance yet.
- **Signs:** in the tax figures and the parts, negative is owed to Inland Revenue (or to staff)
  and positive is money owed to the business. Say "owes" or "is owed"; never print a minus sign
  to the client.
- **Filed and unfiled.** `_filed` is the account as Inland Revenue holds it. `_gst_unfiled` is
  the GST Usable works out for periods not yet filed, on a cash basis. Penalties, interest and
  fees are already inside the filed figure: quote them as "of which", never add them.
- **Overdue** is a return with `is_urgent` true, or an entry in `periods_owing` (by tax type, a
  filed period still owing with penalties or interest, with its report id as `id`). One with
  `under_arrangement` true is on an instalment arrangement: say so, not "overdue".
- **Next due** is the first of `returns_open` by `datetime_due`. `action` gives the direction:
  `pay` or `refund`. A report id of all zeros is the period still running, so call it "current
  period".
- In the sentences, give each tax as its `tax_balances_get` total (`amount_position_tax_gst` is
  filed and unfiled together) and staff claims as the `employee` part, never a sum you made.
  With more than three amounts owed, name the largest two and say "and other amounts owed"; the
  table lists them all. Where a part and its `tax_balances_get` figure disagree, show both.
- If `ird_connected` is false, Usable has no IRD connection for this client, so its tax figures
  are not Inland Revenue's: say so rather than reporting "nothing owed".

## 4. Write it up

- Sentences first, in plain English, about the business, with no tax jargon and no advice.
- Dates as New Zealand days: `2026-08-27T12:00:00Z` is "28 Aug 2026". Amounts to two decimals
  with thousands separators.
- Every row of the table names its source: the read and field, or the return's report id.
- If `as_at` is more than a week old, say the bank feed may be behind.
- Close with what the brief cannot see: provisional and income tax due dates (Usable's reads give
  GST returns only; check myIR), money outside the connected bank accounts, and anything Inland
  Revenue has recorded since Usable last synced, as IRD updates overnight.
- This skill reports. It never pays, files or contacts the client; the accountant decides what to
  say and do.
