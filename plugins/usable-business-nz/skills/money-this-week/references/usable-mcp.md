# Reading the business through Usable

Use this when the harness has Usable's MCP server connected: a server with the tools `search`,
`execute` and `skill`, whose instructions mention Usable. If no such server is connected, go to the
skill's path for working from what the owner pastes.

## The two tools

- **`search`** runs Python over the catalogue of reads (`tools`, a list of dicts with `name`,
  `signature`, `description` and `returns`) and returns a `search_token`. Get everything you need in
  one search, because each extra search is another turn:

  ```python
  [(t['name'], t['signature'], t['returns']) for t in tools if t['name'] in ('entities_find', 'usable_balance_get')]
  ```

- **`execute`** runs Python that calls the reads and returns its last expression. Pass the
  `search_token` from the search; one lasts 8 hours. Every read is async and takes keyword
  arguments: `await entities_find(per_page=5)`. To run reads side by side, `import asyncio` and use
  `asyncio.gather`. It takes no keyword arguments (no `return_exceptions`).

## Rules that keep answers right and cheap

- **Find the business first.** `entities_find()` lists the businesses the owner can see. If there
  is one, use it. If there are several, ask which one, by name.
- **Return the answer, not the rows.** Count, sum, sort and filter inside `execute`. A result over
  about 8 KB is cut.
- **At most 30 reads per `execute`**, and lists page: keep reading while `has_more` is true.
- **Dates are UTC instants; days are New Zealand days.** A due date of `2026-08-27T12:00:00Z` is
  28 August in New Zealand.
- **GST in Usable is cash basis.** Invoices not yet paid, and bills not yet paid, are not in it.
- **Signs:** in tax figures, negative is owed to Inland Revenue and positive is owed to the
  business. Say "you owe" or "you are owed"; never show a minus sign.
- **A balance read once.** `usable_balance_get` and `tax_balances_get` are worked out fresh on every
  call, so read each once per answer.
- **Read-only.** The server cannot change anything in Usable.
