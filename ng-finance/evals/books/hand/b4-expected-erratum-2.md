# Second erratum, to b4-expected-addendum.md (Step 5.5, job B4)

Written by hand by Claude on 2026-11-26, after a test run of `books_partners.py`, against `b4-expected-addendum.md` sha256 f58c3541758138faedad7bfe42b3a0cc527882952747b226fa08f6f9187a04fc. That file is not changed. This erratum overrides one sentence of it and nothing else.

## E2. Addendum A3, the entity case

A3 says: "entity `company` is the input error of `books.check_supported` (exit 1)". That is a hand error. K95's profile with only the entity changed to `company` still has the `partners` key, and `books_profile.check_profile` stops it first: `Stop: B1`, ref `books_profile.partners`, detail `partners is for a partnership only`, exit 3. The input error of `books.check_supported` (exit 1, stderr `input error: entity company: company and individual books are built in jobs B6 and B7`) is reached only when `partners` is also removed.

Corrected cases, each with stdout, stderr and exit code equal to those of `books.py` on the same input and no files written:

| Case | Input | Exit | Stop or message |
|---|---|---|---|
| E2a | K95, entity `company` | 3 | Stop: B1, books_profile.partners |
| E2b | K95, entity `company`, key `partners` removed | 1 | input error: entity company: company and individual books are built in jobs B6 and B7 |

Found by: `test_books_partners.py` Addendum.test_profile_stops_pass_through. Both scripts gave the same output (exit 3); only the exit code stated in the addendum differed.
