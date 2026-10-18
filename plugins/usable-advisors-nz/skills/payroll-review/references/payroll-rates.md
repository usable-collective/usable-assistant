# Payroll rates and rules for the review

The figures `scripts/payroll.py` uses, and the rules the review checks by reading. Every
figure names the Inland Revenue (or Employment New Zealand) page it came from and the date it
was read. An accountant reviews this file before release; anything marked **TO CONFIRM** is a
gap, not a fact. When a new tax year starts, update this file and the `RATES` table in the
script together.

## Primary sources

- **Spec 2027**: [Payroll Calculations and Business Rules Specification, 1 April 2026 to 31 March 2027](https://www.ird.govt.nz/-/media/project/ir/home/documents/digital-service-providers/software-providers/payroll-calculations-business-rules-specifications/payroll-calculations-and-business-rules-specification.pdf)
  (version 1.0, dated 24 March 2026), read 15 Oct 2026.
- **Spec 2026**: [the same specification for 1 April 2025 to 31 March 2026](https://www.ird.govt.nz/-/media/project/ir/home/documents/digital-service-providers/software-providers/payroll-calculations-business-rules-specifications/payroll-calculations-and-business-rules-specification-2026-v1.pdf)
  (version 1.0, dated 1 April 2025), read 15 Oct 2026.
- **IR340**: [Weekly and fortnightly PAYE deduction tables, April 2026](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir300---ir399/ir340/ir340-apr-2026.pdf), read 15 Oct 2026.
- **KS4**: [KiwiSaver employer guide, April 2026](https://www.ird.govt.nz/-/media/project/ir/home/documents/forms-and-guides/ir1---ir99/ks4/ks4.pdf), read 15 Oct 2026.

## Rates by tax year

| | 2025-26 (pays 1 Apr 2025 to 31 Mar 2026) | 2026-27 (pays 1 Apr 2026 to 31 Mar 2027) | Source |
| --- | --- | --- | --- |
| ACC earners' levy (incl. GST) | 1.67% | 1.75% | [ACC earners' levy rates](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/acc-clients-and-carers/acc-earners-levy-rates) (updated 6 Mar 2025); Spec 2026 and 2027 section 2.1 |
| Maximum liable earnings | $152,790 | $156,641 | as above |
| Maximum levy | $2,551.59 | $2,741.22 | as above |
| KiwiSaver default employee rate | 3% | 3.5% (paydays on or after 1 Apr 2026) | [KiwiSaver changes](https://www.ird.govt.nz/kiwisaver-changes) (updated 8 Apr 2026); Spec 2027 section 2.3 |
| Employee rate choices | 3, 4, 6, 8, 10% | 3.5, 4, 6, 8, 10% | IR340; Spec 2026 |
| Compulsory employer contribution | 3% | 3.5% | KS4; Spec 2027 section 2.3 |
| Student loan repayment threshold | $24,128 a year | $24,128 a year | Spec 2027 section 2.2 ("2024 onwards"); [Repaying when I earn salary or wages](https://www.ird.govt.nz/student-loans/living-in-new-zealand-with-a-student-loan/repaying-my-student-loan-when-i-earn-salary-or-wages) (updated 27 Nov 2025) |
| Student loan pay period thresholds | weekly $464, fortnightly $928, four-weekly $1,856, monthly $2,010.66 | same | as above |
| Student loan rate | 12% over the threshold (main job); 12% of all pay (secondary job) | same | as above |
| Non-notified rate (ND) | 45% plus the levy | 45% plus the levy | Spec 2026 and 2027 section 5.8 |

Next year, for the record: the levy is 1.83% on up to $160,244 (maximum $2,932.47) from
1 Apr 2027 (ACC earners' levy rates page), and the KiwiSaver default and employer minimum rise
to 4% for paydays on or after 1 Apr 2028 (KiwiSaver changes page). The script has no 2027-28
table yet.

### Income tax bands (both years)

From 1 April 2025, per [Tax rates for individuals](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/tax-codes-and-tax-rates-for-individuals/tax-rates-for-individuals)
(updated 3 Jun 2025) and the specs' section 5.2 formulas:

| Annual income | Rate | Spec formula |
| --- | --- | --- |
| up to $15,600 | 10.5% | income x 10.5% |
| $15,601 to $53,500 | 17.5% | income x 17.5% less $1,092.00 |
| $53,501 to $78,100 | 30% | income x 30% less $7,779.50 |
| $78,101 to $180,000 | 33% | income x 33% less $10,122.50 |
| over $180,000 | 39% | income x 39% less $20,922.50 |

Secondary codes deduct a flat rate plus the levy on every dollar: SB 10.5%, S 17.5%, SH 30%,
ST 33%, SA 39% (Spec 2027 section 5.6; in 2026-27, SB is 12.25% and S is 19.25% all in).

**ME (independent earner tax credit):** $520 a year for annual income from $24,000 to $66,000,
reducing by 13 cents a dollar to nil at $70,000 (Spec 2027 section 5.3; the same in Spec 2026).

### ESCT bands (both years)

From 1 April 2025, Spec 2027 section 2.4 and section 5.20.4, and IR340:

| ESCT rate threshold amount | Rate |
| --- | --- |
| up to $18,720 | 10.5% |
| $18,721 to $64,200 | 17.5% |
| $64,201 to $93,720 | 30% |
| $93,721 to $216,000 | 33% |
| $216,001 and over | 39% |

The threshold amount is last tax year's salary or wages plus gross employer superannuation
contributions. For an employee not employed for the whole of last year, it is an estimate of
this year's. The rate is set at 1 April and does not change in the year, whatever the pay does
(Spec 2027 section 5.20.5). A defined benefit fund may use a flat 39%, and contributions for
past employees are taxed at 33% (section 5.20.4).

## How the specification calculates (what the script follows)

- PAYE on M and ME: annualise the pay (weekly x 52, fortnightly x 26, four-weekly x 13, monthly
  x 12), drop the cents, apply the band formula, add the levy (capped), take off any IETC,
  divide by 52 and truncate to cents, then convert to the pay period and truncate again
  (Spec 2027 sections 5.2 and 5.3).
- Student loan: drop the cents from the pay, take off the pay period threshold, take 12%, and
  truncate to cents (section 5.4).
- Employer contribution and ESCT: the contribution is in dollars and cents; ESCT is the
  contribution with the cents dropped, times the ESCT rate, truncated to cents; the net
  contribution is the contribution less ESCT (sections 5.20.6 and 5.21.3).
- **A known one-cent difference:** KS4's example rounds ($91 x 17.5% = $15.93), where the
  specification truncates ($15.92). The script treats a difference of one cent or less in a pay
  as rounding.
- Worked examples the script reproduces: $600 a week on M in 2025-26 is $94.02 PAYE (KS4); a
  student loan on $600 a week is $16.32 (student loan page); $2,600 a month at 3.5% is a $91.00
  employer contribution (KS4).

## Rules checked by reading, not by the script

| Area | Rule | Source |
| --- | --- | --- |
| Tax code | An employee with no completed IR330 is on ND (45% plus the levy). Only one main code (M or ME) at a time; other jobs take a secondary code. ME needs income of $24,000 to $70,000 and no Working for Families or main benefit. | [About tax codes](https://www.ird.govt.nz/income-tax/income-tax-for-individuals/tax-codes-and-tax-rates-for-individuals/about-tax-codes); IR340 |
| KiwiSaver enrolment | New employees are automatically enrolled from the first pay; they can opt out from day 14 to day 56. Temporary employees on 28 days or less are not automatically enrolled. | KS4 |
| Employer contribution exceptions | Not required for employees under 16 or newly enrolled at 65 and over. From 1 Apr 2026, 16 and 17 year olds qualify for employer contributions. During a temporary rate reduction (3%) the employer may choose to match it. | KS4; KiwiSaver changes page |
| KiwiSaver gross pay | Includes bonuses, commission, overtime and allowances; excludes redundancy, board or lodging and employee share scheme benefits. | KS4 |
| Levy not charged | Redundancy, retiring payments and employee share scheme benefits; schedular (WT) payments take no levy, student loan or KiwiSaver. | Spec 2027 sections 2 and 5 |
| Filing employment information | Within 2 working days of each payday if filing electronically, 10 working days on paper. Electronic filing is compulsory after the first 6 months once annual PAYE and ESCT is $50,000 or more. | [Payday filing](https://www.ird.govt.nz/employing-staff/payday-filing) (updated 24 Feb 2026) |
| Paying deductions | Gross annual PAYE and ESCT under $500,000: monthly, by the 20th of the next month. $500,000 or more: by the 20th for pays from the 1st to the 15th, and by the 5th of the next month for pays from the 16th to month end. | [Paying deductions to Inland Revenue](https://www.ird.govt.nz/employing-staff/payday-filing/paying-deductions-to-inland-revenue) (updated 23 Mar 2026) |
| Late filing of employment information | $250 a month after a warning letter for the first late return. | [Late filing penalties](https://www.ird.govt.nz/managing-my-tax/penalties-and-interest/penalties-and-debt/late-filing-penalties) (updated 17 Nov 2025) |

## Holiday pay basics

- The Holidays Act 2003 still applies. The Employment Leave Act 2026 replaces it from
  **August 2028**; until then employers keep to the Holidays Act
  ([Employment NZ timeline](https://www.employment.govt.nz/leave-and-holidays/changes-to-leave-coming-in-2028/timeline-for-employment-leave-act-guidance-and-resources),
  updated 7 Aug 2026). The exact commencement day is **TO CONFIRM** (commentary says 6 Aug 2028).
- Pay-as-you-go holiday pay at 8% of gross earnings is allowed only for an employee on a
  genuine fixed-term agreement of under 12 months, or whose work is so irregular that annual
  holidays are impracticable. It must be agreed in the employment agreement and be an
  identifiable amount of pay; showing it separately on the payslip is good practice
  ([Pay-as-you-go annual holiday payments](https://www.employment.govt.nz/pay-and-hours/pay-and-wages/leave-and-holiday-pay/pay-as-you-go-annual-holiday-payments),
  updated 7 Aug 2026).
- A casual agreement on its own does not qualify for pay-as-you-go (same page).
- Holiday pay is taxed as part of the pay it is paid in; a lump sum of holiday pay is an extra
  pay the script does not recompute.
