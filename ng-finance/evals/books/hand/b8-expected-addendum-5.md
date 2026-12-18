# Addendum 5 to b8-expected.md (Step 5.5, job B8): the order of the text check against B10

Written by hand on 2026-12-01 in the B8 fix round, from Anthony's review (his mutant moving `_table_text(profile)` before `_amounts(profile)` in `check_profile` went unseen), before any test for it; hashed before any script reads it. No script changes.

## T19. A profile that breaks the text check and B10 stops on B10 (mutant N39)

Addendum H1 point 4 puts the text check last in `check_profile`: after the shape checks (B1), the entity check (B9) and the amounts (B10). No case had a profile that fails both the text check and B10, so the order of the two was untested.

Case: the K95 profile with two changes, named as the stop line names them (items counted from 1):
- `books_profile.partners[1].supplied_by` (P1) holds a pipe: `a|b`.
- `books_profile.accounts[1].opening_balance` (BK1) is `0.055`: not negative, not a whole number of kobo.

Run: `books.py` on the changed K95 input.

Expected: exit 3; stdout is the stop block:
- `Stop: B10`
- `Row or input: books_profile.accounts[1].opening_balance`
- `Detail: an amount is not a whole number of kobo`

With the status line and the B10 reason line of `books.py` before and between them, as every stop block. The pipe is not reported: the amounts are checked first and the run stops there.

Mutant N39 (the text check run before the amounts) gives `Stop: B1` with `Row or input: books_profile.partners[1].supplied_by` and is caught by this case.
