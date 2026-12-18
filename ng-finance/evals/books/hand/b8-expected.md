# Hand cases: job B8 open items (Step 5.5, job B8, phase 1)

Written by hand on 2026-11-29, before any script reads this file. Invented data only: every case is a change, in memory, to the plugin's invented fixtures K95, K94, K93 or K92 (`evals/books/inputs/`). Nothing here is built. Figures come from the fixtures and the accepted hand files named in each section; every new figure is worked here. "Set here" marks a rule this file proposes for Anthony's ruling (section 10).

Sources read: `b3-expected-addendum-2.md` B4; `b4-expected-addendum-3.md` A8; `b5-expected-addendum-2.md` E1, E2, E11; `b5-expected-addendum.md` D2; `company-expected.md` 6, 9 to 15, 20; `company-expected-addendum.md` G1, G4; `company-expected-addendum-5.md` M7; `company-expected-addendum-6.md` N1, N5; `individual-expected.md` 10, 12 to 17, 23.4, 23.6; `individual-expected-addendum.md` P5; `opening-expected.md` 1, 2, 3, 5.4, 5.5; `opening-expected-r1.md` 1, 2, 3; `progress.md` "B1 closed". The field list in section 1.2 comes from the audit probe `audit/probe_text_fields.py` (step 3 working, `audit/text-fields-raw.json`).

## 1. Items 1 and 3: a pipe or a line break in text printed in a markdown table

### 1.1 The rule (set here, on Anthony's default)

- A value of a field in 1.2 that contains a pipe `|`, or any line-break character, is an **input error naming the field**. It is not escaped. Exit 1, stdout empty, stderr one line, nothing written (`--out` not created).
- Line-break characters (set here): the characters at which Python's `str.splitlines()` breaks a line: LF, CR, VT (U+000B), FF (U+000C), U+001C, U+001D, U+001E, NEL (U+0085), LS (U+2028), PS (U+2029).
- The check applies in all four scripts, because all four read the input through `books.load_input` and the profile through the same path: `books.py`, `books_report.py`, `books_partners.py`, `statement_of_accounts.py`. `books.py` writes no markdown, but it is the same run, and a books result that the report then refuses would be two answers to one input.
- Wording (set here), one form per source:
  - a row field: `input error: row <n> <key> must not contain a pipe (|) or a line break` (as the existing `input error: row <n> <key> must be text`);
  - a top-level field: `input error: <key> must not contain a pipe (|) or a line break`;
  - a books-profile field: `input error: books_profile.<list>[<n>].<key> must not contain a pipe (|) or a line break` (`<n>` from 1, as the B1 refs);
  - an attestation field: `input error: attestation: signers[<n>].name must not contain a pipe (|) or a line break`.
- Order (set here):
  - rows: after the existing checks of that row, keys in the order of 1.2; a row is checked only after the rows before it passed;
  - top-level fields: in `load_input`, after the rows;
  - profile fields: after `check_profile` (so a B1, B9 or B10 stop in the profile comes first), in `check_supported`, lists in the order of 1.2, items in list order, keys in the order of 1.2;
  - attestation: in `load_attestation`, after the existing checks of each signer.

### 1.2 The fields (every input field the probe found printed in a markdown table)

| Source | Field | Printed in (table) |
|---|---|---|
| input | `client_code` | statement part 1 |
| input | `client_name` | statement part 1 |
| rows | `id` | books-report cash book and ledgers; partners-report; statement 5.3, 5.4 |
| rows | `account` | books-report; statement part 3, 7.2 (the account code) |
| rows | `counterparty` | books-report ledgers (it must equal a profile code, so it is checked through `counterparties[].code` too) |
| rows | `remarks` | books-report cash book |
| `accounts` | `code`, `name` | books-report; statement part 3 and 7.2 |
| `counterparties` | `code` | books-report; statement (lender, family, gift, dividend and partnership tables) |
| `partners` | `code`, `supplied_by` | books-report part 3 lines; partners-report; statement 3, 5.4, 7.2 |
| `directors` | `code`, `supplied_by` | books-report 2700 lines; statement 3, 5.4, 7.2 |
| `loans` | `id`, `supplied_by` | books-report part 3 line; statement lender schedule, 7.2 |
| `assets` | `id`, `description`, `supplied_by` | statement 7.2 |
| `adjustments` | `reason`, `supplied_by` | books-report clarification list; statement 7.2 |
| `opening_debts` | `id`, `supplied_by` | books-report part 3 line; statement opening debts table, 7.2 |
| `partnership_shares` | `id`, `partner`, `source`, `supplied_by` | books-report; statement 5.5, 7.2 |
| attestation | `signers[].name` | statement 7.3 |

Not printed anywhere in the markdown, so left free: rows `reference`, `beneficiary`, `source`, `transfer_pair`; `supplied_by` of `entity`, `year_end`, `commencement_date`, `periods`, `accounts`, `counterparties`; attestation `supplied_by` and `date`. Dates, numbers, `role`, `category`, `opening_basis` and `purpose` are already checked to a fixed form, so they cannot hold a pipe.

### 1.3 Cases (each a single change to the fixture named; `n` is the 1-based position)

| Case | Fixture and change | Script | Expected |
|---|---|---|---|
| T1 | K95, row 31 (K95-106) `remarks` `Loan repayment | LND1 (synthetic)` | `books.py` | exit 1, stderr `input error: row 31 remarks must not contain a pipe (|) or a line break` |
| T2 | as T1 | `books_report.py`, `books_partners.py`, `statement_of_accounts.py --period 2024` (signers P1, P2) | each: exit 1, the same stderr line, stdout empty, `--out` not created |
| T3 | K95, row 31 `remarks` with an LF inside (`Loan repayment` LF `LND1`) | `books.py` | as T1 |
| T4 | K95, row 31 `remarks` with CR, then with U+2028 (two runs) | `books.py` | as T1, each run |
| T5 | K95, `client_name` `Kestrel Looms | (synthetic)` | `books.py` | exit 1, `input error: client_name must not contain a pipe (|) or a line break` |
| T6 | K95, `books_profile.partners[1].supplied_by` `synthetic` LF `x` | `books.py` | exit 1, `input error: books_profile.partners[1].supplied_by must not contain a pipe (|) or a line break` |
| T7 | K95, `books_profile.adjustments[1].reason` with a pipe | `books_report.py` | exit 1, `input error: books_profile.adjustments[1].reason must not contain a pipe (|) or a line break` |
| T8 | K95, counterparty `FAM1` renamed `FAM|1` everywhere (profile code and every row) | `books.py` | exit 1, `input error: row 10 counterparty must not contain a pipe (|) or a line break` (row 10, K95-010, is the first FAM1 row; rows are checked before the profile) |
| T8b | K94, counterparty `SH1` renamed `SH|1` in `counterparties` and in the K94-001 adjustment (no row names SH1) | `books.py` | exit 1, `input error: books_profile.counterparties[4].code must not contain a pipe (|) or a line break` |
| T9 | K94, `books_profile.directors[1].supplied_by` with a pipe | `books.py` | exit 1, `input error: books_profile.directors[1].supplied_by must not contain a pipe (|) or a line break` |
| T10 | K93, `books_profile.partnership_shares[2].source` with an LF | `books.py` | exit 1, `input error: books_profile.partnership_shares[2].source must not contain a pipe (|) or a line break` |
| T11 | K92 run B, `books_profile.opening_debts[1].id` `OD|1` | `books.py` | exit 1, `input error: books_profile.opening_debts[1].id must not contain a pipe (|) or a line break` |
| T12 | K95 2024 statement, attestation `signers[1].name` `Partner | One` | `statement_of_accounts.py` | exit 1, `input error: attestation: signers[1].name must not contain a pipe (|) or a line break` |
| T13 | K95, row 31 `reference` `K95|REF-106` (a field that is not printed) | `books.py`, `books_report.py` | exit 0 in both; `books.py` stdout 382bb616 (it reads `reference` only in the shape check); `books-report.md` equals the K95 report byte for byte (md b358ec00); `books-report.json` differs from K95's only if the JSON carries the reference (it is checked, not predicted) |
| T14 | K95, row 31 `remarks` with a pipe and `books_profile.year_end.value` `12-30` | `books.py` | exit 1, the T1 line (row input errors come before every books stop) |
| T15 | K95, `books_profile.partners[1].supplied_by` with a pipe and `entity.value` `trust` | `books.py` | exit 3, stop B9 (`check_profile` runs before the new profile check, 1.1 order) |
| T16 | K95, `books_profile.partners[1].supplied_by` with a pipe and `year_end.value` `12-30` | `books.py` | exit 1, the T6 line (the new check is in `check_supported`, before the books run that stops B6) |

Checks of the positions used: K95 row 31 is K95-106 and row 10 (K95-010) is the first row with counterparty FAM1; K95 has one adjustment (K95-107); K94 `counterparties` are CUS1, CUS2, SUP1, SH1, SH2, FAM1, so SH1 is 4, and no K94 row names SH1 (K94-001 gets it by its adjustment); K93 `partnership_shares[2]` is PS2; K92 run B `opening_debts[1]` is OD1; K94 `directors[1]` is D1. No string in the eight files of `evals/books/inputs/` holds a pipe or a line break today.

## 2. Item 2: `--out` naming a file

### 2.1 The rule (set here, on Anthony's default)

- In every script that takes `--out` (`books_report.py`, `books_partners.py`, `statement_of_accounts.py`; `books.py` has none): when the `--out` path exists and is not a folder, the run is an input error, `input error: --out is a file, not a folder`. Exit 1, stdout empty, the file left unchanged byte for byte.
- When it is checked (set here): right after the arguments are read, before the input is read. It is an argument error, so it comes before any input error or books stop.
- Any other failure to make the folder (set here; for example a part of the path is a file, `<file>/sub`): `input error: --out cannot be made a folder: <the --out value as given>`. Exit 1, stdout empty. This is caught where the folder is made, after the run, so a books stop still comes first in that case.

### 2.2 Cases

| Case | Run | Expected |
|---|---|---|
| O1 | `books_report.py` K95 `--out F`, F an existing file of 3 bytes `abc` | exit 1, stderr `input error: --out is a file, not a folder`, stdout empty, F still `abc` |
| O2 | `books_partners.py` K95 `--out F` | as O1 |
| O3 | `statement_of_accounts.py` K95 `--period 2024 --attestation <P1, P2> --out F` | as O1 |
| O4 | `books_report.py` with a missing input file and `--out F` | as O1 (the `--out` check comes first) |
| O5 | `books_report.py` K95 with `year_end.value` `12-30` and `--out F` | as O1 (before the B6 stop) |
| O6 | `books_report.py` K95 `--out F/sub` (F an existing file) | exit 1, stderr `input error: --out cannot be made a folder: F/sub` (the value exactly as given), stdout empty |
| O7 | `books_report.py` K95 `--out D`, D an existing empty folder | exit 0, as now |
| O8 | each of O1 to O3 with PYTHONIOENCODING=cp1252 and F named `Ọ-file` | as O1; stderr is not reconfigured (as `books.py`), so the line is ASCII and the same bytes |

## 3. Item 4: a partner not yet in force with a nil balance (VT 2024)

### 3.1 The rule (set here, on Anthony's default)

In the statement of accounts for a period, a partner is left out of part 3 (the `<code> current account` line) and of note 5.4 (the row) when all three hold:
1. no share entry of that partner is in force on any day of the period (with B8, on the period's first day);
2. the partner's current account (32n0) and drawings (33n0) are nil at the period start and at the period end;
3. no entry of the period posts to either account.

A partner who has left (all share entries ended before the period) and meets 2 and 3 is left out the same way (set here; VT has no such partner, so case R4 below is the only test).

This applies to the statement only. `books-report.md` (B3) and `partners-report.md` (B4) are not changed. In the statement JSON, the partner's item is left out of `financial_position.equity` and `notes.current_accounts` the same way; `partner_shares` (the B4 object) is not changed.

### 3.2 Cases

- **R1, VT 2024** (`b5-expected-addendum.md` D2: K95 with the five VT partner entries; signers P1 and P2): exit 0. Part 3 has no line `| P3 current account | 0.00 |`; the lines before and after are unchanged: `| P2 current account | 43,332.14 |` then `| **Total equity** | **106,664.28** |`. Note 5.4 has no row `| P3 | 0.00 | not in force | 0.00 | none | 0.00 | none |`; its rows are P1 and P2 as `b5-expected.md` section 4. Every other line of the file is as today. This replaces the 5.4 P3 row bullet of D2 for 2024; D2 itself is not edited (its test changes, section 9).
- **R2, VT 2025 and 2026**: unchanged (P3 is in force).
- **R3, JSON of R1**: `financial_position.equity` holds 3150, 3210, 3220 (no 3230); `notes.current_accounts` holds P1 and P2; `partner_shares.allocation` still holds P3 with `share` null and `amount` null.
- **R4, a partner who has left**: a leaver who shared in an earlier period has a current account that is not nil unless every share was drawn, so no K95 variant gives one cheaply. R4 is a function case instead: the K95 2027 books, with a partner P3 whose only entry ends 2026-12-31 added to the partner list given to the part 3 and 5.4 functions, and P3's 32n0 and 33n0 nil and unposted in 2027: P3 is left out of both. (If Anthony rules the leaver rule out, R4 is dropped.)

## 4. Item 5: a company with an opening position (K94 variants)

### 4.1 Variant CO1 (K94, an opening deficit)

Changes to K94, profile only (rows unchanged):
- `counterparties` gains `{"code": "LND1", "role": "lender", "supplied_by": "synthetic", "date": "2026-11-29"}` after FAM1.
- `opening_debts` (new key, after `adjustments`):
  - `{"id": "OD1", "counterparty": "SUP1", "opening_basis": "confirmed", "amount": 10000, "supplied_by": "synthetic", "date": "2026-11-29"}`
  - `{"id": "OD2", "counterparty": "LND1", "opening_basis": "estimate", "amount": null, "owner_estimate": 30000, "ledger": "2111", "repayments": [], "supplied_by": "synthetic", "date": "2026-11-29"}`

Workings (rules `opening-expected.md` 2.2, 2.6; r1 3.2, 3.3):
- O entry, dated 2025-04-01, first in the 2025 journal: debts confirmed 10,000.00 (OD1 to 2500:SUP1; OD2 is an estimate, not posted); bank opening balances 0.00; gap 0 - 10,000 = -10,000, so Dr 3160 10,000.00.
- K94-004 (fixed_asset_purchase, SUP1) is not one of the seven supplier categories, so it posts as now.
- K94-008 (purchases, SUP1, 25,000.00, 2025-07-01) clears 2500:SUP1 first: 10,000.00; the excess 15,000.00 goes to 5000; F7.
- K94-104 (purchases, SUP1, 48,500.00, 2026) finds 2500:SUP1 nil and posts as now, no flag.
- 2025 purchases 25,000.00 becomes 15,000.00; profit 177,900.55 + 10,000.00 = 187,900.55. 2026 profit unchanged, 106,450.55. Retained result 187,900.55 at 2025, 187,900.55 + 106,450.55 = 294,351.10 at 2026.

Journal (only the entries that change; every other entry as `company-expected.md` 9):

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| O25-1 | opening | 3160 10,000.00 | 2500:SUP1 10,000.00 | 10,000.00 |
| J25-08 | K94-008 | 2500:SUP1 10,000.00; 5000 15,000.00 | 1010 | 25,000.00 |
| C25-1 | close | 4000 245,000.55 | 5000 15,000.00; 6100 100.00; 6200 30,000.00; 6600 12,000.00; 3900 187,900.55 | 245,000.55 |
| C25-2 | retain | 3900 187,900.55 | 3800 187,900.55 | 187,900.55 |

C26-1 and C26-2 are unchanged (106,450.55).

Trial balance before closing (changed lines; the rest as `company-expected.md` 11):

| Account | 2025 Dr | 2025 Cr | 2026 Dr | 2026 Cr |
|---|---|---|---|---|
| 2111 Opening debt OD2 (LND1) | | 0.00 | | 0.00 |
| 2500 Opening creditors | | 0.00 | | 0.00 |
| 2600 Repaid, opening balance not supplied | | 0.00 | | 0.00 |
| 3160 Opening balance, not yet attributed | 10,000.00 | | 10,000.00 | |
| 3800 Retained result | | 0.00 | | 187,900.55 |
| 5000 Purchases and cost of sales | 15,000.00 | | 48,500.00 | |
| **Total** | **435,000.55** | **435,000.55** | **547,900.55** | **547,900.55** |

- 2025 Dr: 247,900.55 + 120,000 + 10,000 + 15,000 + 100 + 30,000 + 12,000 = 435,000.55. Cr: 40,000 + 150,000 + 245,000.55 = 435,000.55.
- 2026 Dr: 302,351.10 + 120,000 + 12,000 + 10,000 + 48,500 + 50 + 30,000 + 9,999.45 + 15,000 = 547,900.55. Cr: 150,000 + 187,900.55 + 210,000 = 547,900.55.
- Line order: 2111 after the (empty) loan ledgers; 2500 and 2600 after 2400; 3160 after 3150 (`opening-expected.md` 2.4; `company-expected.md` 11 for the rest).

Statement of financial position (B3 `books-report.md` lines and statement part 3; order `company-expected.md` 13 with G1):

| Line | 2025-12-31 | 2026-12-31 |
|---|---|---|
| Fixed assets at cost | 120,000.00 | 120,000.00 |
| BK1 | 247,900.55 | 302,351.10 |
| Owed by director D1 | (not listed) | 12,000.00 |
| **Total assets** | **367,900.55** | **434,351.10** |
| Opening debt OD2 (LND1) | 0.00 | 0.00 |
| Funds held for others | 0.00 | 0.00 |
| Suspense | 0.00 | 0.00 |
| Reversals clearing | 0.00 | 0.00 |
| Opening creditors | 0.00 | 0.00 |
| Repaid, opening balance not supplied | 0.00 | 0.00 |
| Director's loan account D1 | 40,000.00 | (not listed) |
| Director's loan account D2 | 0.00 | 0.00 |
| **Total liabilities** | **40,000.00** | **0.00** |
| **Net assets** | **327,900.55** | **434,351.10** |
| Share capital | 150,000.00 | 150,000.00 |
| Gifts received | 0.00 | 0.00 |
| Opening balance, not yet attributed | -10,000.00 | -10,000.00 |
| Retained result | 187,900.55 | 294,351.10 |
| **Total equity** | **327,900.55** | **434,351.10** |

Checks: 2025 367,900.55 - 40,000 = 327,900.55 = 150,000 - 10,000 + 187,900.55. 2026 434,351.10 - 0 = 434,351.10 = 150,000 - 10,000 + 294,351.10.

Flags (order r1 3.1, F9 after F8 `company-expected.md` 6):
- 2025: `F4: Adjustment applied: row K94-001, capital_investment_keyword to share_capital, supplied by synthetic on 2026-11-27`; `F7: Supplier payment above the opening balance owed: row K94-008, 15,000.00 posted to 5000`; `F6: Opening balance not yet attributed: deficit of 10,000.00 (the debts exceed the cash), for the accountant`; `F8: Opening amount is an estimate, to be confirmed with the creditor: OD2 LND1, owner's estimate 30,000.00, repaid to date 0.00 (no rows)`.
- 2026: the same F6 and F8 lines, then `F9: Director's loan account overdrawn at the period end: D1 owes the company 12,000.00, for the accountant`.

Creditors (books JSON, keys r1 3.5; money values shown as text):

| Period | id | account | opening | paid | interest | interest_not_supplied | principal | excess | still_owed | repaid_to_date | estimate_still_owed | rows |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | OD1 | 2500:SUP1 | 10,000.00 | 25,000.00 | null | [] | 10,000.00 | 15,000.00 | 0.00 | null | null | K94-008 |
| 2025 | OD2 | 2600:LND1 | null | 0.00 | 0.00 | [] | 0.00 | null | null | 0.00 | 30,000.00 | none |
| 2026 | OD1 | 2500:SUP1 | 0.00 | 0.00 | null | [] | 0.00 | 0.00 | 0.00 | null | null | none (K94-104 posts after the debt is used up) |
| 2026 | OD2 | 2600:LND1 | null | 0.00 | 0.00 | [] | 0.00 | null | null | 0.00 | 30,000.00 | none |

`basis` confirmed and estimate; `owner_estimate` null for OD1, 30,000.00 for OD2.

Unchanged: the tie-out (every opening balance is nil, so the 1010 ledger is as K94: `company-expected.md` 16); the clarification list (the estimate is a lender's with no rows, and F7 rows are not listed, `opening-expected-r1.md`); 2700:D1 and F9; the tax-tests input.

Monthly cash flow (B3): July 2025 has Operating -15,000.00 (was -25,000.00) and Opening creditors -10,000.00 (`b3-expected.md` 107: a 2500 posting is Opening creditors out). Every other cell as K94.

**Statement, period 2026** (tax-tests T0 and signers of `company-expected.md` 20.1, as G4). Exit 0. The file equals the G4 block except these lines:
- Part 3: the table is the 2026 column above, line for line (`| Line | Amount |` form). The line `No loans.` after it is replaced by:

  ```
  Opening debts owed:

  | Opening debt | Counterparty | Basis | At the start | Repaid in the period | Interest paid | At the end |
  |---|---|---|---|---|---|---|
  | OD1 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |
  | OD2 | LND1 | estimate, owner's estimate 30,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
  ```
  (E1.1, E1.3, E1.6: no loan, so the lender schedule prints nothing; OD1's 2500:SUP1 is nil at the 2026 start and no O entry is in 2026.)
- 5.1 flags: `- F6: ...deficit of 10,000.00...`, `- F8: ...OD2 LND1...`, then the F9 line, in that order (texts as above).
- 5.2: `No loans.` is replaced by `- OD1 (SUP1): no rows in the period.` and `- OD2 (LND1): no rows in the period.` (E1.7).
- 5.4: `Retained result: brought forward 187,900.55, result for the period 106,450.55, carried forward 294,351.10.`
- 7.2, profile records: after `Director D2` and before `Asset FA1`: `| Opening debt OD1 | SUP1, confirmed 10,000.00 | synthetic | 2026-11-29 |` and `| Opening debt OD2 | LND1, estimate, owner's estimate 30,000.00 | synthetic | 2026-11-29 |` (order: partners, directors, partnership shares, loans, opening debts, assets, adjustments, as E2 has for the items it holds; set here for directors and assets).
- Part 4, part 6 (cash at the start 247,900.55, end 302,351.10, `Opening balances brought in` and `Opening creditors paid` 0.00), 5.3, 7.1 and 7.3: as G4.
- JSON: `opening_debts` after `loan_schedule`, and `notes.opening_debts` after `notes.loans` (E1.5): OD1 `{debt OD1, counterparty SUP1, basis confirmed, owner_estimate null, account 2500:SUP1, at_start 0.00, repaid 0.00, interest_paid 0.00, at_end 0.00}`, OD2 `{debt OD2, counterparty LND1, basis estimate, owner_estimate 30,000.00, account 2600:LND1, at_start 0.00, repaid 0.00, interest_paid 0.00, at_end 0.00}`; notes items `{debt OD1, counterparty SUP1, rows []}` and the same for OD2.

The 2025 company statement is not reachable (its tax-tests result would be YA 2025, old law, `company-expected-addendum.md` G3 Y3), so CO1 tests 2025 through the books and the B3 report only.

### 4.2 Variant CO2 (K94, an opening surplus)

CO1 plus `accounts[1].opening_balance` 25,000 and every BK1 row `balance` + 25,000 (K94-001 125,000 ... K94-108 327,351.10).

- O25-1: Dr 1010 25,000.00; Cr 2500:SUP1 10,000.00; Cr 3160 15,000.00 (gap 25,000 - 10,000 = 15,000). Amount 25,000.00.
- 1010: 272,900.55 at 2025, 327,351.10 at 2026; every month end + 25,000 against K94, ledger and statement both.
- 3160 Cr 15,000.00 both periods; F6 `Opening balance not yet attributed: surplus of 15,000.00 (the cash exceeds the debts), for the accountant` in both periods.
- Trial balance: 2025 Dr 435,000.55 + 25,000 - 10,000 = 450,000.55, Cr 435,000.55 + 15,000 = 450,000.55; 2026 Dr 547,900.55 + 25,000 - 10,000 = 562,900.55, Cr 547,900.55 + 15,000 = 562,900.55.
- Statement of financial position: 2025 BK1 272,900.55, total assets 392,900.55, liabilities 40,000.00, net 352,900.55, equity 150,000 + 0 + 15,000.00 + 187,900.55 = 352,900.55. 2026 BK1 327,351.10, total assets 459,351.10, liabilities 0.00, net 459,351.10, equity 150,000 + 0 + 15,000.00 + 294,351.10 = 459,351.10.
- Cash flow (B3): April 2025 Opening 25,000.00. Statement 2026 part 6: cash at the start 272,900.55, end 327,351.10, net 54,450.55 as G4.
- Statement 2026: as CO1 with BK1 327,351.10, total assets and net assets 459,351.10, `Opening balance, not yet attributed` 15,000.00, total equity 459,351.10, the surplus F6 line, cash at the start and end above, and 7.2 BK1 closing statement balance 327,351.10.

## 5. Item 6: an individual with an opening position (K93 variants)

Logged for B8 on 2026-11-29 (`progress.md`, with `company-expected-addendum-5.md` M7.1).

### 5.1 Variant IO1 (K93, an opening deficit)

Changes to K93:
- `accounts[2]` (BK2) `opening_balance` 3,000, and every BK2 row `balance` + 3,000: K93-051 28,000; K93-052 20,000; K93-053 13,000; K93-151 43,000; K93-152 55,000; K93-153 50,000; K93-154 30,000.
- `counterparties` gains `{"code": "LND2", "role": "lender", "supplied_by": "synthetic", "date": "2026-11-29"}` after FAM2. (A second lender, because an opening debt for LND1 would put L1 and the debt in one pool, and K93-105 is listed on neither, which stops B7 by design.)
- `opening_debts`:
  - `{"id": "OD1", "counterparty": "SUP1", "opening_basis": "confirmed", "amount": 12000, "supplied_by": "synthetic", "date": "2026-11-29"}`
  - `{"id": "OD2", "counterparty": "LND2", "opening_basis": "estimate", "amount": null, "owner_estimate": 5000, "ledger": "2111", "repayments": [], "supplied_by": "synthetic", "date": "2026-11-29"}`

Workings:
- O24-1, dated 2024-04-01: Dr 1020 3,000.00 (BK2 opened on the commencement date); Cr 2500:SUP1 12,000.00; gap 3,000 - 12,000 = -9,000, so Dr 3160 9,000.00. Amount 12,000.00.
- K93-002 (purchases, SUP1, 20,000.00, 2024-04-15) clears 2500:SUP1 12,000.00; excess 8,000.00 to 5000; F7. K93-102 (purchases, SUP1, 35,000.00, 2025) posts as now.
- 2024 business profit 75,650.50 + 12,000.00 = 87,650.50; total income from all sources 121,900.75 + 12,000.00 = 133,900.75 (C24-2). 2025 unchanged: 70,450.55 and 104,450.65.
- Owner's capital account: 2024 0 + 50,000 + 133,900.75 - 25,000 = 158,900.75; 2025 158,900.75 + 0 + 104,450.65 - 40,000 = 223,351.40.

Journal (changed entries; the rest as `individual-expected.md` 10):

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| O24-1 | opening | 1020 3,000.00; 3160 9,000.00 | 2500:SUP1 12,000.00 | 12,000.00 |
| J24-02 | K93-002 | 2500:SUP1 12,000.00; 5000 8,000.00 | 1010 | 20,000.00 |
| C24-1 | close | 4000 127,000.50; 4200 46,250.25 | 5000 8,000.00; 6100 100.00; 6200 30,000.00; 6800 1,250.00; 3900 133,900.75 | 173,250.75 |
| C24-2 | result | 3900 133,900.75 | 3200 133,900.75 | 133,900.75 |

C24-3, C24-4 and every 2025 entry unchanged.

Trial balance before closing (changed lines; the rest as `individual-expected.md` 12):

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1020 BK2 | 13,000.00 | | 30,000.00 | |
| 2111 Opening debt OD2 (LND2) | | 0.00 | | 0.00 |
| 2500 Opening creditors | | 0.00 | | 0.00 |
| 2600 Repaid, opening balance not supplied | | 0.00 | | 0.00 |
| 3160 Opening balance, not yet attributed | 9,000.00 | | 9,000.00 | |
| 3200 Owner's capital account | | 0.00 | | 158,900.75 |
| 5000 Purchases and cost of sales | 8,000.00 | | 35,000.00 | |
| **Total** | **331,250.75** | **331,250.75** | **388,900.85** | **388,900.85** |

- 2024 Dr: 218,650.50 + 13,000 + 26,250.25 + 9,000 + 25,000 + 8,000 + 100 + 30,000 + 1,250 = 331,250.75. Cr as K93: 331,250.75.
- 2025 Dr: 219,101.05 + 30,000 + 41,250.35 + 9,000 + 40,000 + 35,000 + 50 + 4,500 + 9,999.45 = 388,900.85. Cr: 49,000 + 15,000 + 12,000 + 158,900.75 + 120,000 + 25,000.10 + 9,000 = 388,900.85.
- Line order: 2111 after 2101 (the loan); 2500 and 2600 after 2400; 3160 after 3150 and before 3170.

Statement of financial position (order `individual-expected.md` 15):

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| Fixed assets at cost | 0.00 | 0.00 |
| BK1 | 218,650.50 | 219,101.05 |
| BK2 | 13,000.00 | 30,000.00 |
| Partnership PTN1: share not yet drawn | 26,250.25 | 41,250.35 |
| **Total assets** | **257,900.75** | **290,351.40** |
| Loan L1 (LND1) | 75,000.00 | 49,000.00 |
| Opening debt OD2 (LND2) | 0.00 | 0.00 |
| Funds held for others | 0.00 | 0.00 |
| Suspense | 18,000.00 | 0.00 |
| Reversals clearing | 0.00 | 0.00 |
| Opening creditors | 0.00 | 0.00 |
| Repaid, opening balance not supplied | 0.00 | 0.00 |
| **Total liabilities** | **93,000.00** | **49,000.00** |
| **Net assets** | **164,900.75** | **241,351.40** |
| Gifts received | 15,000.00 | 15,000.00 |
| Opening balance, not yet attributed | -9,000.00 | -9,000.00 |
| Family support received | 0.00 | 12,000.00 |
| Owner's capital account | 158,900.75 | 223,351.40 |
| **Total equity** | **164,900.75** | **241,351.40** |

Checks: 2024 257,900.75 - 93,000 = 164,900.75 = 15,000 - 9,000 + 0 + 158,900.75. 2025 290,351.40 - 49,000 = 241,351.40 = 15,000 - 9,000 + 12,000 + 223,351.40.

Flags:
- 2024: `F7: Supplier payment above the opening balance owed: row K93-002, 8,000.00 posted to 5000`; `F3: Suspense not nil at the period end: 18,000.00, rows K93-013`; `F5: Gifts received of 15,000.00 are held in equity: for the accountant`; `F6: Opening balance not yet attributed: deficit of 9,000.00 (the debts exceed the cash), for the accountant`; `F8: Opening amount is an estimate, to be confirmed with the creditor: OD2 LND2, owner's estimate 5,000.00, repaid to date 0.00 (no rows)`; then the F10 line of K93 2024.
- 2025: the F1 line of K93; F5; the F6 and F8 lines above; then the F10 and F11 lines of K93 2025 (P5).
- Order (set here): F10 and F11 come after F8, as F9 does for a company (`company-expected.md` 6); no accepted hand file has an individual with an opening position.

Creditors (books JSON): 2024 OD1 `2500:SUP1`, opening 12,000.00, paid 20,000.00, interest null, principal 12,000.00, excess 8,000.00, still_owed 0.00, rows K93-002; OD2 `2600:LND2`, opening null, paid 0.00, interest 0.00, principal 0.00, excess null, repaid_to_date 0.00, estimate_still_owed 5,000.00, rows none. 2025: OD1 opening 0.00, paid 0.00, principal 0.00, excess 0.00, still_owed 0.00, rows none (K93-102 after the debt is used up); OD2 as 2024.

Tie-out: BK1 as K93; BK2 ledger and statement both + 3,000 at every month end from 2024-04 (`individual-expected.md` 18 + 3,000).

Monthly cash flow (B3): April 2024 Opening 3,000.00; K93-002 gives Operating -8,000.00 and Opening creditors -12,000.00 (was Operating -20,000.00).

Income by source: 2024 business 87,650.50, total 133,900.75; 2025 as K93.

**Statement, period 2025** (signers of 23.1). Exit 0. The file equals 23.4 with the P5 F11 line, except:
- Part 3 table: the 2025 column above. After the lender schedule (unchanged), a blank line and:

  ```
  Opening debts owed:

  | Opening debt | Counterparty | Basis | At the start | Repaid in the period | Interest paid | At the end |
  |---|---|---|---|---|---|---|
  | OD1 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |
  | OD2 | LND2 | estimate, owner's estimate 5,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
  ```
- 5.1 flags: F1, F5, `- F6: ...deficit of 9,000.00...`, `- F8: ...OD2 LND2...`, F10, F11.
- 5.2: `- L1 (LND1): rows in the period K93-105`, `- OD1 (SUP1): no rows in the period.`, `- OD2 (LND2): no rows in the period.`, then the F1 line.
- 5.4: `| 158,900.75 | 0.00 | 104,450.65 | 40,000.00 | none | 5,000.00 (K93-153) | 223,351.40 |`.
- Part 6: `| Cash at the start of the period | 231,650.50 |` (218,650.50 + 13,000) and `| **Cash at the end of the period** | **249,101.05** |` (219,101.05 + 30,000); every other line, net 17,450.55, as 23.4.
- 7.2: BK2 closing statement balance 30,000.00; profile records after `Loan L1`: `| Opening debt OD1 | SUP1, confirmed 12,000.00 | synthetic | 2026-11-29 |`, `| Opening debt OD2 | LND2, estimate, owner's estimate 5,000.00 | synthetic | 2026-11-29 |`.
- JSON: the two `opening_debts` keys as in CO1, with OD2 `counterparty LND2`, `owner_estimate 5,000.00`, `account 2600:LND2`.
- Period 2024: stops A1 exactly as 23.6 (the suspense row K93-013 is unchanged).

### 5.2 Variant IO2 (K93, an opening surplus)

IO1 with BK2 `opening_balance` 15,000 and every BK2 balance + 15,000 against K93 (40,000; 32,000; 25,000; 55,000; 67,000; 62,000; 42,000).

- O24-1: Dr 1020 15,000.00; Cr 2500:SUP1 12,000.00; Cr 3160 3,000.00. Amount 15,000.00.
- F6 `Opening balance not yet attributed: surplus of 3,000.00 (the cash exceeds the debts), for the accountant`, both periods.
- Trial balance: 2024 Dr 331,250.75 + 15,000 - 12,000 = 334,250.75, Cr 331,250.75 + 3,000 = 334,250.75; 2025 Dr 376,900.85 + 15,000 = 391,900.85, Cr 376,900.85 + 3,000 + 12,000 = 391,900.85.
- Statement of financial position: 2024 BK2 25,000.00, total assets 269,900.75, liabilities 93,000.00, net 176,900.75 = 15,000 + 3,000 + 0 + 158,900.75; 2025 BK2 42,000.00, total assets 302,351.40, liabilities 49,000.00, net 253,351.40 = 15,000 + 3,000 + 12,000 + 223,351.40.
- Statement 2025: as IO1 with BK2 42,000.00, total assets 302,351.40, net assets and total equity 253,351.40, `Opening balance, not yet attributed` 3,000.00, the surplus F6 line, cash at the start 243,650.50 and at the end 261,101.05, 7.2 BK2 closing statement balance 42,000.00.

## 6. Item 7: a row with a director's code dated outside that director's dates

### 6.1 The rule (set here, on Anthony's default: a flag, not a stop)

- New flag **F12** (the next free code), a row flag: `F12: Row dated outside the director's dates: row <id>, <category>, director <code> (from <from> to <to or open>), for the accountant`.
- It is raised for each row that posts to a director's loan account `2700:<code>` on a day outside that director's `from` and `to` (both days inside; `company-expected-addendum-6.md` N1). The rows that post there: `drawings` with the director's code, and `family_support` and the excess of `funds_held_out` charged to the family counterparty's `drawings_partner` (set here; Anthony's M7.2 names only the director's code on the row, choice 10.6).
- Order: a row flag, after F7 in the row-flag groups (F1, F2, F7, F12, each in posting order; set here).
- Nothing else changes: the row posts as now. The statement's 5.1 lists F12 with the other flags of the period.

### 6.2 Cases (K94, books and the B3 report; profile changes only)

| Case | Change | Expected |
|---|---|---|
| VD1 | `directors[1]` (D1) `from` 2025-05-01 | exit 0; books as K94; 2025 flags: the F4 line, then `F12: Row dated outside the director's dates: row K94-003, drawings, director D1 (from 2025-05-01 to open), for the accountant`; 2026 flags as K94 (K94-102, K94-106, K94-109 are inside). 2026 statement: as G4 except 7.2 `| Director D1 | from 2025-05-01 to open | synthetic | 2026-11-27 |` |
| VD2 | D1 `to` 2026-09-30 | exit 0; 2026 flags: `F12: Row dated outside the director's dates: row K94-109, family_support, director D1 (from 2025-04-01 to 2026-09-30), for the accountant`, then the F9 line. K94-106 (2026-08-10) is inside, no flag. (The 2026 statement then needs D2 as signer, as N1; not part of this case) |
| VD3 | D1 `from` 2025-04-10 (the day of K94-003) | exit 0, no F12 (the first day is inside) |
| VD4 | D1 `to` 2026-11-20 (the day of K94-109) | exit 0, no F12 (the last day is inside) |
| VD5 | VD1 with M6.2 ruled "drawings only" | as VD1 (K94-003 is a drawings row) |
| VD6 | VD2 with "drawings only" | no F12 (K94-109 is family_support) |

## 7. Item 8: `mutate_books.py` in parts (`company-expected-addendum-6.md` N5)

### 7.1 Today

`mutate_books.py` has no FIRST LAST arguments; it runs its 61 entries (52 mutants, the 3 retired M19, M32, M33 and the 6 equivalents) in one run, and at the end requires the retired names seen in the run to equal the retired set. The B6 and B7 wrappers ran it in slices of 25 (1-25, 26-50, 51-61), so each part saw only some retired names and printed `retired: [...], expected exactly [...] (harness fault)`.

### 7.2 The rule (set here, on Anthony's words: counted across the parts)

1. `mutate_books.py [FIRST LAST]` picks a slice of the 61 entries, as the other harnesses do (1-based, inclusive; no arguments is the whole list).
2. In every run, whatever the slice: every RETIRED name must be in MUTANTS exactly once, and its old text must be absent from `books.py`; otherwise a harness fault. (A retired entry outside the slice is still checked, so no part can miss a stale retired text.)
3. A part reports the retired entries inside its slice: `<name>: retired (<reason>)`, and `<k> retired in this part`.
4. The equality check (the retired names seen equal the retired set) is made only on a whole run (no slice). Across the parts of a full set of slices the counts add up to 3.
5. Everything else as now (the unmutated check, faults, survivors, equivalents).

### 7.3 Expected output on the placed `books.py` (2ea13e6e)

| Run | Retired lines | Counts line ends | Fault lines |
|---|---|---|---|
| `1 25` | `M19 B7 owed: retired (...)` | `... 0 harness faults; 1 retired in this part` | none |
| `26 50` | M32 and M33 | `... 0 harness faults; 2 retired in this part` | none |
| `51 61` | none | `... 0 harness faults; 0 retired in this part` | none |
| no arguments | all three | `... 0 harness faults; 3 retired` | none |

Exit 0 in each when nothing survives. The caught counts across the three parts add to 52 and the equivalents to 6 (positions 56 to 61 are the six equivalents).

A mutant of the harness itself for phase 2: a retired text put back into `books.py` must give a fault line in every part, also in a part whose slice does not hold it.

## 8. Item 9: the `test_categorize_baseline.py` docstring (logged in `progress.md`, "B1 closed")

Line 7 today: `    python -B test_categorize_baseline.py            # draft in this folder`. Since the B1 placement the default target is the plugin's `scripts/` (line 19, `TARGET = ... CATEGORIZE_DIR, SCRIPTS`), so the comment is wrong.

Proposed (set here):
- line 7: `    python -B test_categorize_baseline.py            # the plugin's scripts/categorize.py (default)`
- line 8: `    CATEGORIZE_DIR=<folder> python -B test_categorize_baseline.py   # another copy of categorize.py`

No other line changes; the 8 tests are unchanged.

## 9. Earlier tests whose expectations these rules change

| File | Test | Change |
|---|---|---|
| `evals/books/test_statement_of_accounts.py` | `AddendumVT` 2024 (the assertion of the 5.4 P3 row from D2) | P3 row and P3 part 3 line absent (3.2 R1); a logged edit at placement |
| any placed test that passes an existing file as `--out` | none known; phase 2 reruns every placed test after the change | none expected |
| any fixture holding a pipe or a line break | none: a scan of every string of the eight files in `evals/books/inputs/` found none | none |

## 10. Choices for Anthony (each set here, default first)

1. **Items 1 and 3, where a profile field is checked:** an input error (exit 1), as the default says; or a B1 stop (exit 3), as every other books-profile value check is today (`must be non-empty text` is B1).
2. **Items 1 and 3, bank row `remarks`:** an input error as for every field; or, because `remarks` comes from the bank's narration, cleaned by the ingest-to-books bridge (open item E7) before `books.py` sees it. No real narration has been looked at for this (B8 uses invented data only).
3. **Items 1 and 3, the line-break set:** all `str.splitlines()` characters (set here); or LF and CR only.
4. **Item 2:** the `--out` file check before the input is read (set here); or where the folder is made, after the run (a stop would then come first). And the second message, `--out cannot be made a folder: <value>`, for any other failure to make the folder.
5. **Item 4:** statement only (set here), or `books-report.md` part 3 too; the leaver rule (R4) in or out; the JSON items left out with the lines (set here) or kept.
6. **Item 7:** F12 for `drawings` rows only (Anthony's M7.2 wording), or for every row charged to `2700:<code>` (set here); the code F12; its place after F7.
7. **Item 7, partners:** the same gap exists for a partner: a `drawings` row with a partner code dated before that partner's first share entry (P3 in VT before 2025) posts to P3's accounts with no flag. Log it as a B8 item with its own hand case, or leave it for after Step 5.5.
8. **Item 8:** the rule of 7.2 (each part counts its own retired entries; the whole-set check only on a whole run), or every part reports all three retired entries.
9. **Item 9:** both lines 7 and 8, or line 7 only.
10. **Variants CO1, CO2, IO1, IO2:** built in memory by the tests (as every earlier variant), or written as fixture files under `evals/books/inputs/` with their hashes logged.
