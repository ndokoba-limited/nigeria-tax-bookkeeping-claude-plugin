# Erratum to company-expected.md (Step 5.5, job B6)

Written by hand by Claude on 2026-11-27, during phase 2, after the first run of `test_books_company.py`. No script produced the corrected text. It comes from the accepted rule. `company-expected.md` (b59e05d8) is not changed; this file corrects one line of it.

## K1. Variant V10 count line (section 21.5a)

Section 21.5a gives the count line as `Listed: 1 row (S 0, I 0, H 1, E 0). Resolved by adjustment: 1.`. That is a hand error. The accepted count-line rule (`b3-expected.md` 1.7; `clarification-expected.md` section 4) is `Listed: <n> rows (...)` for every n, with no singular form.

Corrected count line: `Listed: 1 rows (S 0, I 0, H 1, E 0). Resolved by adjustment: 1.`

Nothing else in 21.5a changes.
