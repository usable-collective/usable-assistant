---
name: client-docs-request
description: Drafts the list of documents a New Zealand accountant needs from a client for the year end or a GST period, tailored to what the accountant says about the client (employees, vehicles, property, loans, stock, overseas income), as a checklist the client can tick off, with a short plain-English covering note. Use when an accountant asks "what do I need from the client for year end", "document request list", "records checklist", "what should I ask Acme for", or "chase list for the GST return". Works on what the accountant tells it about the client.
license: Apache-2.0
compatibility: Needs nothing beyond what the accountant says about the client.
metadata:
  usable-title: Client documents request
  usable-summary: A tick-box list of records to ask a client for, with a plain covering note.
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

# Skill: client-docs-request 0.1, status draft

# Client documents request

Draft the request a client can actually act on: a short note saying why the records matter
and by when, and a list of exactly what this client needs to send, nothing that does not apply.

## What to produce

1. **A covering note**, under 120 words, in plain English, from the accountant to the client:
   what the records are for, the period they cover, the date to send them by, how to send them,
   and an offer to help. Placeholders in [square brackets] for anything not supplied.
2. **The checklist**, grouped under plain headings, each line starting with a tick box:

   ```text
   Bank and cards
   [ ] Statements for every business bank account, 1 Apr 2025 to 31 Mar 2026
   [ ] The closing balance on 31 Mar 2026 for each account
   ```

3. For the accountant only, below a line: the facts you assumed and any section you left out
   because nothing said it applied, so they can add it back.

## 1. Find out what applies

From what the accountant says, settle:

- **The job:** year end or a GST period, and the exact dates.
- **The entity:** company, sole trader, partnership or trust.
- **What the business has:** employees, vehicles, stock, rental or business property, a home
  office, loans (including owner and related-party loans), overseas income or assets,
  investments, assets bought or sold.
- **The deadline** and how the client should send things (portal, email, drop-off).

Ask only for what you cannot tell, in one short message. If the accountant says "the usual",
use the "every client" sections and say which others you left out.

## 2. Build the list

Take the matching sections from [references/document-list.md](references/document-list.md):
the "every client" section for the job, then one section for each thing that applies. Then:

- Put in the real dates in place of "the year".
- Drop lines that do not fit (no credit card, no rental property).
- Leave out anything the accountant already has (a connected bank feed, last year's asset
  register); say so in the accountant-only notes.
- Keep the source notes out of the client's copy. They are there for the accountant.

## 3. Write the covering note

- Second person, warm and short. Why first, then what: "To finish your accounts for the year to
  31 Mar 2026 and file your tax return, we need a few records from you."
- One date, written out ("Please send these by 15 May 2026."), or [date] if none was given.
- No jargon on the client side: "money you took out of the business", not "drawings"; "tax
  code form (IR330)" rather than the form number alone.
- If the accountant gave an example of their own letters, match its tone and sign-off.
- Nothing in it is tax advice. It asks for records; the accountant decides what they mean.

## 4. Hand it over

Give the note and the list ready to paste into an email or the practice's portal. This skill
never sends anything to the client; the accountant reviews and sends it.
