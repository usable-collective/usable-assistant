# IRD rules this review relies on

Each rule names the Inland Revenue page it came from, the date that page was last updated, and
when it was checked. An accountant reviews this file before the skill is released. Anything
marked TO CONFIRM was not settled from IRD's own pages.

## The GST rate

- GST is 15% on most taxable supplies. The GST inside a GST-inclusive price is 3/23 of it:
  $100 including GST holds $13.04 of GST. `scripts/gst_line_check.py` uses this.
- Source: <https://www.ird.govt.nz/gst/charging-gst>, page updated 1 Apr 2026, as at 15 Oct 2026.

## Fixing a mistake in a filed GST return

A mistake may be fixed in the next return when either is true:

- the tax difference the mistakes caused is $1,000 or less; or
- the tax difference is no more than the lower of $10,000 and 2% of the GST output tax for the
  return period.

Either way, only if the correction is not being made in the next return mainly to delay paying
tax. Otherwise the original return is fixed in myIR where it can be, or Inland Revenue is asked
to change it. A replacement return is not sent. Telling Inland Revenue about the mistake before
it finds out another way is a voluntary disclosure.

`scripts/correction_route.py` applies the two limits.

- Source: <https://www.ird.govt.nz/managing-my-tax/fixing-mistakes-in-my-return>, page updated
  4 Jun 2026, as at 15 Oct 2026.
- TO CONFIRM: IRD says "2% of your GST output tax for the return period". This skill reads that
  as the period that holds the mistakes, and gives the script that return's
  `sales.amount_gst_tax` (GST on sales before adjustments). Whether the period meant is that one,
  and whether debit adjustments count as output tax here, is for the reviewing accountant.
