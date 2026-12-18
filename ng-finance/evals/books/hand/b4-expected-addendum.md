# Addendum to b4-expected.md (Step 5.5, job B4)

Written by hand by Claude on 2026-11-26, before the tests that read it. No script was run on these variants for this file. `b4-expected.md` (6b5ec4a5...) and its erratum (7a4d7974...) are not changed; this file adds cases and changes no rule.

Why: before the mutation run, three rules of `b4-expected.md` had no case in the hand file that would show a wrong script: rule 8 says family support is read from the category **after adjustments**, but no K95 or variant row is adjusted into a family category; rule 6 nets drawings, but no row credits a drawings account; rule 11 prints shares in lowest terms, but every supplied share is already in lowest terms.

## A1. Variant VF: an adjusted family-support row and a drawings credit (2023)

K95 with two more adjustments appended to `books_profile.adjustments` (`supplied_by` synthetic, `date` 2026-11-26):

| row_id | category | counterparty | reason |
|---|---|---|---|
| K95-055 | family_support | FAM2 | family variant (synthetic) |
| K95-020 | drawings | P1 | drawings credit variant (synthetic) |

- K95-055 (2023-11-30, BK2, debit 1,200.00, `other_expense`) becomes family support for FAM2, whose `drawings_partner` is P2: Dr 3320 1,200.00, Cr 1020. 6900 Other expenses 2023 falls from 7,500.00 to 6,300.00.
- K95-020 (2023-12-14, BK1, credit 3,200.00, `refund_unmatched`) becomes a drawings credit by P1 (money paid in by the partner): Dr 1010, Cr 3310 3,200.00. 4100 Other income 2023 falls from 3,200.00 to 0.00.
- 2023 profit: 13,857.26 + 1,200.00 - 3,200.00 = 11,857.26 (income 127,500.51, expenses 115,643.25). At 1/2: 5,928.63 each; no rounding line.
- P1 2023: drawings 10,000.00 (K95-016) - 3,200.00 (K95-020) = 6,800.00; family support none; closing 0 + 5,928.63 - 6,800.00 = -871.37.
- P2 2023: drawings 10,000.00 (K95-017) + 1,200.00 (K95-055) = 11,200.00; family support 1,200.00 (K95-055); closing 5,928.63 - 11,200.00 = -5,271.37.
- 2024: profit and drawings as K95. P1 -871.37 + 68,403.51 - 27,000.00 = 40,532.14. P2 -5,271.37 + 68,403.51 - 22,000.00 = 41,132.14.

Expected rows (each line appears in `partners-report.md` exactly as written):

```text
| 2023 | 2023-05-31 | 2023-12-31 | 11,857.26 | P1 1/2, P2 1/2 | 5,928.63 | 5,928.63 | 11,857.26 | none |
| P1 | 2023 | 0.00 | 5,928.63 | 6,800.00 | none | -871.37 | none |
| P1 | 2024 | -871.37 | 68,403.51 | 27,000.00 | 12,000.00 (K95-110) | 40,532.14 | none |
| P2 | 2023 | 0.00 | 5,928.63 | 11,200.00 | 1,200.00 (K95-055) | -5,271.37 | none |
| P2 | 2024 | -5,271.37 | 68,403.51 | 22,000.00 | 7,000.00 (K95-108) | 41,132.14 | none |
```

In JSON, P2 2023 `family_support_rows` is `["K95-055"]` and P1 2023 `drawings` exact is 6800.

## A2. Variant VS: shares supplied as 2/4

K95 with the share of the first two `partners` entries (P1 and P2, 2023-05-31 to 2026-12-31) supplied as `"2/4"` in place of `"1/2"`. 2/4 is 1/2, so B8 passes and every figure is K95's. By rule 11 the whole `partners-report.md` is the K95 file of `b4-expected.md` section 4, byte for byte (the agreement rows print `1/2`), and the JSON `in_force` shares of 2023 to 2026 are `"1/2"`.

## A3. The same report from a client profile file

K95's rows with `books_profile` moved to a `CLIENT.local.md` file (a heading `## Books profile` followed by the profile as a fenced json block) and passed with `--profile`: the report is the K95 file of section 4, byte for byte. Stops from the profile pass through as `books.py` gives them: a profile with a key the script does not know stops B1 (exit 3); an input with no `books_profile` and no `--profile` stops B1 (exit 3); entity `company` is the input error of `books.check_supported` (exit 1). In each case stdout, stderr and the exit code are those of `books.py` on the same input.
