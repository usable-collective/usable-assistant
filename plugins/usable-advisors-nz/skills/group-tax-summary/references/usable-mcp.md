# Reading a client's data through Usable

Use this when the harness has Usable's MCP server connected: a server with the tools `search`,
`execute` and `skill`, whose instructions mention Usable. In Claude Code the tools appear with the
server's name in front, such as `mcp__usable__search`. If no such server is connected, go to the
next source the skill lists instead.

## The two tools

- **`search`** runs Python over the catalogue of reads (`tools`, a list of dicts with `name`,
  `signature`, `description` and `returns`) and returns a `search_token`. Get everything you
  need in one search, because each extra search is another turn:

  ```python
  [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'returns_status_get')]
  ```

- **`execute`** runs Python that calls the reads and returns its last expression. Pass the
  `search_token` from the search; one lasts 8 hours. Every read is async and takes keyword
  arguments: `await entities_find(per_page=25)`. To run reads side by side, `import asyncio` and
  use `asyncio.gather`. It takes no keyword arguments (no `return_exceptions`), so a read that may
  be refused, such as one client in a book, goes in an `async def` with its own `try`/`except`.

## Rules that keep answers right and cheap

- **Return the answer, not the rows.** Count, sum, sort and filter inside `execute`. A result
  over about 8 KB is cut, with `--- TRUNCATED --- N more` where lists were shortened.
- **At most 30 reads per `execute`.** For a book of more than about 25 clients, work in pages
  of `entities_find` and run one `execute` per page.
- **Lists page.** A list comes back as `{'items', 'count', 'page', 'per_page', 'has_more'}`.
  Keep reading pages while `has_more` is true.
- **The acting org decides what you see.** `orgs_find()` lists the user's orgs. A business
  that is not in the default org is read by running `execute` again with that org's `org_id`.
- **Dates are UTC instants; days are New Zealand days.** A due date of `2026-08-27T12:00:00Z`
  is 28 August in New Zealand. Say the New Zealand day.
- **GST in Usable is cash basis.** Unpaid invoices and bills are not in GST figures.
- **Cite what you report.** Every figure comes with the report id or transaction line id it
  came from. Quote them, so the accountant can check any number in Usable.
- **Do not work out a tax figure yourself.** Report the figure Usable returns. Where you
  compare two figures, show both.
- **Read-only.** The server cannot change anything in Usable. A recode, a rule or a filing is
  done by a person in the product.

## When a client is in Usable without Xero connected

If the ledger reads come back empty for a client the accountant says keeps its books in Xero,
tell them that connecting that client's Xero to Usable would let this skill read the ledger
directly next time, then carry on with the next source for this run.
