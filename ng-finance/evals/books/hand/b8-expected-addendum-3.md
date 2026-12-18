# Addendum 3 to b8-expected.md (Step 5.5, job B8): hand cases for the mutate_b8.py survivors

Written by hand on 2026-11-30 after the diagnostic screen of `mutate_b8.py` (all 164 mutants; not a counted run) and before any test for these cases; hashed before any script reads it. No script changes: each case states the behaviour the placed rules give, and each survivor is a rule no test reached. Tests go in a new file `test_b8_survivors.py`, added to `mutate_b8.py`'s tests.

Screen result: 26 survivors. Ten were B1 profile checks that `test_books_profile.py` tests; that file does not read BOOKS_DIR, so the harness now runs it with the mutated `books_profile.py` imported first (as `run_suites_b8.py` does), which kills U097, U102, U106, U107, U112, U115 and U127. The others follow, each with a case (S1 to S16), and two proposed equivalents (Q1, Q2).

## Cases

| Case | Mutant | Change and run | Expected |
|---|---|---|---|
| S1 | N14, N15 | On Windows only: `books_partners.py` and `statement_of_accounts.py --period 2024` (signers P1, P2) on K95 with `--out <tmp>/o<p` (a name Windows refuses; making it raises an OSError that is not FileExistsError, checked on this machine). On other systems the `F/sub` case O6 already gives an OSError other than FileExistsError | exit 1, stdout empty, stderr `input error: --out cannot be made a folder: <the value as given>` |
| S2 | N22 | `statement_of_accounts.idle_partners` on the K95 2027 books (as R4), partner list with P3 ended 2026-12-31, and the 2027 period given a ledger item `{account 3230, opening Cr 100.00, closing Cr 100.00, no posting}` | P3 is not idle (its current account is not nil) |
| S3 | N32 | `books.dated_flags` with the VP2 partners (P2 to 2025-12-31), one row `{id X1, trans_date 2026-05-11 10:00:00, category bank_fee, counterparty P2}` | `[]`: only a drawings row raises the partner F12 (ruling 7); B4 allows a partner's code on a bank fee (kind "any") |
| S4 | U002 | K95 row 1 with one more key `note`; then row 1 the number 5 (two runs, `books.py`) | exit 1, `input error: row 1 must have exactly the keys id, account, trans_date, reference, remarks, beneficiary, source, debit, credit, balance, category, counterparty, transfer_pair`, each run |
| S5 | U096 | `books.py` on a path that does not exist; then on a file holding `{` | exit 1, stdout empty, stderr one line beginning `input error: ` (the rest is the system's or the JSON reader's message) |
| S6 | U098 | `books.py --profile CL` with K95's input less `books_profile`, CL a client file whose Books profile block holds `{` | exit 3; `Stop: B1`; `Row or input: <CL path>`; the Detail line begins `Detail: books profile is not valid JSON: ` |
| S7 | U103 | K95, `books_profile.accounts[1]` replaced by the text `BK1` | exit 3; B1, ref `books_profile.accounts[1]`, detail `must be an object` |
| S8 | U129 | `books_profile.check_profile` on K95's profile with `accounts[1].opening_balance` 0.05; then 0.055 | no stop for 0.05 (a whole number of kobo); B10, ref `books_profile.accounts[1].opening_balance`, detail `an amount is not a whole number of kobo` for 0.055 |
| S9 | F-in_force | K95 with partners `[P1 1/2 2023-05-31 to 2025-01-01, P2 1/2 2023-05-31 to 2025-01-01, P1 1/2 from 2025-01-02 open, P2 1/2 from 2025-01-02 open]` | exit 3; B8, ref `books_profile.partners 2025-01-02`, detail `a share changes on a day that is not a period start` (on 2025-01-01 both first entries are still in force, their last day included) |
| S10 | F-_provenance | K95, `books_profile.partners[1].date` null | exit 3; B1, ref `books_profile.partners[1].date`, detail `must be a date YYYY-MM-DD` |
| S11 | F-report X | `books_report.X({"exact": "-3/2"})`, `books_report.signed({"side": "Cr", "exact": "3/2", ...})` | `Fraction(-3, 2)` and `Fraction(-3, 2)` (a money object's exact value keeps its sign: a loss share, a negative net cash flow) |
| S12 | F-statement X | `statement_of_accounts.X({"exact": "-3/2"})` | `Fraction(-3, 2)` |
| S13 | F-in_period | K94 with K94-002 (2025-04-01, the first day of the 2025 period) as `customer_income`, counterparty CUS1 (in place of share capital SH2) | exit 0; the 2025 customer ledger of the B3 report lists CUS1 with rows K94-002 50,000.00 and K94-005 150,000.00, in that order |
| S14 | F-lines_on | `statement_of_accounts.lines_on` on a period whose journal has one entry with lines on `2200:FAM1` (Dr 5) and `2200:FAM10` (Cr 5) | for `2200:FAM1`: one hit, dr 5, cr 0; the `2200:FAM10` line is not a line on `2200:FAM1` |
| S15 | F-row_ids | `statement_of_accounts.row_ids` on two hits of one entry with rows `["X1"]` | `["X1"]` (each row once) |
| S16 | F-line_sum | `statement_of_accounts.line_sum` on an entry with one line `{account 2101, dr null, cr 5}`, side `dr` | `0` |

## Proposed equivalents (for Anthony)

- **Q1, N38 (transfer pairs passed to the F12 check).** `dated_flags` returns nothing for a group of two rows. Without that test, a pair group would be read through its first row. A group of two is always a confirmed own-account transfer pair: B5 requires both rows to be `own_account_transfer` on two bank accounts, and its entry posts only to the two bank ledgers (1000s; `check_supported`). So no line is on `2700:<code>`, which rules out the director F12, and the category is not `drawings`, which rules out the partner F12. The result is the same `[]`.
- **Q2, F-owner_capital.part (the `and dr` test dropped).** In an individual's owner capital, `part` sums the 3300 lines of the family-support, held-out and gift-given rows. Every such line is a debit. An individual's `family_support` credit posts to 3170 (`IND_MAP`), and `funds_held_out` and `gift_given` have no credit side (stop B4). A line of zero is never posted. So every hit already has `dr` above zero, and dropping the test changes nothing.
