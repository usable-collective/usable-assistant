---
name: group-tax-summary
description: Summarises the Inland Revenue position across a group of related New Zealand businesses, such as a family's companies and trusts. It gives the GST, income tax, payroll and other tax balances of each business with group totals, and puts anything overdue first. Use when an accountant asks for a "group tax summary", "tax across the Smith family entities", "what does the group owe IRD", or the tax position of a set of related companies and trusts. Usable has no field that groups businesses, so it asks the accountant which businesses form the group. Reads Usable through its MCP server when connected, otherwise works from IRD balances the accountant pastes.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Works without it from IRD balances the accountant provides, with Python 3.10 or later for the totals.
metadata:
  usable-title: Group tax summary
  usable-summary: GST, income tax and other IRD balances across a group of businesses, with totals.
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

# Skill: group-tax-summary 0.2, status draft

# Group tax summary

Give the accountant the whole group's position with Inland Revenue in one place: what each
business owes or is owed for each tax, the totals, and what is overdue.

## What to produce

1. **Overdue first**: every overdue return or period, by business, then any on an instalment
   arrangement, listed apart:

   | Business | Tax | Period to | IRD due | Owing | Report |
   | --- | --- | --- | --- | --- | --- |
   | Smith Holdings Ltd | GST | 31 Jul 2026 | 28 Aug 2026 | $1,240.50 | `0e2d8410-…` |

2. **One table per tax type**, businesses as rows and a totals row:
   - GST: filed (IRD), of which penalties, of which interest, unfiled (Usable), GST total.
   - Income tax: filed (IRD), unfiled, income tax total.
   - Payroll and other: payroll, other.
   - All taxes: each business's total tax position, and the group's.
3. One closing line on what the summary cannot see (see step 5).

## 1. Agree the group

Usable has no field that groups businesses: a business carries a name, IRD number and country,
and an org is a practice or a business, not a group. So ask the accountant which businesses form
the group; never decide it from a shared surname. To help them choose, list the candidates:

```python
page = await entities_find(search='Smith', per_page=25)
[(e['id'], e['name'], e['ird_number']) for e in page['items']]
```

Show names and IRD numbers, and use only the ids the accountant confirms. A business in another
org is read by running `execute` again with that org's `org_id`.

## 2. Read the group through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once for the four reads this needs:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'entity_get', 'tax_balances_get', 'returns_status_get')]
   ```

2. Run one `execute` for up to 10 businesses: three reads each, inside the limit of 30. Each
   balance read is recomputed on every call, so read each business once:

   ```python
   import asyncio

   ids = ['6f1c…', '0a9e…']  # the businesses the accountant confirmed, at most 10
   entities = await asyncio.gather(*[entity_get(entity_id=i) for i in ids])
   taxes = await asyncio.gather(*[tax_balances_get(entity_id=i) for i in ids])
   positions = await asyncio.gather(*[returns_status_get(entity_id=i) for i in ids])

   fields = ['amount_position_tax_gst', 'amount_position_tax_gst_filed', 'amount_position_tax_gst_unfiled',
             'amount_position_tax_gst_filed_penalties', 'amount_position_tax_gst_filed_interest',
             'amount_position_tax_income', 'amount_position_tax_income_filed', 'amount_position_tax_income_unfiled',
             'amount_position_tax_payroll', 'amount_position_tax_other', 'amount_position_tax']
   rows, overdue, totals = [], [], {f: 0.0 for f in fields}
   for entity, tax, position in zip(entities, taxes, positions):
       row = {'business': entity['name'], 'entity_id': entity['id'],
              'ird_connected': bool(entity['is_tax_advisor_connected'] or entity['is_tax_owner_connected'])}
       for f in fields:
           row[f] = tax[f]
           totals[f] = round(totals[f] + tax[f], 2)
       rows.append(row)
       seen = set()
       for kind, periods in tax['periods_outstanding'].items():
           for p in periods:
               seen.add(p.get('id'))
               overdue.append({'business': entity['name'], 'tax': kind, 'report_id': p.get('id'),
                               'to': p.get('datetime_to'), 'due': p.get('datetime_due'),
                               'owing': p.get('total'), 'arranged': p.get('under_arrangement')})
       for r in position['urgent']:
           if r['report_id'] not in seen:
               overdue.append({'business': entity['name'], 'tax': 'GST', 'report_id': r['report_id'],
                               'to': r['datetime_to'], 'due': r['datetime_due'], 'status': r['status'],
                               'amount': r['amount_total'], 'action': r['action']})
   {'rows': rows, 'totals': totals, 'overdue': overdue}
   ```

3. More than 10 businesses: run one `execute` per 10, then put every run's `rows` into one list
   and total them with the script, so the sums never happen in your head:

   ```bash
   python3 scripts/group_totals.py rows.json
   ```

## 3. Without Usable

Ask for each business's balances from myIR (GST, income tax, PAYE and any other tax) as a paste
or an export, and any period overdue. Write them as rows and run the script, which totals each
column and, with `--row-total`, each business:

```bash
python3 scripts/group_totals.py --row-total gst,income_tax,payroll,other rows.json
```

Leave the filed and unfiled split and the Report column out.

## 4. Read the figures

- **Signs:** negative is owed to Inland Revenue; positive is a credit Inland Revenue holds.
  Write "$1,240.50 owed" or "$310.00 credit", never a bare minus sign.
- `_filed` is the account as Inland Revenue holds it. `_gst_unfiled` is the GST Usable works out,
  on a cash basis, for periods not yet filed. Penalties and interest are already inside the
  filed GST figure: show them as "of which" and never add them to it.
- `amount_position_tax` is a business's whole position: GST, income tax, payroll and other.
- **Overdue** comes from two places: `periods_outstanding` (by tax type, a filed period still
  owing with penalties or interest, its report id as `id`) and `urgent` GST returns (past due with
  tax to pay, or marked overdue). The code keeps one entry for a return in both. An entry with
  `arranged` true is on an instalment arrangement: list it apart, not as overdue.
- If a business's `ird_connected` is false, its filed figures are not Inland Revenue's: mark the
  row "no IRD connection in Usable" and say the totals do not cover what it owes IRD.
- `returns_status_get` covers GST only, so income tax has no due dates here.

## 5. Write it up

- Overdue first, oldest due date first. Then the tables, each with its totals row.
- Dates as New Zealand days: `2026-08-27T12:00:00Z` is "28 Aug 2026". Amounts to two decimals
  with thousands separators.
- Every figure is cited: the business's entity id and the read for balances, the report id for a
  return or period. A report id of all zeros is the GST period still running.
- Close with what the summary cannot see: businesses the accountant did not name, provisional and
  income tax due dates (check myIR), and anything Inland Revenue has recorded since Usable last
  synced, as IRD updates overnight.
- This skill reports. It never pays, files or contacts anyone; the accountant decides what to do.
