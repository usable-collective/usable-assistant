# Usable Assistant for accountants (New Zealand)

New Zealand accounting skills for accountants: GST returns and which clients need GST attention, income and provisional tax, FBT, payroll, IRD letters, coding reviews, year end, client letters and client queries. With Usable connected, they read your clients' figures.

These are the [Usable Assistant skills](https://gousable.com/advisors/skills/nz) for accountants
in New Zealand, made by [Usable](https://gousable.com).

## Install

- **Claude on the web, desktop or mobile, and Cowork:** open **Customize**, then **Plugins**. Select
  **Add marketplace**, enter `usable-collective/usable-assistant`, then install **Usable Assistant for accountants (New Zealand)**.
  It is saved to your account, so Claude Code has it too.
- **Claude Code:** run `/plugin install usable-advisors-nz --marketplace usable-collective/usable-assistant`.

## What is inside

| Skill | What it does | Reads | Version |
| --- | --- | --- | --- |
| `cash-position-brief` | One client's Usable Balance, tax owed and next GST due, briefed for a client call. | Usable, when connected | 0.2, draft |
| `client-docs-request` | A tick-box list of records to ask a client for, with a plain covering note. | What you give it | 0.1, draft |
| `client-letter` | Engagement, annual accounts, reporting and records-reminder letters in the firm's tone. | What you give it | 0.1, draft |
| `client-queries` | Drafts plain-English questions for a client about unexplained transactions. | Usable, when connected | 0.2, draft |
| `coding-review` | Finds miscoded and uncoded transactions and proposes the recode, plus rules to add. | Usable, when connected | 0.2, draft |
| `fbt-calculator` | FBT for a quarter or year from the benefits you list, with the working and due date. | What you give it | 0.2, draft |
| `fyi-reader` | Reads a client's documents, jobs and details from FYI, read-only, in your browser. | Pages you are signed in to | 0.1, draft |
| `group-tax-summary` | GST, income tax and other IRD balances across a group of businesses, with totals. | Usable, when connected | 0.2, draft |
| `gst-return-review` | Checks one client's GST return: GST mismatches, changes since filing, the IRD payment. | Usable, when connected | 0.2, draft |
| `income-tax-check` | Works an IR3 or IR4 through to residual income tax, beside what IRD holds. | Usable, when connected | 0.2, draft |
| `ird-letter-triage` | What an IRD letter or myIR message wants, by when, and what to do next. | What you give it | 0.1, draft |
| `payroll-review` | Recheck a period's PAYE, KiwiSaver, ESCT and student loan, and reconcile to IRD. | What you give it | 0.1, draft |
| `practice-gst-radar` | Which clients have GST overdue, due soon or still open, across the whole book. | Usable, when connected | 0.2, draft |
| `provisional-tax-planner` | Standard, estimation, ratio and AIM side by side: dates, amounts and interest risk. | What you give it | 0.2, draft |
| `xero-reader` | Reads a client's Xero reports, read-only, through Xero's MCP server or your browser. | Pages you are signed in to | 0.1, draft |
| `year-end-checklist` | Work through a small business's year end item by item, and list what is open. | What you give it | 0.1, draft |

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
