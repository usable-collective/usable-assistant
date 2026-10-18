# Income tax rates and settings

The figures `scripts/income_tax.py` uses, each with the Inland Revenue page it came from and the
date it was checked. Change a figure here and in the script together. An income year is named by
the 31 March it ends on: the 2026 year is 1 Apr 2025 to 31 Mar 2026.

## Individual rates (IR3)

### 2026 year and later: from 1 April 2025

| Taxable income | Rate |
| --- | --- |
| $0 to $15,600 | 10.5% |
| $15,601 to $53,500 | 17.5% |
| $53,501 to $78,100 | 30% |
| $78,101 to $180,000 | 33% |
| $180,001 and over | 39% |

- Source: [Tax rates for individuals](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/tax-codes-and-tax-rates-for-individuals/tax-rates-for-individuals)
  ("From 1 April 2025", no end date; page updated 3 Jun 2025), and the
  [Individual income tax return guide 2026, IR3G](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ir3g/ir3g-2026.pdf)
  (August 2026). As at 15 Oct 2026.
- **2027 year (1 Apr 2026 to 31 Mar 2027): TO CONFIRM.** IRD still lists the table above as
  current, and the [Taxation (Annual Rates for 2026-27 ...) Bill commentary](https://www.taxpolicy.ird.govt.nz/-/media/project/ir/tp/publications/2026/2026-27-bill/bc-fbt-simplification-tax-bill.pdf)
  (issued 10 Sep 2026) sets the 2026-27 rates "at the same rates currently specified in schedule 1
  of the Income Tax Act 2007". I could not confirm the bill has been enacted. As at 15 Oct 2026.

### 2025 year: 1 April 2024 to 31 March 2025 (composite)

The thresholds rose on 31 July 2024, part way through the year, so the whole year is taxed at
composite rates.

| Taxable income | Rate |
| --- | --- |
| $0 to $14,000 | 10.5% |
| $14,001 to $15,600 | 12.82% |
| $15,601 to $48,000 | 17.5% |
| $48,001 to $53,500 | 21.64% |
| $53,501 to $70,000 | 30% |
| $70,001 to $78,100 | 30.99% |
| $78,101 to $180,000 | 33% |
| $180,001 and over | 39% |

- Source: [Tax rates for individuals](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/tax-codes-and-tax-rates-for-individuals/tax-rates-for-individuals)
  ("From 1 April 2024 to 31 March 2025"), and
  [Tax Information Bulletin Vol 36 No 7](https://www.taxtechnical.ird.govt.nz/-/media/project/ir/tt/pdfs/tib/volume-36---2024/tib-vol36-no7.pdf)
  (August 2024), which says these are the rates for end-of-year calculations. As at 15 Oct 2026.
- Check figure: IRD's own example in [Provisional tax, IR289](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir200---ir299/ir289/ir289.pdf)
  (April 2025) taxes $62,400 for the 2025 year at $11,205.32; `--example` reproduces it.

### 2022 to 2024 years: from 1 April 2021

| Taxable income | Rate |
| --- | --- |
| $0 to $14,000 | 10.5% |
| $14,001 to $48,000 | 17.5% |
| $48,001 to $70,000 | 30% |
| $70,001 to $180,000 | 33% |
| $180,001 and over | 39% |

- Source for the 2024 year: [Individual income tax return guide 2024, IR3G](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ir3g/ir3g-2024.pdf),
  tax worksheets. As at 15 Oct 2026.
- **2022 and 2023 years: TO CONFIRM.** The 39% rate applies "for the 2021-22 and later income
  years" ([Taxation (Income Tax Rate and Other Amendments) Act 2020](https://www.taxtechnical.ird.govt.nz/new-legislation/act-articles/2021/public-2020-no-65)),
  and TIB Vol 36 No 7 gives the lower bands as the "previous thresholds", but I found no IRD page
  that sets out the whole table for those two years.

### A quirk in IRD's worksheets

The 2025 and 2026 IR3G worksheets print $78,101, not $78,100, as the threshold for the 33% band.
Their own running total at $180,000 ($49,622.51 for 2025, $49,277.50 for 2026) only works with
$78,100, so the script uses $78,100. A worksheet followed to the letter comes out 33 cents lower
for income in that band.

## Independent earner tax credit (IETC)

Up to $520 a year, for net income (income after expenses, before losses brought forward) from
$24,000, abating by 13 cents for each dollar over the abatement threshold. It is worked out on
whole months: the year's entitlement times eligible months over 12. Months count only where the
person was NZ tax resident, neither they nor their partner was entitled to Working for Families,
and they received no main benefit, NZ Super, veteran's pension or overseas equivalent. That is
the accountant's call; the script takes the number of months.

| Year | Abates over | Nil from |
| --- | --- | --- |
| 2022 to 2024 | $44,000 | $48,000 |
| 2025 | $44,000 for 121 days (1 Apr to 30 Jul 2024), $66,000 for 244 days (31 Jul 2024 to 31 Mar 2025) | $70,000 |
| 2026 and later | $66,000 | $70,000 |

- Sources: [Independent earner tax credit (IETC)](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/individual-tax-credits/independent-earner-tax-credit-ietc)
  (updated 31 Mar 2025); IR3G 2024, 2025 (November 2025) and 2026 worksheets; TIB Vol 36 No 7.
  As at 15 Oct 2026.
- IRD's monthly table (IR3G 2024) shows 2 months as $86.66 and 5 as $216.66, so the script cuts
  the result to the cent rather than rounding.
- **TO CONFIRM for the 2025 year:** the IR3G 2025 worksheet does not say to stop the 1 April to
  30 July part at zero when income is over $48,000. The script stops each part at zero, so a
  $60,000 earner gets $347.61, not less. It also abates on whole dollars over the threshold,
  which secondary sources quote from the Taxation (Budget Measures) Act 2024 but which I could not
  read on legislation.govt.nz.
- The IETC reduces tax and RIT but is not refunded: any part above the tax due is lost. Source:
  IR3G 2026, Question 36, and [IETC and residual income tax](https://www.taxtechnical.ird.govt.nz/new-legislation/act-articles/taxation-gst-and-remedial-matters-act-2010/remedial-items/independent-earner-tax-credit-and-residual-income-tax).

## Company rate (IR4)

28% of taxable income, for the 2012 year (2011-12) and later.

- Sources: [IR4 return 2026](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ir4/ir4-2026.pdf)
  (Question 30: "28 cents in the dollar"), [Tax rates for businesses](https://www.ird.govt.nz/income-tax/income-tax-for-businesses-and-organisations/tax-rates-for-businesses)
  (updated 1 Apr 2024), and [New tax rates for companies and savings](https://www.taxtechnical.ird.govt.nz/en/new-legislation/act-articles/taxation-budget-measures-act-2010/new-tax-rates-for-companies-and-savings).
  As at 15 Oct 2026.
- Excess imputation credits become a tax loss to carry forward: the excess divided by 0.28.
  Source: [Company tax return guide 2026, IR4GU](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ir4gu/ir4gu-2026.pdf),
  Box 30G. As at 15 Oct 2026.

## The order credits come off

Both returns take the non-refundable credits first, each stopping at nil, then the refundable
ones, which can leave a credit.

- **IR3:** tax on taxable income (plus any PIE tax to pay), less IETC, less overseas tax paid,
  less imputation credits including those brought forward (an excess carries forward), less
  overpaid PIE tax and the tax credit subtotal (PAYE less ACC earners' levy, schedular tax, RWT on
  interest and dividends, Māori authority credits, tax paid by trustees, partnership and LTC tax
  credits, shareholder AIM credit). The result is RIT; less provisional tax paid, it is the tax
  to pay or the refund. Source: IR3G 2026, Question 36, and the [IR3 return 2026](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ir3/ir3-2026.pdf),
  Box 21A. As at 15 Oct 2026.
- **IR4:** tax at 28%, less overseas tax paid, less imputation credits, less total tax credits
  (schedular tax, RWT and NRWT, dividend RWT, Māori authority credits, partnership, estate or
  trust credits) and RLWT. The result is RIT; less provisional tax paid, it is the tax to pay or
  the refund. Source: IR4 return 2026, Question 30. As at 15 Oct 2026.

## Residual income tax and provisional tax

RIT is "the amount of tax to pay on your taxable income, less any PAYE deducted and any other tax
credits you may be entitled to (except Working for Families)". Provisional tax applies for the next
year when RIT is more than $5,000.

- Sources: [Provisional tax, IR289](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir200---ir299/ir289/ir289.pdf)
  (April 2025), and [Provisional tax](https://www.ird.govt.nz/income-tax/provisional-tax)
  (updated 19 Nov 2025). As at 15 Oct 2026.
