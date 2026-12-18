# Addendum 3 to company-expected.md (Step 5.5, job B6): H2 withdrawn

Written by hand by Claude on 2026-11-27, during phase 2, before the test edits that depend on it. No script was run to produce any value here. `company-expected.md` (b59e05d8), its addendum (3249b028) and addendum 2 (32a93e3e) are not changed; this file overrides H2 and the H3 row for `test_books_partners.py`.

## J1. Why

H2 changed the individual input error to `input error: entity individual: individual books are built in job B7`.

Two placed tests compare a script's stderr with the plugin's `books.py` stderr for the same input file. Both run the plugin copy (`scripts/books.py`) as their reference:
- `test_statement_of_accounts.py` `test_same_as_books`;
- `test_books_partners.py` `same_as_books`.

Until placement, the plugin copy prints the old text. So H2 would fail both from the review copies.

The old text, `input error: entity <entity>: company and individual books are built in jobs B6 and B7`, is still true for an individual.

## J2. Rule (replaces H2)

`books.check_supported` refuses `individual` with the same text as today: `input error: entity individual: company and individual books are built in jobs B6 and B7`. Only the test that sends it there changes, from `entity != "partnership"` to an entity that is neither partnership nor company.

## J3. `test_books_partners.py` (replaces that row of H3)

In `Addendum.test_profile_stops_pass_through`, the E2b case:
- the entity becomes `"individual"`;
- the expected stderr is the `b4-expected-erratum-2.md` E2b text with `company` replaced by `individual` after `entity `: `input error: entity individual: company and individual books are built in jobs B6 and B7`.

The review copy keeps reading the E2b row and makes that one replacement, so the hand file stays the source. The other H3 rows are unchanged.
