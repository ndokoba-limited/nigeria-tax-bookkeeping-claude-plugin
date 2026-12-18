# Hand case: the books input bridge (Step 5.5, job B9, E7)

Written by hand by Claude on 2026-12-01, before the bridge script exists and before any script has run on the fixture. Invented data only: an invented partnership, Heron Weaves (synthetic), code K91, with invented account numbers that cannot be real (`SYNTH-MP-0001`, `SYNTH-MP-0002`, `SYNTH-ST-0003`). This file is the design proposal (section 1) and the expected result (sections 2 to 6). Every choice marked **choice** is for Anthony's ruling; the hand results below assume the recommended option.

## 1. Design

### 1.1 Script and command line

New script `scripts/books_input.py`:

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/books_input.py" --client "<client folder>/<client>.local.md" --raw "<client folder>/raw" --code <client code> --name "<client name>" --out "<client folder>/reconciled/books/books-input.json"
```

- `--client`: the client file. The bridge reads its "Categorise register" block (`client_register.load_register`) and its "Books profile" block (`books_profile.load_books_profile`, so the profile stops B1, B9 and B10 come out as they are).
- `--raw`: one sub-folder per bank, named by its profile (`moniepoint`, `gtb`, `stanbic`, `access`), as `skills/ingest/SKILL.md` step 1 already says.
- `--code`, `--name`: written to the output as `client_code` and `client_name` (the books reports print them). **Choice C3-1:** flags, because the client file has no JSON field for them today.
- `--out`: the books input file. An `--out` inside the plugin folder, or one that is a folder, is an input error (exit 1).
- The output is then the input of every books command: `books.py "<books-input.json>" --profile "<client>.local.md"`, and the same for `books_report.py`, `books_partners.py` and `statement_of_accounts.py`.

### 1.2 What it does, in order

1. Reads the register and the books profile. The register's `own_accounts` items each gain a key `code`, the books profile account code the statement belongs to (**choice C3-2**: in the register, which already holds full account numbers and stays in the client folder; the books profile keys stay as fixed in `books-expected.md` 1.2).
2. For each sub-folder of `--raw`, in name order, loads the files with `load_statement.load_dir` (same bank profile, chunk merge and chain reorder as `ingest`).
3. Maps each loaded statement to a code: the header `account_no` must equal one `own_accounts[].number`, whose `code` must be a books profile account. Every books profile account must have exactly one statement.
4. Per account, in books profile order: the parser flags (status other than COMPLETED, negative settlement amount, balance chain broken, gap between date-chunked files) stop; a chain tie (`chain_ambiguous_flags`) is counted and printed, not a stop (**choice C3-3**: check #3 still catches any wrong order it causes); currency must be NGN (**choice C3-4**: FX is out of scope, a USD account stops); every amount must be a whole number of kobo; then `load_statement.check_account` runs checks #1, #2, #3, #6, #12, reversal netting and #11, and any check with `passed` false stops (#12 never fails); then the first row's derived opening balance (check #1's `opening_balance_derived`) must equal the account's `opening_balance` in the books profile.
5. Gives each row an id (1.3).
6. Reversal pairs: the row positions of `reversal_netting` are turned into row ids (`reversed_ids`).
7. Own-account transfers: `categorize.find_internal_transfers` for every two accounts, in books profile order, each in both directions, with the register's `own_accounts` items and `transfer_pattern`. A confirmed pair found in both directions counts once. Any ambiguous candidate stops; so does a row in two pairs.
8. Builds one frame of all rows (columns `id`, `account`, `trans_date`, `reference`, `remarks`, `beneficiary`, `source`, `debit`, `credit`, `balance`; a bank without `beneficiary` or `source` gets them as empty text) and calls `categorize.books_categorize(df, register, transfer_pairs, reversed_ids)`.
9. Writes the output (1.4) and prints counts only (section 4).

It never edits a row: amounts, dates, balances and narrations are written as the bank profile read them. It does not apply `adjustments` (`books.py` applies them from the profile). It never prints a narration, a name or an account number: a statement is named by its bank folder and file position, an account by its books profile code, a row by its id.

### 1.3 Row ids (choice C3-5)

`<account code>-<YYYYMMDD>-<nn>`: the account's books profile code, the row's date, and the row's position among that account's rows on that day in balance-chain order, two digits from `01` (three if a day has more than 99 rows). Ids stay the same between runs while the statements are the same, whatever the chunking of the files, because the chain order does not depend on the files. A later export that adds a row inside an already-loaded day would move the ids after it on that day; `adjustments`, loan `repayments` and asset `row_id` entries that name a moved id then stop B4 or B7 in `books.py`, so nothing is posted against the wrong row. The rejected option is a content hash: stable even then, but unreadable in the profile.

### 1.4 Output (books-expected.md section 1.1)

One JSON object with the keys `client_code`, `client_name`, `rows`, in that order (no `books_profile`: the books scripts take `--profile`). Each row has exactly the keys `id`, `account`, `trans_date`, `reference`, `remarks`, `beneficiary`, `source`, `debit`, `credit`, `balance`, `category`, `counterparty`, `transfer_pair`, in that order. `trans_date` is `YYYY-MM-DD HH:MM:SS` (a bank with dates only gives `00:00:00`). Amounts are JSON numbers: a whole naira as an integer, otherwise with two decimals. Rows are in books profile account order, then balance-chain order. UTF-8, LF, `indent=1`, `ensure_ascii=False`, as `books.py`.

### 1.5 Several accounts and banks

- Any number of accounts, any of the four bank formats, several accounts in one bank folder (grouped by the account number inside each file where the profile has `account_key`; otherwise one file is one statement, and two files for one account stop I3).
- Own-account transfers pair only when both rows carry the same date-time to the second (`find_internal_transfers`, and `books.py` stop B5). A bank with dates only (Stanbic) can never pair with a bank that has times (Moniepoint): such a transfer stops I8 (variant V1). **Choice C3-6:** keep this stop in B9 and decide the cross-bank form with real data later (B11 uses Moniepoint accounts only, which carry times), or add in B9 a same-date pairing for date-only banks with a transfer clearing account in `books.py` (a change to the B2 core and its hand files).
- A bank without `beneficiary` and `source` (GTBank, Stanbic, Access) can only be matched on `remarks`. A register rule on `source` does not settle such a row; it stays `uncategorized` (row `BK3-20240212-01` below).

### 1.6 Stops

Same form and exits as `books.py`: on a stop, stdout is the stop block and the exit is 3; an input or usage error is one stderr line and exit 1; success exit 0. Stops are checked in this order; the first one found is printed.

```
Stop: <code>
Reason: <reason>
Row or input: <ref>
Detail: <detail>
```

| Code | Reason | Row or input |
|---|---|---|
| (B1, B9, B10) | the books profile stops, raised by `books_profile` as they are | as `books.py` |
| I1 | the client file has no Categorise register, the register has no `own_accounts` or `transfer_pattern`, an `own_accounts` item lacks `number`, `name_fragment` or `code`, or two items share a number or a code | `register` or `own_accounts item <n>` |
| I2 | a raw sub-folder is not a known bank profile, or holds no file of that bank's type | `raw/<folder>` |
| I3 | a statement's account is not in `own_accounts`, an `own_accounts` code is not a books profile account, a books profile account has no statement, or two statements map to one account | `raw/<folder> file <n>` or `<code>` |
| I4 | the bank profile flagged a row or a file: a status other than COMPLETED, a negative amount, a broken balance chain, or a gap between date-chunked files | `<code> <flag> (<count>)` |
| I5 | a currency other than NGN, an amount that is not a whole number of kobo, or a date-time that does not read | `<code>` or a row id |
| I6 | an ingest check failed | `<code> check <check name>` |
| I7 | the first statement's opening balance differs from the account's `opening_balance` in the books profile | `<code>: statement <x>, profile <y>` |
| I8 | an own-account transfer candidate is not confirmed, or one row is in two pairs | a row id |
| I9 | the register's rules cannot be applied (the `ValueError` of `books_categorize`, or a rule field the rows do not have) | the rule name |

Input errors (exit 1, stderr): a file or folder that does not exist; `--out` inside the plugin folder; `--out` a folder; the client file not UTF-8.

## 2. Fixture K91: client file

`evals/books/inputs/K91-raw/K91-client.local.md`, two blocks.

Categorise register:

```json
{
  "rules": [
    {"name": "customer_CUS1", "field": "source", "pattern": "CUST ONE SYNTH", "assign": "customer_income", "counterparty": "CUS1"},
    {"name": "supplier_SUP1", "field": "beneficiary", "pattern": "SUPPLY ONE SYNTH", "assign": "purchases", "counterparty": "SUP1"},
    {"name": "drawings_P1", "field": "beneficiary", "pattern": "PARTNER ONE SYNTH", "assign": "drawings", "counterparty": "P1"},
    {"name": "family_FAM1", "field": "remarks", "pattern": "FAMILY ONE SYNTH", "assign": "family", "counterparty": "FAM1"}
  ],
  "category_priority": ["refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense",
                        "customer_CUS1", "supplier_SUP1", "drawings_P1", "family_FAM1"],
  "own_accounts": [
    {"number": "SYNTH-MP-0001", "name_fragment": "HERON MAIN", "code": "BK1"},
    {"number": "SYNTH-MP-0002", "name_fragment": "HERON WALLET", "code": "BK2"},
    {"number": "SYNTH-ST-0003", "name_fragment": "HERON STANBIC", "code": "BK3"}
  ],
  "transfer_pattern": "own transfer"
}
```

Books profile (every item `"supplied_by": "synthetic", "date": "2026-12-01"`, left out below for space; the fixture carries them):

- `entity` partnership; `year_end` 12-31; `commencement_date` 2024-01-01; `periods` one, 2024-01-01 to 2024-12-31.
- `accounts`: BK1 ledger 1010 "Moniepoint main (synthetic)"; BK2 ledger 1020 "Moniepoint wallet (synthetic)"; BK3 ledger 1030 "Stanbic current (synthetic)"; each opened 2024-01-01, `opening_balance` 0.
- `partners`: P1 1/2 and P2 1/2, from 2024-01-01, `to` null.
- `counterparties`: CUS1 customer; SUP1 supplier; FAM1 family, `drawings_partner` P1.
- `loans`, `assets`, `adjustments`: empty.

## 3. Fixture K91: raw statements

Covers two of the four bank formats: Moniepoint (xlsx, read by python-calamine; two accounts, one of them in two date-chunked files; tied timestamps; a `_RVSL` reversal; an own-account transfer with times) and Stanbic IBTC (xlsx, openpyxl; dates only, no reference, beneficiary or source columns). GTBank and Access Bank (PDF, pdfplumber) are not covered: a PDF written by a script would test the PDF writer's table layout, not the bank's. Their bank profiles were confirmed on real exports in Step 4 and the bridge calls them through the same `load_dir`.

The files are written in phase 2 by a generator from these tables, and a test reads them back through the bank profiles and compares every cell to these tables (xlsx bytes carry a creation time, so the fixture is pinned by these tables and this file's hash, not by the xlsx hashes).

### 3.1 `moniepoint/K91-BK1-2024-01.xlsx`

Summary: Account Name `HERON WEAVES SYNTH`, Account Number `SYNTH-MP-0001`, Currency NGN, Date `01/01/2024 - 31/01/2024`, Opening Balance 0, Closing Balance 64,989.25, Total Debit 63,010.75, Total Credit 128,000.00. Every status COMPLETED, every charge 0. Rows in file order (r3 before r2 on purpose, so the chain reorder is used):

| # | Date | Type | Ref | Debit | Credit | Before | After | Beneficiary | Source | Narration |
|---|---|---|---|---|---|---|---|---|---|---|
| r1 | 2024-01-03 09:15:00 | TRANSFER | HW-0001 | 0 | 120,000.00 | 0.00 | 120,000.00 | | CUST ONE SYNTH | Payment for order (synthetic) |
| r3 | 2024-01-10 14:00:00 | CHARGE | HW-0003 | 10.75 | 0 | 90,000.00 | 89,989.25 | | | Value added tax on transfer fee |
| r2 | 2024-01-10 14:00:00 | TRANSFER | HW-0002 | 30,000.00 | 0 | 120,000.00 | 90,000.00 | SUPPLY ONE SYNTH | | Yarn purchase (synthetic) |
| r4 | 2024-01-15 11:00:00 | TRANSFER | HW-0004 | 25,000.00 | 0 | 89,989.25 | 64,989.25 | SYNTH-MP-0002 | | Own transfer to HERON WALLET (synthetic) |
| r5 | 2024-01-20 16:30:00 | POS | HW-0005 | 8,000.00 | 0 | 64,989.25 | 56,989.25 | | | POS purchase at SYNTH STORE |
| r6 | 2024-01-20 16:45:00 | REVERSAL | HW-0005_RVSL | 0 | 8,000.00 | 56,989.25 | 64,989.25 | | | Reversal POS purchase |

Check: 0 + 128,000.00 - 63,010.75 = 64,989.25.

### 3.2 `moniepoint/K91-BK1-2024-02.xlsx`

Summary as 3.1 except Date `01/02/2024 - 29/02/2024`, Opening Balance 64,989.25, Closing Balance 89,939.25, Total Debit 30,050.00, Total Credit 55,000.00.

| # | Date | Type | Ref | Debit | Credit | Before | After | Beneficiary | Source | Narration |
|---|---|---|---|---|---|---|---|---|---|---|
| r7 | 2024-02-02 10:00:00 | TRANSFER | HW-0006 | 0 | 15,000.00 | 64,989.25 | 79,989.25 | | FAMILY ONE SYNTH | From FAMILY ONE SYNTH (synthetic) |
| r8 | 2024-02-09 12:00:00 | TRANSFER | HW-0007 | 10,000.00 | 0 | 79,989.25 | 69,989.25 | FAMILY ONE SYNTH | | To FAMILY ONE SYNTH (synthetic) |
| r9 | 2024-02-14 09:00:00 | TRANSFER | HW-0008 | 0 | 40,000.00 | 69,989.25 | 109,989.25 | | UNKNOWN SYNTH | Transfer (synthetic) |
| r10 | 2024-02-20 15:00:00 | TRANSFER | HW-0009 | 20,000.00 | 0 | 109,989.25 | 89,989.25 | PARTNER ONE SYNTH | | To PARTNER ONE SYNTH (synthetic) |
| r11 | 2024-02-29 23:00:00 | CHARGE | HW-0010 | 50.00 | 0 | 89,989.25 | 89,939.25 | | | SMS alert charge |

Check: 64,989.25 + 55,000.00 - 30,050.00 = 89,939.25. Chunk boundary: 3.1 closing 64,989.25 = 3.2 opening.

### 3.3 `moniepoint/K91-BK2-2024-01.xlsx`

Summary: Account Name `HERON WEAVES SYNTH`, Account Number `SYNTH-MP-0002`, Currency NGN, Date `01/01/2024 - 31/01/2024`, Opening Balance 0, Closing Balance 18,500.00, Total Debit 6,500.00, Total Credit 25,000.00.

| # | Date | Type | Ref | Debit | Credit | Before | After | Beneficiary | Source | Narration |
|---|---|---|---|---|---|---|---|---|---|---|
| w1 | 2024-01-15 11:00:00 | TRANSFER | HW-1001 | 0 | 25,000.00 | 0.00 | 25,000.00 | | SYNTH-MP-0001 | Own transfer from HERON MAIN (synthetic) |
| w2 | 2024-01-25 13:00:00 | TRANSFER | HW-1002 | 6,500.00 | 0 | 25,000.00 | 18,500.00 | SUPPLY ONE SYNTH | | Dye purchase (synthetic) |

### 3.4 `stanbic/K91-BK3-2024-02.xlsx`

Row 1, one cell: `Account Number : SYNTH-ST-0003 Opening Balance : 0.00 Closing Balance : 7,450.00 01-Feb-2024 to 29-Feb-2024`. Row 2: `S/N, POSTING DATE, VALUE DATE, DESCRIPTION, DEBIT, CREDIT, BALANCE`.

| S/N | Posting date | Value date | Description | Debit | Credit | Balance |
|---|---|---|---|---|---|---|
| 1 | 2024-02-12 | 2024-02-12 | TRF FROM CUST ONE SYNTH | | 7,500.00 | 7,500.00 |
| 2 | 2024-02-29 | 2024-02-29 | SMS alert charge | 50.00 | | 7,450.00 |

## 4. Expected run on the base fixture

Exit 0. stdout, exactly (the last line names the `--out` path as given):

```
Books input from bank statements for the books script: categories from the client's register only; no row edited.
Accounts: 3. Rows: 15.
BK1: 11 rows, 2 files, checks passed 7 of 7, chain ties 0
BK2: 2 rows, 1 file, checks passed 7 of 7, chain ties 0
BK3: 2 rows, 1 file, checks passed 6 of 6, chain ties 0
Reversal pairs netted: 1 (2 rows)
Own-account transfer pairs: 1 (2 rows)
Categories: bank_fee 3, customer_income 1, drawings 1, funds_held_in 1, funds_held_out 1, own_account_transfer 2, purchases 2, reversed_no_effect 2, uncategorized 2
Unsettled rows (uncategorized): 2
Wrote <out>
```

Categories are listed in name order. Stanbic has 6 checks (no independent recount, #11).

## 5. Expected books input

`client_code` "K91", `client_name` "Heron Weaves (synthetic)". Rows, in this order; `reference`, `beneficiary` and `source` are empty text where blank; amounts as in 1.4.

| id | account | trans_date | reference | remarks | beneficiary | source | debit | credit | balance | category | counterparty | transfer_pair |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BK1-20240103-01 | BK1 | 2024-01-03 09:15:00 | HW-0001 | Payment for order (synthetic) | | CUST ONE SYNTH | 0 | 120000 | 120000 | customer_income | CUS1 | null |
| BK1-20240110-01 | BK1 | 2024-01-10 14:00:00 | HW-0002 | Yarn purchase (synthetic) | SUPPLY ONE SYNTH | | 30000 | 0 | 90000 | purchases | SUP1 | null |
| BK1-20240110-02 | BK1 | 2024-01-10 14:00:00 | HW-0003 | Value added tax on transfer fee | | | 10.75 | 0 | 89989.25 | bank_fee | null | null |
| BK1-20240115-01 | BK1 | 2024-01-15 11:00:00 | HW-0004 | Own transfer to HERON WALLET (synthetic) | SYNTH-MP-0002 | | 25000 | 0 | 64989.25 | own_account_transfer | null | T1 |
| BK1-20240120-01 | BK1 | 2024-01-20 16:30:00 | HW-0005 | POS purchase at SYNTH STORE | | | 8000 | 0 | 56989.25 | reversed_no_effect | null | null |
| BK1-20240120-02 | BK1 | 2024-01-20 16:45:00 | HW-0005_RVSL | Reversal POS purchase | | | 0 | 8000 | 64989.25 | reversed_no_effect | null | null |
| BK1-20240202-01 | BK1 | 2024-02-02 10:00:00 | HW-0006 | From FAMILY ONE SYNTH (synthetic) | | FAMILY ONE SYNTH | 0 | 15000 | 79989.25 | funds_held_in | FAM1 | null |
| BK1-20240209-01 | BK1 | 2024-02-09 12:00:00 | HW-0007 | To FAMILY ONE SYNTH (synthetic) | FAMILY ONE SYNTH | | 10000 | 0 | 69989.25 | funds_held_out | FAM1 | null |
| BK1-20240214-01 | BK1 | 2024-02-14 09:00:00 | HW-0008 | Transfer (synthetic) | | UNKNOWN SYNTH | 0 | 40000 | 109989.25 | uncategorized | null | null |
| BK1-20240220-01 | BK1 | 2024-02-20 15:00:00 | HW-0009 | To PARTNER ONE SYNTH (synthetic) | PARTNER ONE SYNTH | | 20000 | 0 | 89989.25 | drawings | P1 | null |
| BK1-20240229-01 | BK1 | 2024-02-29 23:00:00 | HW-0010 | SMS alert charge | | | 50 | 0 | 89939.25 | bank_fee | null | null |
| BK2-20240115-01 | BK2 | 2024-01-15 11:00:00 | HW-1001 | Own transfer from HERON MAIN (synthetic) | | SYNTH-MP-0001 | 0 | 25000 | 25000 | own_account_transfer | null | T1 |
| BK2-20240125-01 | BK2 | 2024-01-25 13:00:00 | HW-1002 | Dye purchase (synthetic) | SUPPLY ONE SYNTH | | 6500 | 0 | 18500 | purchases | SUP1 | null |
| BK3-20240212-01 | BK3 | 2024-02-12 00:00:00 | | TRF FROM CUST ONE SYNTH | | | 0 | 7500 | 7500 | uncategorized | null | null |
| BK3-20240229-01 | BK3 | 2024-02-29 00:00:00 | | SMS alert charge | | | 50 | 0 | 7450 | bank_fee | null | null |

Why each category (rules in `categorize.py` and the register above):
- BK1-20240110-02, BK1-20240229-01, BK3-20240229-01: the default `bank_fee` rule ("value added tax", "sms alert charge"), no counterparty.
- BK1-20240120-01 and -02: the default `pos_purchase_expense` rule matches both ("POS purchase"), then the confirmed reversal pair overrides to `reversed_no_effect` with no counterparty.
- BK1-20240115-01 and BK2-20240115-01: check #5 confirms the pair (same date-time, same amount, BK1's row names BK2's number, BK2's row names BK1's number, "Own transfer" matches `transfer_pattern`), pair id T1.
- BK1-20240202-01: family rule on a credit, `funds_held_in`; BK1-20240209-01: a debit while 15,000.00 is held for FAM1, `funds_held_out`.
- BK1-20240214-01: no rule; unsettled, so `books.py` posts it to suspense 2300.
- BK3-20240212-01: the customer rule reads `source`, which Stanbic does not have; the narration names the customer, but no rule reads it, so it stays unsettled (1.5).

Expected downstream (checked in phase 2, not computed here): `books.py "<out>" --profile "K91-client.local.md"` exits 0 and its `tie_out` has 36 lines (3 accounts, 12 month ends each), ledger equal to statement on every line; the statement of accounts for 2024 stops A1 (suspense 47,500.00 is not nil).

## 6. Expected stops (one change to the base fixture each)

| Variant | Change | Exit | Stop | Row or input | Detail |
|---|---|---|---|---|---|
| V1 | BK2 gains `2024-02-05 08:30:00` debit 18,000.00, beneficiary `SYNTH-ST-0003`, "Own transfer to HERON STANBIC (synthetic)" (after 500.00; summary closing 500.00, total debit 24,500.00, date range to 29/02/2024); BK3 gains first row `2024-02-05` credit 18,000.00 "Own transfer from HERON WALLET (synthetic)" (balances 18,000.00, 25,500.00, 25,450.00; closing 25,450.00) | 3 | I8 | BK2-20240205-01 | no counterpart with the same date-time and amount |
| V2 | 3.2 Opening Balance 64,989.00 | 3 | I4 | BK1 chunk gap (1) | the closing balance of one file is not the opening balance of the next |
| V3 | r11 Transaction Status FAILED | 3 | I4 | BK1 status not COMPLETED (1) | a row's status is not COMPLETED |
| V4 | r6 Ref HW-0099_RVSL | 3 | I6 | BK1 check reversal_netting | the check did not pass |
| V5 | w2 Ref HW-1001 | 3 | I6 | BK2 check duplicate_detection | the check did not pass |
| V6 | register `own_accounts` without the BK3 item | 3 | I3 | raw/stanbic file 1 | the statement's account is not in own_accounts |
| V7 | no `stanbic` folder | 3 | I3 | BK3 | the books profile account has no statement |
| V8 | 3.3 Currency USD | 3 | I5 | BK2 | currency USD, not NGN |
| V9 | `family_FAM1` without `counterparty` | 3 | I9 | family_FAM1 | Family rule 'family_FAM1' has no counterparty |
| V10 | `--out` inside the plugin folder | 1 | (stderr) | | `input error: --out is inside the plugin folder` |
| V11 | books profile BK1 `opening_balance` 1000 | 3 | I7 | BK1: statement 0.00, profile 1,000.00 | the first statement's opening balance differs from the books profile |
| V12 | an extra sub-folder `raw/opay` with one xlsx | 3 | I2 | raw/opay | no bank profile 'opay' |

Each stop prints no narration, name or account number. Stop order is as in 1.6: V12 with V6 together prints I2.
