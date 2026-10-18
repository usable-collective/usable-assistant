---
name: income-tax-check
description: Walks a New Zealand accountant through an IR3 (individual) or IR4 (company) income tax computation from the figures they give it. It works tax on taxable income at the year's rates, then the independent earner tax credit, overseas tax, imputation credits, PAYE, RWT and the other credits, down to residual income tax (RIT) and the tax to pay or refund after provisional tax. A script does all the arithmetic. When Usable is connected it adds what Inland Revenue holds on the client's income tax account. Use when an accountant says "check this IR3", "check the IR4", "work out the company's tax", "what's the RIT", "what will they owe for the year", or asks whether provisional tax will apply. Reads Usable through its MCP server when connected, otherwise works only from the figures given.
license: Apache-2.0
compatibility: Needs Python 3.10 or later for the computation. Usable's MCP server, when connected, adds the IRD position.
metadata:
  usable-title: Income tax check
  usable-summary: Works an IR3 or IR4 through to residual income tax, beside what IRD holds.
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

# Skill: income-tax-check 0.2, status draft

# Income tax check

Lay out an income tax computation the accountant can check line by line, and set it beside what
Inland Revenue's account shows. The accountant prepares and files the return; this checks the
arithmetic and says where the figures came from.

## What to produce

1. The computation, line by line as the script gives it, with the rates it used:

   | Line | Amount |
   | --- | --- |
   | Taxable income | $62,400.00 |
   | Tax on taxable income (2025 composite rates) | $11,205.32 |
   | Less PAYE (less ACC earners' levy) | $1,610.00 |
   | **Residual income tax** | **$9,595.32 to pay** |
   | Less provisional tax paid | $0.00 |
   | **Tax to pay** | **$9,595.32** |

   Show the band workings under the tax line when the accountant wants to check them.
2. One line on RIT: the amount, to pay or a credit, and whether it is over the $5,000 provisional
   tax threshold.
3. What Usable shows Inland Revenue holding on the income tax account (step 3), beside the
   computation and not netted against it.
4. Anything carried forward (excess imputation credits, a company's loss from them, overseas tax
   or IETC not used), and every figure still to be confirmed.

## 1. Gather the figures

Ask for what the computation needs, from the client's documents (summary of income, interest
and dividend statements, the accounts), never from memory:

- the return, IR3 or IR4, and the income year, named by the 31 March it ends on;
- taxable income, which the accountant has worked out (this skill does not build it from the
  accounts);
- for an IR3: net income if it differs from taxable income (losses brought forward), and the
  whole months the person met the IETC conditions, which [references/rates.md](references/rates.md)
  lists and the accountant decides;
- the credits: PAYE less ACC earners' levy, schedular tax, RWT on interest and dividends,
  imputation credits (and any brought forward), Māori authority credits, partnership, LTC or
  trustee credits, overseas tax that may be claimed, a PIE outcome, RLWT for a company;
- provisional tax paid for the year.

If a figure is missing, ask. Treat it as nil only when the accountant says it is.

## 2. Run the computation

Never work the tax out yourself. Write the figures as JSON and run the script:

```bash
python3 scripts/income_tax.py --text <<'EOF'
{"return": "IR3", "year": 2026, "taxable_income": 50000, "ietc_months": 12,
 "tax_deducted": 7000, "rwt_interest": 150, "imputation_credits": 500}
EOF
```

- Field names are in `python3 scripts/income_tax.py --help` and at the top of the script.
  Without `--text` the output is JSON, with the band workings under the tax line.
- An unknown field, a negative credit or a year it holds no rates for is an error, never a
  silent nil: fix the input and run it again.
- `--example` runs Inland Revenue's own example from its provisional tax guide ($62,400 for the
  2025 year, RIT $9,595.32) and a company. Run it if a result looks wrong.
- It holds the 2022 to 2027 years. The rates for 2022, 2023 and 2027 are marked TO CONFIRM in
  [references/rates.md](references/rates.md); say so whenever one of those years is used.

## 3. Read the IRD position through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once for the three reads this needs:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'entity_get', 'tax_balances_get')]
   ```

2. Run one `execute` that finds the client and reads its income tax position, three reads:

   ```python
   import asyncio

   found = await entities_find(search='Aroha Smith', per_page=5)
   if len(found['items']) != 1:
       answer = {'candidates': [(e['id'], e['name'], e['ird_number']) for e in found['items']]}
   else:
       entity_id = found['items'][0]['id']
       entity, tax = await asyncio.gather(entity_get(entity_id=entity_id), tax_balances_get(entity_id=entity_id))
       answer = {
           'client': entity['name'], 'entity_id': entity_id, 'ird_number': entity['ird_number'],
           'ird_connected': bool(entity['is_tax_advisor_connected'] or entity['is_tax_owner_connected']),
           'income_tax': tax['amount_position_tax_income'],
           'income_tax_filed': tax['amount_position_tax_income_filed'],
           'income_tax_unfiled': tax['amount_position_tax_income_unfiled'],
           'periods_owing': tax['periods_outstanding'].get('INCOME', []),
       }
   answer
   ```

   With more than one match, show the candidates and ask which; run again with its id.

What the figures mean:

- Negative is owed to Inland Revenue; positive is a credit Inland Revenue holds for the client.
- `amount_position_tax_income_filed` is the income tax account as Inland Revenue holds it: every
  year together, with provisional tax paid, penalties and interest. So it will rarely equal this
  year's RIT. Show both and let the accountant read the difference; do not reconcile them.
- `periods_owing` lists filed income tax periods still owing with penalties or interest, each
  with its report id (`id`), what is owing (`total`), and `under_arrangement` when an instalment
  arrangement covers it.
- If `ird_connected` is false, these are not Inland Revenue's figures: say Usable has no IRD
  connection for this client, and leave the section out.
- `returns_status_get` covers GST returns only, so it adds nothing to an income tax check.
- Cite the account balance as "Usable `tax_balances_get`, entity `<id>`, read on <date>", and a
  period owing by its report id.

## 4. Without Usable

Ask for the income tax account balance from myIR, as a paste or a screenshot, and show it in the
same place marked "from myIR, as given". With none, say the IRD position was not checked.

## 5. Write it up

- The computation as the script lays it out, then RIT, then the IRD position, then what is
  carried forward and the notes the script returned.
- Amounts to two decimals with thousands separators. Dates as New Zealand days, written out.
- Name the rates used, and quote any TO CONFIRM from [references/rates.md](references/rates.md).
- Say plainly what the script does not cover when it applies: trusts and estates (IR6) and Māori
  authorities, building taxable income from the accounts, losses carried forward, the per-source
  limit on overseas tax (worked on the IR1261), the foreign investor tax credit, student loan, ACC
  levies, Working for Families, and donation credits (claimed on an IR526). For a non-standard
  balance date, the accountant names the income year the return belongs to.
- Present it as a draft for the accountant to check. It never files or tells the client
  anything; say what the accountant may want to look at, such as a credit or provisional tax.
