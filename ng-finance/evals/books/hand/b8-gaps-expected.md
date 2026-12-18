# Hand cases: the B8 stop-coverage gaps G1 and G2 (Step 5.5, job B8, phase 2 step 1)

Written by hand on 2026-11-30, before any B8 code, and hashed before any script reads it. The gaps are those of `01-stop-coverage.md` section 1.3. Every case is a single change, in memory, to an invented fixture of `evals/books/inputs/`. The stop wording follows `books-expected.md` section 5 with its later amendments, as `test_books_stops.py` reads it; the five stop lines are those of `books.render_stop` (status line, `Stop: <code>`, `Reason: <the code's reason line>`, `Row or input: <ref>`, `Detail: <detail>`).

## 1. G3: Anthony's ruling (2026-11-30, choice 11 (c))

The 161 cells of G3 (shared code tested on the partnership only) need no entity case. Ruling 12 puts at least one mutant on every stop and flag site no mutant touches today, so each shared site is proved caught by a test, and the code path does not depend on the entity. No G3 case is written.

## 2. G1: the 10 sites untested for every entity

Input errors: exit 1, stdout empty, stderr one line (CRLF on Windows, as today; tests compare the text). Each on K95 through `books.py` unless stated, `n` the 1-based row position.

| Case | Site | Change | Expected stderr (or stdout) |
|---|---|---|---|
| G1-1 | S001 | `rows` is `{}` (an object) | `input error: rows must be a list` |
| G1-2 | S003 | row 1 `id` `""` | `input error: row 1 id must be non-empty text` |
| G1-3 | S003 | row 1 `account` `"  "` (spaces only) | `input error: row 1 account must be non-empty text` |
| G1-4 | S004 | row 1 `reference` the number 5 | `input error: row 1 reference must be text` |
| G1-5 | S005 | row 1 `counterparty` `""` | `input error: row 1 counterparty must be non-empty text or null` |
| G1-6 | S006 | row 1 `debit` the text `"0"`; then `true` (two runs) | `input error: row 1 debit must be a number in naira`, each run |
| G1-7 | S007 | row 1 `trans_date` `2023-05-31T10:00:00` | `input error: row 1 trans_date must be YYYY-MM-DD HH:MM:SS` |
| G1-8 | S008 | row 1 `trans_date` `2023-02-30 10:00:00` | `input error: row 1 trans_date is not a real date-time` |
| G1-9 | S095 | `books.py` with no argument; then with `K95 --bogus` (two runs) | exit 1, stdout empty, stderr starting `usage: books.py` |
| G1-10 | S132 | `books_report.py` on K95 with `books_profile` removed from the input and no `--profile`, `--out D` | exit 3, stdout the five lines with `Stop: B1`, `Row or input: books_profile`, `Detail: books profile missing`; D not created |
| G1-11 | S171 | `statement_of_accounts.py --period 2024` on the input of G1-10 with signers P1, P2 | as G1-10 |

The G1-2 to G1-8 cases also run through `books_report.py` once each (the same stderr), since all four scripts read the rows through `books.load_input`.

## 3. G2: the 11 entity-path cells

Stops: exit 3, the five lines, nothing written.

| Case | Site, entity | Change | Stop, ref, detail |
|---|---|---|---|
| G2-1 | S033, individual | K93-001 `category` `share_capital` (counterparty stays null) | B4, `K93-001`, `category 'share_capital' is for a company` |
| G2-2 | S035, company | K94-006 `category` `uncategorized`, `counterparty` `SUP1` | B4, `K94-006`, `category 'uncategorized' takes no counterparty` |
| G2-3 | S037, company | K94-007 `counterparty` `ZZ9` | B4, `K94-007`, `counterparty 'ZZ9' is not in books_profile.counterparties or directors` |
| G2-4 | S074, company | `run()` on K94 with the trial balance helper (`trial_balance`) patched to add 0.01 to the first account, as `stops-expected-r1.md` R1 | B11, `2025`, `the trial balance before closing does not balance` |
| G2-5 | S075, company | `run()` on K94 with `position_totals` patched to add 0.01 to assets, as R2 | B11, `2025`, `the statement of financial position does not balance` |
| G2-6 | S074, individual | `run()` on K93 with `trial_balance_individual` patched to add 0.01 to the first account | B11, `2024`, `the trial balance before closing does not balance` |
| G2-7 | S075, individual | `run()` on K93 with `position_totals` patched as G2-5 | B11, `2024`, `the statement of financial position does not balance` |
| G2-8 | S074 and S075 through `main()` | G2-4 and G2-6 through `books.main` | exit 3; stdout the five lines with `Stop: B11`, `Row or input: 2025` (company) or `2024` (individual) |
| G2-9 | S111, company | K94 profile gains `"partnership_shares": []` | B1, `books_profile.partnership_shares`, `partnership_shares is for an individual only` |
| G2-10 | S117, company | K94 FAM1 (`counterparties[6]`) without `drawings_partner` | B1, `books_profile.counterparties[6].drawings_partner`, `missing key 'drawings_partner' (a family counterparty needs one)` |
| G2-11 | S118, company | K94 SUP1 (`counterparties[3]`) gains `"drawings_partner": "D1"` | B1, `books_profile.counterparties[3].drawings_partner`, `drawings_partner is for a family counterparty only` |
| G2-12 | S125, company | K94 `counterparties` gains `LND1` (lender) and `loans` gains `{"id": "L1", "lender": "LND1", "ledger": "2101", "principal": 1000, "received_on": "2025-05-01", "purpose": "business", "repayments": []}` (provenance synthetic, 2026-11-30) | B1, `books_profile.loans[1].purpose`, `a key the script does not know: 'purpose'` |

G2-4 and G2-6 patch the entity's own trial-balance helper: the partnership and the company use `trial_balance` (with `company=True` for K94), the individual `trial_balance_individual`. G2-1 is the first row in posting order, so no earlier row can stop first; in G2-2 and G2-3 the K94 rows before K94-006 and K94-007 pass B4 as supplied.

## 4. Done-when for the gaps

Each case above is a test (code, ref, detail, exit code, stdout or stderr), and the tracer of phase 1, rerun on the review code, shows every G1 site and every G2 cell reached.
