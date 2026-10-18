---
name: year-end-checklist
description: Runs the year-end job for a small New Zealand business as a checklist the accountant works through with the agent, marking each item done, open or not relevant. Covers bank and balance sheet reconciliations, debtors and creditors, fixed assets and depreciation, stock, GST reconciled to the returns, payroll, shareholder current accounts and deemed dividends, provisional tax and residual income tax, the IR4 or IR3, financial statements and the Companies Office annual return. Ends with the open items as an action list. Use when an accountant says "start the year end for Acme", "what's left on the year end", "year-end checklist", or "where are we up to with the annual accounts". Works on what the accountant tells it and the documents they share.
license: Apache-2.0
compatibility: Needs nothing beyond what the accountant shares in the conversation.
metadata:
  usable-title: Year-end checklist
  usable-summary: Work through a small business's year end item by item, and list what is open.
  usable-backing: free
  usable-status: draft
  usable-version: '0.1'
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

# Skill: year-end-checklist 0.1, status draft

# Year-end checklist

Keep a client's year end moving: every item on the list marked done, open or not relevant,
with the evidence for each, and the open items turned into a short action list.

## What to produce

1. One line: the client, the year end, and counts of done, open and not relevant.
2. The checklist, section by section, in the order of
   [references/year-end-checklist.md](references/year-end-checklist.md):

   | # | Item | Status | Evidence or note |
   | --- | --- | --- | --- |
   | B1 | Every bank account reconciled at balance date | Done | ANZ 00 and 01 agree to 31 Mar 2026 statements |
   | H2 | Overdrawn shareholder current account | Open | Overdrawn from Aug 2025; interest not yet charged |

3. The open items as an action list, most consequential first, each with who acts (accountant
   or client) and any due date as a New Zealand day.

## 1. Start or pick up the job

- **Starting:** confirm the client, entity type, balance date, GST basis and period, and
  whether the client is linked to the practice's extension of time. Every item starts Open.
  Mark items Not relevant from what the accountant says (no employees, no stock, sole trader),
  never by assumption.
- **Picking up** ("what's left on the year end"): ask for the last state of the checklist, or
  the file notes, and carry it on. Do not reset items already marked.

## 2. Work through the list

Load [references/year-end-checklist.md](references/year-end-checklist.md) and take the
sections in order. For each item:

- Ask for, or read, the evidence the item names: a reconciliation, a schedule, an IRD
  statement, a resolution. An item is **Done** only when that evidence is on file.
- When the accountant says it is done without evidence, mark it Done and note "per
  accountant".
- When something is wrong (a reconciliation that does not agree, a suspense balance), keep the
  item Open and write the gap in the note, with the figure as the accountant gave it.

Take a section at a time rather than asking about every item at once, and skip sections already
marked Not relevant.

## 3. Watch the items that cost money if missed

Say these plainly when they are open, with the reason:

- **Bad debts** not written off in the books before balance date cannot be deducted this year.
- **An overdrawn shareholder current account** without interest at the prescribed rate may lead
  to fringe benefit tax or a deemed dividend.
- **Residual income tax over $5,000** makes the client a provisional taxpayer next year.
- **The return and the end-of-year tax** have fixed due dates; give them from the reference.

The rates, thresholds and dates are in the reference with their sources. Quote them; this skill
does not work out depreciation, interest or tax. Those figures come from the practice's
software or the accounts, and the item stays Open until they are in.

## 4. Write it up

- The checklist table and the action list, nothing else.
- New Zealand days written out ("7 Jul 2026"); amounts to two decimals with thousands separators.
- Where a reference item is marked TO CONFIRM, say the figure is unconfirmed.
- This skill keeps the list. It never posts a journal, files a return or sends anything to the
  client. Say what the accountant may want to do and leave it to them.
