# Hand expectations: books.py stops (Step 5.5, job B2)

Written by hand by Claude on 2026-11-05, before `scripts/books.py` exists. No script has run. Every case is one invented change to the K95 fixture (`evals/books/inputs/K95-books-partnership.json` 55c298ff), made in memory by the test, never written to disk. The K95 fixture and `evals/books/hand/books-expected.md` (2f76becf) are not changed. Expected values below come from `books-expected.md` section 5 (order, code, final wording, ref) and section 1.2 (profile keys).

## 1. What B2 covers

`books.py` core, for a partnership: rows and profile in; adjustments, journal (row entries and closing entries C1 to C3), ledgers, trial balance before closing, period roll-forward, month-end tie-out, flags F1 to F5, stops B1 to B11. The expected K95 figures are those of `books-expected.md` sections 7, 8, 10, 11, 13 and 17; nothing is re-derived here. Cash book, customer and supplier ledgers, profit and loss, statement of financial position, cash flow and the hand-off are B3. The partner allocation report and the one-kobo display line are B4; B2 posts C2 with the exact shares, because the roll-forward needs the closing current accounts.

## 2. Stop output (set here)

A stop writes to stdout, exits 3 and writes no books output:

```
<status line, books-expected.md section 0>
Stop: <code>
Reason: <final wording, books-expected.md section 5, printed without markdown backticks>
Row or input: <ref>
Detail: <which check failed, from the table below>
```

The Reason line is always the final wording of the code. The Detail line names the alternative that failed. It gives no amount, except for B3, whose ref is set by `books-expected.md` section 5.

## 3. Not stops: exit 1 (error), set here

| Case | Message starts |
|---|---|
| a row lacks a key of section 1.1, has an extra key, or a field of the wrong type | `input error:` |
| entity company or individual (books built in B6 and B7) | `input error: entity` |
| an account has a non-zero `opening_balance`: no contra account is set in the hand file (question for Anthony) | `input error: opening balance` |
| `books_profile` in the input and `--profile` given | `usage error:` |

## 4. Stop cases (one change to K95 each)

Ref and Detail are exact strings. Codes and Reason lines follow section 5 of `books-expected.md`.

| Case | Change | Code | Row or input | Detail |
|---|---|---|---|---|
| S01 | `books_profile` removed, no `--profile` | B1 | `books_profile` | `books profile missing` |
| S02 | `loans[1]` gains `"rate": "10%"` | B1 | `books_profile.loans[1].rate` | `a key the script does not know: 'rate'` |
| S03 | `accounts[2].supplied_by` removed | B1 | `books_profile.accounts[2].supplied_by` | `missing key 'supplied_by'` |
| S04 | `entity.value` `trust` | B9 | `books_profile.entity` | `entity type is not partnership, company or individual` |
| S05 | `assets[1].cost` 180000.005 | B10 | `books_profile.assets[1].cost` | `an amount is not a whole number of kobo` |
| S06 | K95-005 `debit` 40000.001 | B10 | `K95-005.debit` | `an amount is not a whole number of kobo` |
| S07 | K95-020 `credit` -3200 | B10 | `K95-020.credit` | `an amount is negative` |
| S08 | K95-055 `balance` -5249.75 | B10 | `K95-055.balance` | `an amount is negative` |
| S09 | K95-004 `credit` 50 (debit stays 50) | B10 | `K95-004.debit and credit` | `a row has both or neither of debit and credit` |
| S10 | K95-004 `debit` 0 (credit stays 0) | B10 | `K95-004.debit and credit` | `a row has both or neither of debit and credit` |
| S11 | K95-052 `id` K95-051 (second use in input order) | B10 | `K95-051` | `a row id is used twice` |
| S12 | K95-052 `account` BK3 | B2 | `K95-052` | `account 'BK3' is not in books_profile.accounts` |
| S13 | `year_end.value` `06-30` | B6 | `books_profile.year_end` | `the year end is not 12-31` |
| S14 | `periods[1].start` 2023-06-01 | B6 | `books_profile.periods[1]` | `the first period does not start on the commencement date` |
| S15 | `periods[5].end` 2027-06-30 | B6 | `books_profile.periods[5]` | `a period does not end on the year end` |
| S16 | `commencement_date` and `periods[1].start` 2022-12-31 | B6 | `books_profile.periods[1]` | `a period is longer than 12 months` |
| S17 | `periods[2].start` 2025-01-01 | B6 | `books_profile.periods[2]` | `a period ends before it starts` |
| S18 | `periods[3].start` 2025-01-02 | B6 | `books_profile.periods[3]` | `two periods leave a gap` |
| S19 | `periods[3]` 2024-06-01 to 2024-12-31 | B6 | `books_profile.periods[3]` | `two periods overlap` |
| S20 | `periods[5]` removed | B6 | `K95-401` | `a row falls outside every period` |
| S21 | `partners[2].share` 1/3 | B8 | `books_profile.partners 2023-05-31` | `the shares in force do not sum to 1` |
| S22 | `partners[3].from` 2026-12-01 | B8 | `books_profile.partners 2026-12-01` | `one partner has overlapping dates` |
| S23 | `partners[1].to` and `partners[2].to` 2026-06-30 | B8 | `books_profile.partners 2026-07-01` | `the dates leave a gap` |
| S24 | `partners[1].to` and `partners[2].to` 2026-06-30; `partners[3].from` and `partners[4].from` 2026-07-01 | B8 | `books_profile.partners 2026-07-01` | `a share changes on a day that is not a period start` |
| S25 | K95-055 `category` office_supplies | B4 | `K95-055` | `category 'office_supplies' has no account` |
| S26 | K95-010 `category` funds_held_out (a credit row) | B4 | `K95-010` | `category 'funds_held_out' has no account for a credit row` |
| S27 | K95-003 `counterparty` CUS9 | B4 | `K95-003` | `counterparty 'CUS9' is not in books_profile.counterparties or partners` |
| S28 | K95-003 `counterparty` SUP1 | B4 | `K95-003` | `counterparty 'SUP1' has role supplier; category 'customer_income' needs customer` |
| S29 | K95-016 `counterparty` null | B4 | `K95-016` | `category 'drawings' needs a counterparty` |
| S30 | K95-016 `counterparty` CUS1 | B4 | `K95-016` | `category 'drawings' needs a partner code` |
| S31 | K95-009 `counterparty` CUS1 | B4 | `K95-009` | `category 'own_account_transfer' takes no counterparty` |
| S32 | `assets[1].row_id` K95-099 | B4 | `K95-002` | `no asset entry has this row_id` |
| S33 | `assets[1].cost` 175000 | B4 | `K95-002` | `amount differs from the asset cost` |
| S34 | `adjustments[1].row_id` K95-999 | B4 | `K95-999` | `an adjustment names a row that does not exist` |
| S35 | `adjustments` gains a second item for K95-107 | B4 | `K95-107` | `a row has more than one adjustment` |
| S36 | FAM2 `drawings_partner` P9 (E6) | B4 | `K95-108` | `drawings_partner 'P9' of 'FAM2' is not a partner` |
| S37 | FAM1 `drawings_partner` P9 (E6) | B4 | `K95-010` | `drawings_partner 'P9' of 'FAM1' is not a partner` |
| S38 | `loans[1].lender` LND2 | B7 | `K95-001` | `no loan for lender 'LND1' in books_profile.loans` |
| S39 | `loans` gains L2 (lender LND1, ledger 2102, principal 250000, received_on 2023-05-31, no repayments) | B7 | `K95-001` | `more than one loan for lender 'LND1' matches this row` |
| S40 | `loans[1].principal` 200000 | B7 | `K95-001` | `loan received differs from the schedule principal` |
| S41 | `loans[1].repayments[1].interest` 45001 | B7 | `K95-011` | `repayment interest is above the repayment` |
| S42 | K95-106 `debit` 250000 | B7 | `K95-106` | `principal repaid is above the balance owed` |
| S43 | K95-009 `transfer_pair` null | B5 | `K95-009` | `own-account transfer row has no pair id` |
| S44 | K95-051 `category` uncategorized, `transfer_pair` null | B5 | `K95-009` | `pair 'T1' has 1 row(s), not 2` |
| S45 | K95-112 `transfer_pair` T1 | B5 | `K95-009` | `pair 'T1' has 3 row(s), not 2` |
| S46 | K95-051 `category` uncategorized (pair id stays T1) | B5 | `K95-009` | `pair 'T1' has a row that is not an own-account transfer` |
| S47 | K95-051 `account` BK1 | B5 | `K95-009` | `pair 'T1' is on one account` |
| S48 | K95-051 `debit` 20000, `credit` 0 | B5 | `K95-009` | `pair 'T1' rows are on the same side` |
| S49 | K95-051 `credit` 20001 | B5 | `K95-009` | `pair 'T1' amounts differ` |
| S50 | K95-051 `trans_date` 2023-07-10 12:01:00 | B5 | `K95-009` | `pair 'T1' date-times differ` |
| S51 | K95-013 `balance` 62407.50 (`books-expected.md` section 17) | B3 | `BK1 2023-09-30: ledger 62,407.51, statement 62,407.50` | `ledger balance differs from the statement balance` |
| S52 | S51 and K95-052 `balance` 17500.01 | B3 | `BK2 2023-07-31: ledger 17,500.00, statement 17,500.01` | `ledger balance differs from the statement balance` |
| S53 | unit level: the balance check is given a period 2023 trial balance of Dr 100.00 and Cr 99.99 (cannot arise from rows, by construction) | B11 | `2023` | `the trial balance before closing does not balance` |
| S54 | unit level: the balance check is given a period 2023 statement of financial position with assets 100.00, liabilities and equity 99.99 | B11 | `2023` | `the statement of financial position does not balance` |

## 5. Order cases (two faults; the first stop in section 5 order wins)

| Case | Changes | Code | Row or input |
|---|---|---|---|
| O1 | S02 and S04 | B1 | `books_profile.loans[1].rate` |
| O2 | S06 and S12 | B10 | `K95-005.debit` |
| O3 | S12 and S27 | B2 | `K95-052` |
| O4 | S27 and S38 (B7's row K95-001 is earlier in the input than B4's K95-003) | B4 | `K95-003` |
| O5 | S49 (also breaks BK2's month-end balance) | B5 | `K95-009` |

## 6. Order inside one code (set here)

- B10: rows in input order; in a row, `debit`, `credit`, `balance`, then both or neither, then the id. Profile amounts (in `books_profile.py`) come before rows.
- B2, B4: rows in input order. Adjustments are checked first (S34, S35), then rows.
- B6: year end; then each period in list order (end on the year end, start not after end, longer than 12 months, start on the commencement date for the first, gap or overlap with the one before); then rows in input order.
- B8: the earliest failing date wins; on the same date: overlap, gap, sum, change.
- B7: rows in posting order (date-time, then row id).
- B5: rows in input order, over own-account transfer rows and rows with a pair id; each pair is checked: count, a row that is not a transfer, accounts, sides, amounts, date-times.
- B3: month ends in date order, then accounts in profile order.

## 7. Choices set here, for Anthony's review

1. The Detail line (section 2): the hand file's final wording lists alternatives, so the Reason line alone cannot say which one failed.
2. Counterparty on categories marked "none" in `books-expected.md` section 3 (`own_account_transfer`, `reversed_no_effect`, `uncategorized`, `capital_investment_keyword`, `family_named_counterparty`, `personal_household_narration`, `building_project_expense`): must be null, else B4 (S31). "none needed" (`bank_fee`) and "optional" with no role (`refund_unmatched`, `wages`) take null or any known code.
3. `drawings_partner` (E6) is checked on every row with a family counterparty, including `funds_held_in` (S37).
4. More than one loan for a lender: a receipt is matched on `received_on`, a repayment on its listing in `repayments`; anything else ambiguous stops B7 (S39). With one loan for the lender, that loan is used.
5. A second adjustment for the same row stops B4 (S35).
6. A non-zero `opening_balance` is an input error (exit 1) until Anthony rules on its contra account. K95 has none; B11 may.
7. Statement balance at a month end: the last row of that account by date-time, ties in input (statement) order.
