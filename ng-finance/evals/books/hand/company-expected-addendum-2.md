# Addendum 2 to company-expected.md (Step 5.5, job B6): gaps found at the start of phase 2

Written by hand by Claude on 2026-11-27, after the B6 review copies were made and before the code for these points. No script was run to produce any value here. `company-expected.md` (b59e05d8) and its addendum (3249b028) are not changed; this file adds to them.

## H1. `share_capital` outside a company (set here)

`share_capital` posts to 3010, which is on a company's trial balance only. In a partnership it would unbalance the trial balance (B11). So for any entity other than a company, a row in that category stops B4. This check comes right after "category has no account", before the side check.

| Case | Change | Expected |
|---|---|---|
| V11 | K95, K95-103 category `share_capital` (counterparty null) | Stop B4, ref `K95-103`, detail `category 'share_capital' is for a company` |

## H2. The input error for an individual (set here)

`books.check_supported` now refuses only `individual`. The stderr is `input error: entity individual: individual books are built in job B7` (the old text named jobs B6 and B7).

## H3. Earlier tests that encode "a company is refused" (correcting `company-expected.md` section 23)

Section 23 said only the B5 test `test_same_as_books` would change. Four more placed tests take a company with `partners` removed as the books input error. Under B6 that profile stops B1 (`missing key 'directors'`) or passes, so they fail. Each is changed the way Anthony ruled for choice 19, on a review copy in `work/step5.5/review/b6/`: the company case becomes an individual case. No other line changes.

| File (placed hash) | Test | Change |
|---|---|---|
| `test_books_b2b.py` (9d10742c) | `Cases.test_command_line` | `bp(d)["entity"]["value"] = "company"` becomes `"individual"`; it still expects exit 1 and stderr starting `input error: entity` |
| `test_books_stops.py` (bede3a60) | `CommandLine.test_exit_1_cases` | `"company"` becomes `"individual"` in the same case |
| `test_books_partners.py` (3a9d25df) | `Addendum.test_profile_stops_pass_through`, the E2b case | the entity becomes `"individual"`, and the expected stderr is H2's text in place of the `b4-expected-erratum-2.md` E2b row (that row is a company case, superseded by B6). The E2a case (a company with `partners` stops B1 `books_profile.partners`) still holds and is unchanged |
| `test_books_profile.py` (placed hash in `test_books_profile.py` pins) | `Profile.test_partners_only_for_a_partnership` | cannot run from a review folder: it finds the plugin by `HERE.parents[2]`. In the review copy of `run_old_suites.py` it is left out by name, with the reason in H3, as that file's `SUPERSEDED` list already does for B2b. The replacement is in `test_books_company.py`: a company with `partners` stops B1 `books_profile.partners`; a company without `partners` or `directors` stops B1 `books_profile.directors`; an individual without `partners` passes `check_profile` |

At placement, the plugin's own `test_books_profile.py` needs the same treatment (choice for Anthony, H4).

The review copies read their hand and input files next to them, as the placed copies do in `evals/books/`. So `work/step5.5/review/b6/hand/` holds byte-identical copies of the B4, B5 and stops hand files they read, and `work/step5.5/review/b6/inputs/` holds copies of the K92 and K95 fixtures.

## H4. Choices for Anthony

1. H3: the four test changes above, and leaving `test_partners_only_for_a_partnership` out by name in `run_old_suites.py`.
2. At placement, `test_books_profile.py` either gets the same individual change in that one test (a second edit to a closed file), or stays as it is and is left out by name in `run_old_suites.py`. If it stays, a direct run of `test_books_profile.py` in the plugin fails once B6 is placed. The first option is proposed.
