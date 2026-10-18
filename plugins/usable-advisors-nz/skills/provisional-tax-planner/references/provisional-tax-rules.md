# Provisional tax rules, rates and dates

Every figure here was read on 15 Oct 2026. `scripts/provisional_tax.py` holds the same figures;
when one changes, change both. "Page updated" is the date IRD shows on the page.

Sources, cited below by letter:

- **[O]** Provisional tax (page updated 19 Nov 2025): <https://www.ird.govt.nz/income-tax/provisional-tax>
- **[S]** Standard option (page updated 1 Apr 2025):
  <https://www.ird.govt.nz/income-tax/provisional-tax/provisional-tax-options/standard-option>
- **[E]** Estimation option (page updated 1 Apr 2025):
  <https://www.ird.govt.nz/income-tax/provisional-tax/provisional-tax-options/estimation-option>
- **[R]** Ratio option (page updated 1 Apr 2025):
  <https://www.ird.govt.nz/income-tax/provisional-tax/provisional-tax-options/ratio-option>
- **[M]** Accounting income method (page updated 28 Apr 2021):
  <https://www.ird.govt.nz/income-tax/provisional-tax/provisional-tax-options/accounting-income-method-aim>
- **[I]** Interest on provisional tax (page updated 9 Sep 2025):
  <https://www.ird.govt.nz/income-tax/provisional-tax/interest-on-provisional-tax>
- **[P]** Payment dates for provisional tax (page updated 17 Jun 2021):
  <https://www.ird.govt.nz/income-tax/provisional-tax/paying-your-provisional-tax/payment-dates-for-provisional-tax>
- **[U]** Interest on overpayments and underpayments, UOMI (page updated 8 Jul 2026):
  <https://www.ird.govt.nz/managing-my-tax/penalties-and-interest/interest-on-overpayments-and-underpayments>
- **[G]** Provisional tax guide IR289, April 2025:
  <https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir200---ir299/ir289/ir289.pdf>
- **[L]** Income Tax Act 2007 (latest version, read 15 Oct 2026), sections RA 13, RC 3, RC 5, RC 9,
  RC 10, RC 13, RC 14 and schedule 3: <https://www.legislation.govt.nz/act/public/2007/97/en/latest/>
- **[H]** Public holidays and anniversary dates, Employment New Zealand (page updated 25 Sep 2026):
  <https://www.employment.govt.nz/leave-and-holidays/public-holidays/public-holidays-and-anniversary-dates>

## Who pays

| Rule | Figure | Source |
| --- | --- | --- |
| Provisional tax is compulsory when last year's residual income tax (RIT) was more than | $5,000 | [O], [L] RC 3 |
| No obligation when last year's RIT was | $5,000 or less | [L] RC 3(3) |
| Voluntary provisional taxpayer: paid more than $5,000 by the final instalment and expected to be liable | $5,000 | [L] RC 4, [G] p28 |

A **new provisional taxpayer** (RIT $60,000 or more in the year it starts a taxable activity, with
RIT of $5,000 or less, or no taxable activity, in the previous 4 years) can face interest even
without a prior-year liability. For a 31 March balance date, interest is on 3 instalments if the
activity starts before 29 July, 2 if before 16 December, otherwise 1 [I], [G] p31.

## The four options

**Standard** [S], [G] p9, [L] RC 5:

- 105% of last year's RIT. Uplifted amounts are truncated to whole dollars [L] RC 5(4B).
- 110% of the RIT from 2 years ago for an instalment when the client has an extension of time to
  file last year's return and has not filed it by that instalment date. Never for the final
  instalment, which always uses 105% of last year (expected, if still not filed) [S], [L] RC 5(3).
- Without an extension of time, always 105% of last year, even if the return is filed late [S].
- A return filed on the first working day after a weekend or holiday instalment date counts as
  filed on the date [L] RC 5(3B).
- If the RIT from 2 years ago was $5,000 or less and last year's return is filed after the first
  instalment: 2 instalments (dates D and F) if filed by date D, otherwise 1 (date F) [L] RC 13, RC 14,
  [G] p12.
- Each instalment = (provisional tax × instalment number ÷ total instalments) less provisional tax
  already due, truncated to dollars; the last one carries any difference [L] RC 9(2), RC 10.
- A client expecting RIT of $60,000 or more may pay the final instalment as expected RIT less tax
  already paid, and stay on the standard method [L] RC 10(5), [G] p12.
- May move to estimation or AIM during the year; not to the ratio method [S].

**Estimation** [E], [G] p13:

- The client's fair and reasonable estimate of this year's RIT, spread over the instalments; it can
  be revised up to the final instalment date. $0 is allowed.
- Interest runs from each instalment date on the gap between tax paid and the actual RIT for that
  share of the year. A shortfall penalty may apply if the estimate was not fair and reasonable
  (20% for not taking reasonable care) [G] p21.
- Once chosen, the client cannot go back to the standard method that year [G] p14. Moving from
  standard to estimation part-way means interest as if estimated all year [I].

**GST ratio** [R], [G] p15:

- Eligibility, all required: GST registered and in business for the whole previous tax year;
  last year's RIT more than $5,000 and up to $150,000; monthly or 2-monthly GST returns; not a
  partnership; a ratio between 0% and 100%; elected before the income year starts.
- Ratio = RIT ÷ total GST-inclusive taxable supplies for the same year, rounded down to 1 decimal
  place [G] p16. If last year's figures are not available, the year before is used [L] RC 8(3).
- Each instalment = ratio × taxable supplies in the 2-month period (2 monthly returns for monthly
  filers) [L] RC 11. IRD's worked example truncates to cents [G] p17.
- Must stop if GST becomes 6-monthly, a GST return is 60 days overdue, or a return shows RIT
  under $5,000 or over $150,000 [R].

**AIM** [M], [G] p6:

- Individuals and companies with annual gross income of $5,000,000 or less, using AIM-capable
  software from an approved provider [M], [L] RC 5(5B).
- Pays only on profit, period by period; overpayments can be refunded during the year [M].
- Can be joined part-way from standard or ratio before the final instalment if all payments to
  date were made; from estimation only by the first instalment date. Cannot be left during the
  year [G] p7.

## Interest (UOMI) by option

| Option | Interest | Source |
| --- | --- | --- |
| Standard, RIT under $60,000 (safe harbour) | None until the day after the terminal tax date, even if instalments were late (from the 2022 to 23 year) | [I], [G] p23 |
| Standard, RIT $60,000 or more | From the day after the final instalment on RIT less tax paid. A late or short earlier instalment is charged from its date on the lesser of the instalment due and RIT ÷ number of instalments, less paid | [I], [G] p23 |
| Estimation | From each instalment date on the shortfall against the actual RIT's share; credit interest on overpayments | [I] |
| GST ratio | None during the year if paid as calculated; from the terminal tax date on anything unpaid | [R], [G] p27 |
| AIM | None if paid as the software calculates; none paid on overpayments | [I], [G] p27 |

- No interest either way on $100 or less [I].
- Interest = tax × rate × days ÷ 365, counting the first and last day [G] p24.
- The standard method's concessions do not apply to a company associated with a person not on
  the standard or ratio method, or under an avoidance arrangement [I].
- Late payment penalties: 1% the day after the due date, 4% more 7 days later [G] p20.

**Rates** [U]:

| From | Charged on underpayments | Paid on overpayments |
| --- | --- | --- |
| 16 Jan 2026 (current at 15 Oct 2026) | 8.97% | 2.25% |
| 8 May 2025 | 9.89% | 3.27% |
| 16 Jan 2025 | 10.88% | 4.30% |
| 29 Aug 2023 | 10.91% | 4.67% |
| 9 May 2023 | 10.39% | 3.53% |
| 17 Jan 2023 | 9.21% | 2.31% |
| 30 Aug 2022 | 7.96% | 1.22% |

IRD changes these from time to time; the script carries the latest rate forward and says so.

## Instalment dates

Schedule 3, part A of the Income Tax Act 2007 gives columns A, A1, B, B1, C, C1, D, D1, E, E1, F and
F1 for each balance-date month [L]. They fall in months 3 to 14 of the income year, on the 28th,
with two exceptions: a date that would be 28 December is **15 January**, and one that would be
28 April is **7 May**.

| Option | Columns | 31 March balance date | Source |
| --- | --- | --- | --- |
| Standard or estimation | B, D, F | 28 Aug, 15 Jan, 7 May | [L] RC 9(3), [P] |
| Standard or estimation, 6-monthly GST | C, F | 28 Oct, 7 May | [L] RC 9(5), [G] p8 |
| GST ratio | A to F | 28 Jun, 28 Aug, 28 Oct, 15 Jan, 28 Feb, 7 May | [L] RC 9(6), [P] |
| AIM, 2-monthly (or 6-monthly GST, or not registered) | A to F, or A1 to F1 to match GST periods | as ratio | [L] RC 9(4B), [P] |
| AIM, monthly GST | 12, on the monthly GST due dates | 28 May to 28 Nov, 15 Jan, 28 Jan, 28 Feb, 28 Mar, 7 May | [L] RC 9(4B), [P] |

Two checks against the schedule: a 30 June balance date gives 28 Nov, 28 Mar and 28 Jul for the
standard method; a 31 July balance date gives 15 Jan, 7 May and 28 Aug [L].

TO CONFIRM: for monthly AIM with a balance date other than 31 March, IRD says the software works
out the dates [P]. The script uses the GST due date for each month of the income year (the 28th of
the next month, 15 January for November, 7 May for March), which matches IRD's 31 March table.

## Terminal tax date

The 7th day of the month in schedule 3 column G, first occurring after the balance date, or 15
January when that month is January. With a tax agent's extension of time, column H, the first
occurrence after column G [L] RA 13.

| Balance date month | Column G | Column H |
| --- | --- | --- |
| October to March | 11 months after the balance month (March: February) | 2 months after G (March: April) |
| April to September | February | April |

For a 31 March 2027 balance date: 7 Feb 2028, or 7 Apr 2028 with an extension [G] p24.

## Working days

A payment on the next working day after a weekend or public holiday instalment date is treated as
on time [G] p5. The script checks national public holidays: New Year's Day and 2 January,
Waitangi Day and Anzac Day (moved to Monday when on a weekend), Good Friday, Easter Monday, King's
Birthday (first Monday in June), Matariki, Labour Day (fourth Monday in October), Christmas and
Boxing Day [H]. Matariki dates: 28 Jun 2024, 20 Jun 2025, 10 Jul 2026, 25 Jun 2027, 14 Jul 2028,
6 Jul 2029, 21 Jun 2030. TO CONFIRM: 2028 to 2030 come from MBIE's and Te Papa's published lists;
schedule 1 of Te Kāhui o Matariki Public Holiday Act 2022 itself was not opened. Regional
anniversary days are not checked.
