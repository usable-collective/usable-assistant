# Usable Assistant for business owners (New Zealand)

New Zealand money skills for business owners: how the business is doing this week, the GST you are heading for, how much to keep aside for tax, where the money went, and what your accountant needs from you. With Usable connected, they read your own figures.

These are the [Usable Assistant skills](https://gousable.com/business/skills/nz) for business owners
in New Zealand, made by [Usable](https://gousable.com).

## Install

- **Claude on the web, desktop or mobile, and Cowork:** open **Customize**, then **Plugins**. Select
  **Add marketplace**, enter `usable-collective/usable-assistant`, then install **Usable Assistant for business owners (New Zealand)**.
  It is saved to your account, so Claude Code has it too.
- **Claude Code:** run `/plugin install usable-business-nz --marketplace usable-collective/usable-assistant`.

## What is inside

| Skill | What it does | Reads | Version |
| --- | --- | --- | --- |
| `accountant-questions` | What your accountant needs from you: unexplained payments, as quick questions. | Usable, when connected | 0.2, draft |
| `bank-statement-summary` | Totals a pasted bank export: money in and out by month, and the biggest payees. | What you give it | 0.1, draft |
| `gst-ahead` | What GST you're heading for this period, when it's due, and whether any is overdue. | Usable, when connected | 0.3, draft |
| `money-this-week` | How the business is doing: what you can use, money in and out this week, what's due. | Usable, when connected | 0.2, draft |
| `spending-check` | Where the money went: biggest payees and costs, what changed, likely subscriptions. | Usable, when connected | 0.2, draft |
| `tax-set-aside` | How much to keep aside for tax: the GST and income tax Usable shows owed or building. | Usable, when connected | 0.3, draft |

## What it reads and sends

The skills fetch nothing from the internet and send nothing anywhere. A skill that reads
**Usable** does so through Usable's MCP server, and only once you have connected it. A skill that
reads **pages you are signed in to**, such as FYI or Xero, reads what your browser shows and
changes nothing. The rest work from what you paste or upload. Their scripts are plain Python that
run on your own computer, with no network access.

Every skill is read-only: it never files, pays, sends, recodes or deletes anything, and never asks
for a password.

## Drafts

A skill marked **draft** has not yet been signed off by Usable's reviewing accountant. Answers from
it end with a line saying so, and its rates, rules and wording may still change.

## Licence

Apache-2.0: see [LICENSE](LICENSE) and [NOTICE](NOTICE). "Usable" is a trade name of Usable
Limited and is not licensed by the Apache License.
