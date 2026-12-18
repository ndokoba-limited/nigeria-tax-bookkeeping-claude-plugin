# Second addendum to b4-expected.md (Step 5.5, job B4)

Written by hand by Claude on 2026-11-26, after the first mutation run and before the test that reads it. No script was run on this variant for this file. `b4-expected.md`, its addendum and the two errata are not changed; this file adds one case and changes no rule.

Why: mutant P52 (only the first family-support row id printed) survived, because no case has two family-support rows for one partner in one period. Rule 8 lists the row ids in journal order.

## A4. Variant VF2: two family-support rows for P1 in 2023

K95 with two more adjustments appended to `books_profile.adjustments` (`supplied_by` synthetic, `date` 2026-11-26):

| row_id | category | counterparty | reason |
|---|---|---|---|
| K95-052 | family_support | FAM1 | two family rows (synthetic) |
| K95-055 | family_support | FAM1 | two family rows (synthetic) |

- K95-052 (2023-07-15, BK2, debit 2,500.00, `transport`) and K95-055 (2023-11-30, BK2, debit 1,200.00, `other_expense`) become family support for FAM1, whose `drawings_partner` is P1. 6300 Transport 2023 falls from 2,500.00 to 0.00 and 6900 Other expenses from 7,500.00 to 6,300.00.
- 2023 profit: 13,857.26 + 2,500.00 + 1,200.00 = 17,557.26. At 1/2: 8,778.63 each; no rounding line.
- P1 2023: drawings 10,000.00 (K95-016) + 2,500.00 + 1,200.00 = 13,700.00; family support 3,700.00 (K95-052, K95-055), in journal order (2023-07-15 before 2023-11-30); closing 8,778.63 - 13,700.00 = -4,921.37.
- P2 2023: drawings 10,000.00; family support none; closing 8,778.63 - 10,000.00 = -1,221.37.

Expected rows (each line appears in `partners-report.md` exactly as written):

```text
| 2023 | 2023-05-31 | 2023-12-31 | 17,557.26 | P1 1/2, P2 1/2 | 8,778.63 | 8,778.63 | 17,557.26 | none |
| P1 | 2023 | 0.00 | 8,778.63 | 13,700.00 | 3,700.00 (K95-052, K95-055) | -4,921.37 | none |
| P2 | 2023 | 0.00 | 8,778.63 | 10,000.00 | none | -1,221.37 | none |
```
