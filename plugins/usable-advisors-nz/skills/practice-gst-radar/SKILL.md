---
name: practice-gst-radar
description: Shows which of a New Zealand accounting practice's clients have a GST return overdue, due soon or still open, across the whole client book, with the IRD due date and the amount to pay or refund for each. Use when an accountant asks what GST is due, which clients need GST attention, or for a GST status across all their clients. Reads Usable through its MCP server when connected, otherwise works from a client list the accountant provides.
license: Apache-2.0
compatibility: Best with Usable's MCP server connected. Works without it from a client list the accountant provides.
metadata:
  usable-title: Practice GST radar
  usable-summary: Which clients have GST overdue, due soon or still open, across the whole book.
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

# Skill: practice-gst-radar 0.2, status draft

# Practice GST radar

Give the accountant one view of GST across their client book: who is overdue, who is due
soon, and who has a period that has ended but is not yet filed.

## What to produce

1. One line of counts: overdue, due in the next 14 days, due later, and clients with nothing
   outstanding.
2. A table of every client with something outstanding, overdue first, then by due date:

   | Client | Period | IRD due | Status | To pay or refund | Report |
   | --- | --- | --- | --- | --- | --- |
   | Example Ltd | 1 Jun to 31 Jul 2026 | 28 Aug 2026 | Overdue | $1,240.50 to pay | `0e2d8410-…` |

3. The clients with nothing outstanding, by name only.
4. One closing line on what the view cannot see (see step 4).

## 1. Read the book through Usable

If Usable's MCP server is connected, follow [references/usable-mcp.md](references/usable-mcp.md).

1. Search once for the three reads this needs:

   ```python
   [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('orgs_find', 'entities_find', 'returns_status_get')]
   ```

2. Run one `execute` per page of 25 clients. Each page is 26 reads, inside the limit of 30:

   ```python
   import asyncio
   from datetime import datetime, timedelta, timezone

   NZ = timedelta(hours=13)  # Usable stamps a day at its NZ midnight; adding 13 hours lands on that day
   def day(instant):
       return (datetime.fromisoformat(instant) + NZ).date().isoformat() if instant else None
   today = (datetime.now(timezone.utc) + NZ).date().isoformat()
   soon = (datetime.now(timezone.utc) + NZ + timedelta(days=14)).date().isoformat()

   async def position_read(entity_id):
       try:
           return await returns_status_get(entity_id=entity_id)
       except Exception:
           return None

   page = await entities_find(page=1, per_page=25)
   positions = await asyncio.gather(*[position_read(e['id']) for e in page['items']])

   rows, unreadable = [], []
   for business, position in zip(page['items'], positions):
       if position is None:
           unreadable.append(business['name'])
           continue
       seen = set()
       for r in [position.get('current'), *position.get('available', [])]:
           if not r or r.get('report_id') in seen or (r.get('is_filed') and 'OVERDUE' not in (r.get('status') or '')):
               continue
           seen.add(r.get('report_id'))
           due, ended = day(r.get('datetime_due')), (day(r.get('datetime_to')) or '9999') < today
           state = ('overdue' if 'OVERDUE' in (r.get('status') or '') or (due and due < today) else
                    'due soon' if due and due <= soon else 'open' if ended else 'running')
           rows.append({'client': business['name'], 'state': state, 'period': (day(r.get('datetime_from')), day(r.get('datetime_to'))),
                        'due': due, 'amount': r.get('amount_total'), 'action': r.get('action'), 'report_id': r.get('report_id')})
   {'rows': rows, 'clients': [b['name'] for b in page['items']], 'unreadable': unreadable, 'has_more': page['has_more']}
   ```

   Keep going with `page=2` and on while `has_more` is true.

3. A practice that works across several orgs reads each one: `orgs_find()` lists them, and
   each is read by running `execute` again with its `org_id`. Ask which practice to cover
   if it is not clear.

## 2. Without Usable

Ask the accountant for their client list with each client's GST period and IRD due date, as
a paste or an export from their practice manager. Do the same sorting on that list, and
leave the Report column out.

## 3. Decide what needs attention

The code sorts each unfiled return into a `state`:

- **overdue:** its IRD due date has passed, or Inland Revenue has marked it `OVERDUE`.
- **due soon:** due within 14 days of today, counting New Zealand days.
- **open:** the period has ended, and it is due later.
- **running:** the period has not ended yet.

Read the returns from `current` and `available` (every return whose period has ended), never
from `urgent` alone: `is_urgent` is true for a filed return with tax to pay even once it is paid,
and false for an unfiled return whose figures Usable has not worked out, so it is neither the
overdue list nor the to-file list. A filed return is left out unless Inland Revenue marks it
`OVERDUE`. `action` says which way the money goes: `pay` is tax to pay, `refund` is a refund
owed. A client in `unreadable` refused the read: say so by name, never count it as clear.

## 4. Write it up

- Dates as New Zealand days, written out: a due date of `2026-08-27T12:00:00Z` is
  "28 Aug 2026".
- Amounts to two decimal places with thousands separators, and the direction:
  "$1,240.50 to pay".
- Quote each return's report id so the accountant can open it in Usable. A report id of all
  zeros is the period still running, so call it "current period" instead.
- Close with what the view cannot see: clients the accountant has not added to Usable, and
  anything Inland Revenue has recorded since Usable last synced, because IRD updates its
  data overnight.
- This skill reports. It never files, pays or tells the client anything; say what the
  accountant may want to do and leave it to them.
