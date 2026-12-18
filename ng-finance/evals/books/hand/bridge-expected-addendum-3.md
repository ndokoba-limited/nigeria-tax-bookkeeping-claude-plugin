# Addendum 3 to bridge-expected.md (B9, Anthony's surviving mutants W01, W04, W12, W13, W15)

Written by hand by Claude on 2026-12-01, before the tests that read it. No code change: each case pins a rule already set in addendum 2 (cf59395c) and built in `books_input.py` 8482921d. Invented data only. Variants are changes to the base K91 fixture; V15 is addendum 2 B4.

## W01: every file of an account with no rows is tested

Variant V20. As V15, but BK4 has two Moniepoint files in place of one, both with Account Number `SYNTH-MP-0004`, Currency NGN, Opening Balance 0, Closing Balance 0 and the header row with no row:
- `K91-BK4-2024-1.xlsx`: Date `01/01/2024 - 30/06/2024`, Total Debit 0, Total Credit 0;
- `K91-BK4-2024-2.xlsx`: Date `01/07/2024 - 31/12/2024`, Total Debit 0, Total Credit 5.00.

The second file states a non-zero total, so the account fails the no-row test (addendum 2 B4: every file). Exit 3:

```
Stop: I6
Reason: an ingest check failed
Row or input: BK4 check no_rows
Detail: an account with no rows needs files that state zero totals and opening and closing balances equal to the books profile's opening_balance
```

## W04: an infinite stated total

Variant V21. As V15, but the BK4 file's Total Debit cell holds the text `inf` (the Moniepoint profile reads it as an infinite number). An infinite total is not a stated zero, so exit 3 with the same four lines as W01.

## W12: an existing --out that is a JSON list

Case O9, after the cases of addendum 2 B2. `--out` names an existing `list.json` holding the JSON list `["client_code", "client_name", "rows"]`. It is not a books input (a books input is a JSON object), so exit 1, nothing written, stderr:

```
input error: --out already exists and is not a books input for K91
```

## W13: the earlier-run line on a books profile stop

Case S2. Run the base fixture with `--out F` (exit 0, F written); change the client file's books profile `entity` value to `trust`; run again with the same `--out F`. Exit 3, stdout exactly (the reason is `books.REASONS["B9"]` word for word):

```
Stop: B9
Reason: entity type is not partnership, company or individual
Row or input: books_profile.entity
Detail: entity type is not partnership, company or individual
Output: nothing written; the file at --out is from an earlier run
```

F is unchanged.

## W15: an ignored name inside a bank folder

Variant V22. The base fixture with one more file, `raw/moniepoint/._K91.xlsx`, holding the text `synthetic` (a name that starts with a dot, as some systems leave beside a copied file). It matches the profile's pattern `*.xlsx` but is ignored (addendum 2 B3), so the run is the base run: exit 0, stdout as A5, the rows as the base, byte for byte.
