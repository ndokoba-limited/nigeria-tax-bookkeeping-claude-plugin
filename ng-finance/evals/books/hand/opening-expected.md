# Hand calculation: opening position (Step 5.5, job B2b, phase 1)

Calculated by hand by Claude on 2026-11-05. No script has been written for it and none has run. Synthetic data only: an invented partnership, Savanna Clayworks (synthetic), client code K92, with invented codes and invented amounts. Nothing here comes from the B11 acceptance case, and nothing from that case may be added to this file.

Rules come from Anthony's B2b rulings of 2026-11-05, (a) to (f). Where the rulings leave a choice, the choice is written here and marked **set here**. Section 9 lists every choice that needs Anthony's ruling. This file replaces choice 6 of `stops-expected.md` section 7 (a non-zero `opening_balance` was an input error). It does not change the K95 fixture (55c298ff), `books-expected.md` (2f76becf) or the K95 output (382bb616) (section 8).

Conventions as in `books-expected.md`: amounts are exact and printed to the kobo; Dr is debit and Cr is credit; in flag text, a credit balance prints positive and a debit balance prints with a leading minus (as F3 and F5 do now).

## 1. Profile changes

### 1.1 New key `opening_debts` (optional; set here)

A list. Each item is one debt owed at the start of the books, on the commencement date.

| Key | Shape | Rule |
|---|---|---|
| `id` | text | unique in `opening_debts`, for example `OD1` |
| `counterparty` | text | a code in `counterparties` with role `lender` or `supplier` |
| `opening_basis` | `confirmed` or `estimate` | |
| `amount` | number in naira, or null | amount owed on the commencement date. Required when `confirmed`. Must be null when `estimate` |
| `owner_estimate` | number in naira | required when `estimate`. Allowed when `confirmed`, to keep the owner's earlier figure as history |
| `ledger` | text, a 21xx code | lender only, required for a lender (also when the item is an estimate, so it is ready when confirmed) |
| `repayments` | list of `{row_id, interest}`, as in `loans` | lender only, required for a lender (may be empty) |
| `supplied_by`, `date` | as on every item | |

The key is optional. A profile without it has no opening debts. That keeps the K95 profile valid, unchanged.

### 1.2 Changed rule on `accounts[].opening_balance`

A non-zero, non-negative opening balance is now allowed: the input-error rule in `check_supported` is removed. A negative opening balance still stops B10 at the loader (`04-open-items.md` E4).

## 2. Opening entry rules

1. **The run has an opening position** when the profile has at least one `opening_debts` item, or at least one account with a non-zero `opening_balance`. Without an opening position, nothing in this file applies: no opening entry, no new trial balance lines, no creditor table, no F6 or F8.
2. **Opening entry `O<yy>-1`**, dated the commencement date and listed first in the first period's journal. Its lines are:
   - Dr each bank ledger opened on the commencement date with a non-zero `opening_balance`;
   - Cr each confirmed lender debt to its `ledger`;
   - Cr each confirmed supplier debt to `2500:<code>`;
   - the balancing line to `3160` "Opening balance, not yet attributed". It is Cr when the bank balances exceed the debts and Dr when the debts exceed them.
   It is never income and never suspense. An estimate is not posted.
3. **An account opened after the commencement date** with a non-zero `opening_balance` gets its own entry, `O<yy>-2` and so on, dated its `opened` date: Dr bank, Cr 3160. It is listed after `O<yy>-1` in its period's journal. **(set here)**
4. **New accounts (set here):**

   | Code | Account | Type |
   |---|---|---|
   | 21xx | the lender's opening-debt ledger, from `opening_debts[].ledger` (named `Opening debt <id> (<code>)`) | Liability |
   | 2500 | Opening creditors, with a sub-ledger per supplier (`2500:SUP1`) | Liability |
   | 2600 | Repaid, opening balance not supplied, with a sub-ledger per estimate creditor (`2600:CHR1`); a debit balance | Liability (contra) |
   | 3160 | Opening balance, not yet attributed (not shared, not closed) | Equity |

   With an opening position, the trial balance lists 2500 and 2600 (each summed over its sub-ledgers, as 2200 is) after 2400, and 3160 after 3150. The opening-debt ledgers follow the loan ledgers, in `opening_debts` order.
5. **Repayment to a lender** (`loan_repayment`). The lender's candidates are its `loans` and its `opening_debts` together, and the B2 matching rules apply to that pool (one candidate, or the row listed in exactly one `repayments`). Interest is the listed `interest` (to 6800). An unlisted row gets no split and raises F1, whose text names the item id (`loan OD3`).
   - **Confirmed debt:** the principal reduces the debt's ledger. Principal above the balance owed stops B7.
   - **Estimate:** the principal goes to `2600:<code>`. There is no balance check, because the balance is unknown. F8 is raised.

   Repayments are never expenses. A `loan_received` row still matches only `loans`.
6. **Payment to a supplier with a confirmed opening debt.** The categories are `purchases`, `rent`, `transport`, `utilities`, `professional_fees`, `other_expense` and `pos_purchase_expense` (not `fixed_asset_purchase`) **(set here)**. The payment first clears `2500:<code>` up to its balance. Any excess goes to the account of the row's category (5000 for `purchases`). F7 is raised when one row both clears part of the debt and has an excess. Once the debt is nil, later payments post as normal with no flag.
7. **Period end.** 3160 and 2600 are not closed, are not shared and carry forward. F6 is raised in every period while 3160 is not nil. F8 is raised in every period, once for each estimate item.
8. **Tie-out (B3).** The bank ledger balance becomes the sum of the postings to date, with the opening entry included. The `opening_balance +` term in the B2 formula is dropped, or the balance would be counted twice. The statement balance rule is unchanged. For K95 the result is the same (every opening balance is nil).

## 3. Flags (new and changed)

| Code | Flag | When |
|---|---|---|
| F1 | unchanged; for an opening debt it names the item id: `Interest split not supplied: loan <id>, row <row_id>, whole amount <amount> treated as principal` | row |
| F6 | `Opening balance not yet attributed: <3160 balance>, for the accountant` | every period end while 3160 is not nil |
| F7 | `Supplier payment above the opening balance owed: row <row_id>, <excess> posted to <account>` **(set here)** | row |
| F8 | `Opening amount is an estimate, to be confirmed with the creditor: <id> <code>, owner's estimate <x>, repaid to date <y> (rows <ids>)` (owner's text, with the detail added, **set here**) | every period end, per estimate item |

Order in a period **(set here)**: F4, then the row flags (F1, F2, F7) in posting order, then F3, F5, F6, then F8 in `opening_debts` order.

## 4. The K92 fixture (to be written as JSON in phase 2 exactly as below; hash logged then)

### 4.1 Profile, run A (as supplied by the owner)

- `entity` partnership; `year_end` 12-31; `commencement_date` 2024-03-01.
- Periods: 2024-03-01 to 2024-12-31 and 2025-01-01 to 2025-12-31.
- Partners: P1 1/2 and P2 1/2, from 2024-03-01, `to` null.
- Accounts:
  - BK1, ledger 1010, "Bank current account (synthetic)", opened 2024-03-01, `opening_balance` 40,000.
  - BK2, ledger 1020, "Payment app wallet (synthetic)", opened 2024-03-01, `opening_balance` 0.
- Counterparties:

  | Code | Role | Stands for |
  |---|---|---|
  | CUS1 | customer | |
  | SUP1 | supplier | supplier on credit |
  | IND1 | lender | an individual |
  | BNK1 | lender | a bank loan with interest |
  | APP1 | lender | a loan app; no interest split given |
  | CHR1 | lender | a church; amount owed known only as the owner's estimate |
  | GFT1 | gift_giver | the gifts that funded repayments |

- Loans: none. Assets: none.
- Adjustments: none.
- `supplied_by` is synthetic and `date` is 2026-11-05 on every item.
- `opening_debts`:

| id | counterparty | opening_basis | amount | owner_estimate | ledger | repayments |
|---|---|---|---|---|---|---|
| OD1 | IND1 | confirmed | 30,000 | | 2111 | K92-003 interest 0; K92-103 interest 0 |
| OD2 | BNK1 | confirmed | 100,000 | | 2112 | K92-002 interest 2,500; K92-011 interest 2,000; K92-105 interest 1,500 |
| OD3 | APP1 | confirmed | 12,000 | | 2113 | none (empty list) |
| OD4 | SUP1 | confirmed | 20,000 | | | |
| OD5 | CHR1 | estimate | null | 15,000 | 2114 | K92-006 interest 0; K92-102 interest 0 |

### 4.2 Rows

| id | account | trans_date | remarks | debit | credit | balance | category | counterparty | pair |
|---|---|---|---|---|---|---|---|---|---|
| K92-001 | BK1 | 2024-03-05 10:00:00 | Payment for pots CUS1 (synthetic) | 0 | 50,000 | 90,000 | customer_income | CUS1 | |
| K92-002 | BK1 | 2024-03-20 09:00:00 | Loan repayment BNK1 (synthetic) | 12,500 | 0 | 77,500 | loan_repayment | BNK1 | |
| K92-003 | BK1 | 2024-04-02 11:00:00 | Transfer to IND1 (synthetic) | 8,000 | 0 | 69,500 | loan_repayment | IND1 | |
| K92-004 | BK1 | 2024-04-15 14:00:00 | Clay and glaze SUP1 (synthetic) | 15,000 | 0 | 54,500 | purchases | SUP1 | |
| K92-005 | BK1 | 2024-05-10 10:00:00 | Transfer from GFT1 (synthetic) | 0 | 25,000 | 79,500 | gift_received | GFT1 | |
| K92-006 | BK1 | 2024-05-11 12:00:00 | Transfer to CHR1 (synthetic) | 5,000 | 0 | 74,500 | loan_repayment | CHR1 | |
| K92-007 | BK1 | 2024-06-03 15:00:00 | Clay SUP1 (synthetic) | 8,000 | 0 | 66,500 | purchases | SUP1 | |
| K92-008 | BK1 | 2024-06-20 12:00:00 | Transfer to own wallet (synthetic) | 10,000 | 0 | 56,500 | own_account_transfer | | T1 |
| K92-051 | BK2 | 2024-06-20 12:00:00 | Transfer from own bank account (synthetic) | 0 | 10,000 | 10,000 | own_account_transfer | | T1 |
| K92-052 | BK2 | 2024-07-01 18:00:00 | Loan app repayment APP1 (synthetic) | 4,000 | 0 | 6,000 | loan_repayment | APP1 | |
| K92-053 | BK2 | 2024-08-14 18:00:00 | Loan app repayment APP1 (synthetic) | 2,000 | 0 | 4,000 | loan_repayment | APP1 | |
| K92-009 | BK1 | 2024-09-09 16:00:00 | Cash withdrawal ATM (synthetic) | 6,000 | 0 | 50,500 | uncategorized | | |
| K92-010 | BK1 | 2024-10-10 08:00:00 | Kiln shed rent (synthetic) | 7,000 | 0 | 43,500 | rent | | |
| K92-011 | BK1 | 2024-11-05 09:00:00 | Loan repayment BNK1 (synthetic) | 12,500 | 0 | 31,000 | loan_repayment | BNK1 | |
| K92-012 | BK1 | 2024-12-31 23:00:00 | SMS alert charge | 50 | 0 | 30,950 | bank_fee | | |
| K92-101 | BK1 | 2025-02-03 10:00:00 | Payment for vases CUS1 (synthetic) | 0 | 60,000 | 90,950 | customer_income | CUS1 | |
| K92-102 | BK1 | 2025-03-20 12:00:00 | Transfer to CHR1 (synthetic) | 4,000 | 0 | 86,950 | loan_repayment | CHR1 | |
| K92-103 | BK1 | 2025-04-14 11:00:00 | Transfer to IND1 (synthetic) | 12,000 | 0 | 74,950 | loan_repayment | IND1 | |
| K92-104 | BK1 | 2025-05-05 14:00:00 | Clay SUP1 (synthetic) | 9,000 | 0 | 65,950 | purchases | SUP1 | |
| K92-151 | BK2 | 2025-06-10 18:00:00 | Loan app repayment APP1 (synthetic) | 3,000 | 0 | 1,000 | loan_repayment | APP1 | |
| K92-105 | BK1 | 2025-07-21 09:00:00 | Loan repayment BNK1 (synthetic) | 25,000 | 0 | 40,950 | loan_repayment | BNK1 | |
| K92-106 | BK1 | 2025-12-31 23:00:00 | SMS alert charge | 50 | 0 | 40,900 | bank_fee | | |

Every row has `reference` `K92-REF-<n>`, and `beneficiary` and `source` `SYNTH-...`. Balance chain: BK1 starts at the opening 40,000 and each balance is the one before, plus the credit, minus the debit. BK2 starts at 0.

### 4.3 Run B (the re-run once the accountant has confirmed figures)

Two profile changes, nothing else:
1. OD5 becomes `opening_basis` confirmed, `amount` 13,000, `owner_estimate` 15,000 (kept as history). Ledger 2114 and its repayments are unchanged.
2. Adjustment `{row_id K92-009, category loan_repayment, counterparty IND1, reason "client says the cash was paid to IND1 (synthetic)", supplied_by synthetic, date 2026-11-05}`, and OD1 `repayments` gains `{row_id K92-009, interest 0}`.

## 5. Run A (estimate)

### 5.1 Opening entry

| Entry | Date | Debit | Credit | Amount |
|---|---|---|---|---|
| O24-1 | 2024-03-01 | 1010 40,000.00; 3160 122,000.00 | 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; 2500:SUP1 20,000.00 | 162,000.00 |

Working: the debts are 30,000 + 100,000 + 12,000 + 20,000 = 162,000. The bank is 40,000. 3160 is the balancing Dr: 162,000 - 40,000 = 122,000. OD5 (estimate) is not posted.

### 5.2 Journal, period 2024

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| O24-1 | opening | as 5.1 | as 5.1 | 162,000.00 |
| J24-01 | K92-001 | 1010 | 4000 | 50,000.00 |
| J24-02 | K92-002 | 2112 10,000.00; 6800 2,500.00 | 1010 | 12,500.00 |
| J24-03 | K92-003 | 2111 | 1010 | 8,000.00 |
| J24-04 | K92-004 | 2500:SUP1 | 1010 | 15,000.00 |
| J24-05 | K92-005 | 1010 | 3150 | 25,000.00 |
| J24-06 | K92-006 | 2600:CHR1 | 1010 | 5,000.00 |
| J24-07 | K92-007 | 2500:SUP1 5,000.00; 5000 3,000.00 | 1010 | 8,000.00 |
| J24-08 | K92-008, K92-051 | 1020 | 1010 | 10,000.00 |
| J24-09 | K92-052 | 2113 | 1020 | 4,000.00 |
| J24-10 | K92-053 | 2113 | 1020 | 2,000.00 |
| J24-11 | K92-009 | 2300 | 1010 | 6,000.00 |
| J24-12 | K92-010 | 6200 | 1010 | 7,000.00 |
| J24-13 | K92-011 | 2112 10,500.00; 6800 2,000.00 | 1010 | 12,500.00 |
| J24-14 | K92-012 | 6100 | 1010 | 50.00 |
| C24-1 | close | 4000 50,000.00 | 5000 3,000.00; 6100 50.00; 6200 7,000.00; 6800 4,500.00; 3900 35,450.00 | 50,000.00 |
| C24-2 | share | 3900 35,450.00 | 3210 17,725.00; 3220 17,725.00 | 35,450.00 |
| C24-3 | drawings | none (no drawings) | | 0.00 |

Notes:
- **J24-04 and J24-07 (SUP1):** 2500:SUP1 starts at Cr 20,000. K92-004 clears 15,000, leaving 5,000. K92-007 (8,000) clears the last 5,000, and the excess of 3,000 goes to 5000 (F7).
- **J24-06 (CHR1, estimate):** the repayment goes to 2600:CHR1, not to 2114 and not to an expense.
- **J24-09 and J24-10 (APP1):** not listed in OD3's repayments, so each is all principal (F1).
- **J24-11 (K92-009):** an uncategorised debit, so it goes to suspense 2300 (F3).

### 5.3 Journal, period 2025

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J25-01 | K92-101 | 1010 | 4000 | 60,000.00 |
| J25-02 | K92-102 | 2600:CHR1 | 1010 | 4,000.00 |
| J25-03 | K92-103 | 2111 | 1010 | 12,000.00 |
| J25-04 | K92-104 | 5000 | 1010 | 9,000.00 |
| J25-05 | K92-151 | 2113 | 1020 | 3,000.00 |
| J25-06 | K92-105 | 2112 23,500.00; 6800 1,500.00 | 1010 | 25,000.00 |
| J25-07 | K92-106 | 6100 | 1010 | 50.00 |
| C25-1 | close | 4000 60,000.00 | 5000 9,000.00; 6100 50.00; 6800 1,500.00; 3900 49,450.00 | 60,000.00 |
| C25-2 | share | 3900 49,450.00 | 3210 24,725.00; 3220 24,725.00 | 49,450.00 |
| C25-3 | drawings | none (no drawings) | | 0.00 |

J25-04 is a purchase as normal, with no F7, because 2500:SUP1 is already nil.

### 5.4 Trial balance (before closing entries)

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1010 BK1 | 30,950.00 | | 40,900.00 | |
| 1020 BK2 | 4,000.00 | | 1,000.00 | |
| 1500 Fixed assets | 0.00 | | 0.00 | |
| 2111 Opening debt OD1 (IND1) | | 22,000.00 | | 10,000.00 |
| 2112 Opening debt OD2 (BNK1) | | 79,500.00 | | 56,000.00 |
| 2113 Opening debt OD3 (APP1) | | 6,000.00 | | 3,000.00 |
| 2114 Opening debt OD5 (CHR1) | | 0.00 | | 0.00 |
| 2200 Funds held | | 0.00 | | 0.00 |
| 2300 Suspense | 6,000.00 | | 6,000.00 | |
| 2400 Reversals clearing | | 0.00 | | 0.00 |
| 2500 Opening creditors | | 0.00 | | 0.00 |
| 2600 Repaid, opening balance not supplied | 5,000.00 | | 9,000.00 | |
| 3150 Gifts received | | 25,000.00 | | 25,000.00 |
| 3160 Opening balance, not yet attributed | 122,000.00 | | 122,000.00 | |
| 3210 P1 current (opening) | | 0.00 | | 17,725.00 |
| 3220 P2 current (opening) | | 0.00 | | 17,725.00 |
| 3310 P1 drawings | | | | |
| 3320 P2 drawings | | | | |
| 4000 Sales | | 50,000.00 | | 60,000.00 |
| 5000 Purchases | 3,000.00 | | 9,000.00 | |
| 6100 Bank charges | 50.00 | | 50.00 | |
| 6200 Rent | 7,000.00 | | | |
| 6800 Interest paid | 4,500.00 | | 1,500.00 | |
| **Total** | **182,500.00** | **182,500.00** | **189,450.00** | **189,450.00** |

Additions by hand:
- **2024:**
  - Dr: 30,950 + 4,000 + 6,000 + 5,000 + 122,000 + 3,000 + 50 + 7,000 + 4,500 = 182,500.
  - Cr: 22,000 + 79,500 + 6,000 + 25,000 + 50,000 = 182,500.
- **2025:**
  - Dr: 40,900 + 1,000 + 6,000 + 9,000 + 122,000 + 9,000 + 50 + 1,500 = 189,450.
  - Cr: 10,000 + 56,000 + 3,000 + 25,000 + 17,725 + 17,725 + 60,000 = 189,450.

Workings:
- **BK1 2024:** 40,000 + 50,000 + 25,000 - (12,500 + 8,000 + 15,000 + 5,000 + 8,000 + 10,000 + 6,000 + 7,000 + 12,500 + 50) = 115,000 - 84,050 = 30,950.
- **BK1 2025:** 30,950 + 60,000 - (4,000 + 12,000 + 9,000 + 25,000 + 50) = 90,950 - 50,050 = 40,900.
- **BK2:** 10,000 - 4,000 - 2,000 = 4,000, then 4,000 - 3,000 = 1,000.

Line order with an opening position (set here):
- 2114 is listed at 0.00 while OD5 is an estimate, because its ledger is in the profile.
- 1500 is listed as now.
- 3310 and 3320 are listed as now, with no balance.

### 5.5 Creditor table (each period end)

| Period | id | Creditor | Basis | Opening (period start) | Paid in period (cash) | of which interest | Principal repaid | Still owed (period end) |
|---|---|---|---|---|---|---|---|---|
| 2024 | OD1 | IND1 | confirmed | 30,000.00 | 8,000.00 | 0.00 | 8,000.00 | 22,000.00 |
| 2024 | OD2 | BNK1 | confirmed | 100,000.00 | 25,000.00 | 4,500.00 | 20,500.00 | 79,500.00 |
| 2024 | OD3 | APP1 | confirmed | 12,000.00 | 6,000.00 | not supplied (F1) | 6,000.00 | 6,000.00 |
| 2024 | OD4 | SUP1 | confirmed | 20,000.00 | 23,000.00 | | 20,000.00 (3,000.00 to purchases, F7) | 0.00 |
| 2024 | OD5 | CHR1 | estimate | memo: owner's estimate 15,000.00 | 5,000.00 | 0.00 | 5,000.00 to 2600:CHR1 | memo: 10,000.00 would still be owed (owner's estimate, not confirmed) |
| 2025 | OD1 | IND1 | confirmed | 22,000.00 | 12,000.00 | 0.00 | 12,000.00 | 10,000.00 |
| 2025 | OD2 | BNK1 | confirmed | 79,500.00 | 25,000.00 | 1,500.00 | 23,500.00 | 56,000.00 |
| 2025 | OD3 | APP1 | confirmed | 6,000.00 | 3,000.00 | not supplied (F1) | 3,000.00 | 3,000.00 |
| 2025 | OD4 | SUP1 | confirmed | 0.00 | 0.00 (K92-104 9,000.00 is a new purchase) | | 0.00 | 0.00 |
| 2025 | OD5 | CHR1 | estimate | memo: owner's estimate 15,000.00 | 4,000.00 | 0.00 | 4,000.00 to 2600:CHR1 | memo: repaid to date 9,000.00; 6,000.00 would still be owed (owner's estimate, not confirmed) |

**Check:** each confirmed "still owed" equals that ledger's balance in 5.4, and SUP1's equals 2500:SUP1. CHR1's repaid-to-date figure equals the 2600:CHR1 balance (5,000.00, then 9,000.00).

### 5.6 Profit and loss, partner shares

| Line | 2024 | 2025 |
|---|---|---|
| Sales and customer income | 50,000.00 | 60,000.00 |
| Purchases | 3,000.00 | 9,000.00 |
| Bank charges | 50.00 | 50.00 |
| Rent | 7,000.00 | 0.00 |
| Interest paid | 4,500.00 | 1,500.00 |
| **Total expenses** | **14,550.00** | **10,550.00** |
| **Cash-basis profit** | **35,450.00** | **49,450.00** |
| P1 (1/2) | 17,725.00 | 24,725.00 |
| P2 (1/2) | 17,725.00 | 24,725.00 |

The following are not in the profit and loss account:
- the opening entry;
- principal repaid, including the 20,000.00 paid against SUP1's opening debt;
- the CHR1 repayments;
- the gift;
- the transfer pair;
- the suspense debit.

### 5.7 Statement of financial position (after closing)

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| BK1 | 30,950.00 | 40,900.00 |
| BK2 | 4,000.00 | 1,000.00 |
| **Total assets** | **34,950.00** | **41,900.00** |
| Opening debt OD1 (IND1) | 22,000.00 | 10,000.00 |
| Opening debt OD2 (BNK1) | 79,500.00 | 56,000.00 |
| Opening debt OD3 (APP1) | 6,000.00 | 3,000.00 |
| Opening creditors (SUP1) | 0.00 | 0.00 |
| Suspense | -6,000.00 | -6,000.00 |
| Repaid, opening balance not supplied (CHR1) | -5,000.00 | -9,000.00 |
| **Total liabilities** | **96,500.00** | **54,000.00** |
| Gifts received | 25,000.00 | 25,000.00 |
| Opening balance, not yet attributed | -122,000.00 | -122,000.00 |
| P1 current account | 17,725.00 | 42,450.00 |
| P2 current account | 17,725.00 | 42,450.00 |
| **Total equity** | **-61,550.00** | **-12,100.00** |
| **Liabilities plus equity** | **34,950.00** | **41,900.00** |

The B11 position check passes: 96,500 - 61,550 = 34,950 and 54,000 - 12,100 = 41,900.

### 5.8 Flags

| Period | Flags, in order |
|---|---|
| 2024 | F1 `Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal`; F1 same for K92-053, 2,000.00; F7 `Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000`; F3 `Suspense not nil at the period end: -6,000.00, rows K92-009`; F5 `Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`; F6 `Opening balance not yet attributed: -122,000.00, for the accountant`; F8 `Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 5,000.00 (rows K92-006)` |
| 2025 | F1 loan OD3, row K92-151, 3,000.00; F3 -6,000.00, rows K92-009; F5 25,000.00; F6 -122,000.00; F8 OD5 CHR1, owner's estimate 15,000.00, repaid to date 9,000.00 (rows K92-006, K92-102) |

### 5.9 Month-end tie-out (B3; ledger = statement)

| Account | Month end | Balance |
|---|---|---|
| BK1 | 2024-03 | 77,500.00 (40,000.00 opening entry + 50,000.00 - 12,500.00) |
| | 2024-04 | 54,500.00 |
| | 2024-05 | 74,500.00 |
| | 2024-06 to 2024-08 | 56,500.00 |
| | 2024-09 | 50,500.00 |
| | 2024-10 | 43,500.00 |
| | 2024-11 | 31,000.00 |
| | 2024-12, 2025-01 | 30,950.00 |
| | 2025-02 | 90,950.00 |
| | 2025-03 | 86,950.00 |
| | 2025-04 | 74,950.00 |
| | 2025-05, 2025-06 | 65,950.00 |
| | 2025-07 to 2025-11 | 40,950.00 |
| | 2025-12 | 40,900.00 |
| BK2 | 2024-03 to 2024-05 | 0.00 (opening balance; no row yet) |
| | 2024-06 | 10,000.00 |
| | 2024-07 | 6,000.00 |
| | 2024-08 to 2025-05 | 4,000.00 |
| | 2025-06 to 2025-12 | 1,000.00 |

Each account is checked at 22 month ends, 2024-03 to 2025-12. Under the B2 formula (`opening_balance` + postings) BK1 2024-03 would read 117,500.00 against 77,500.00 and stop B3. That is why rule 2.8 drops the term.

## 6. Run B (re-run with OD5 confirmed and K92-009 settled)

### 6.1 What changes

| Item | Run A | Run B |
|---|---|---|
| O24-1 | 3160 Dr 122,000.00; no 2114 line | 1010 Dr 40,000.00; 3160 Dr 135,000.00; Cr 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; **2114 13,000.00**; 2500:SUP1 20,000.00; amount 175,000.00 |
| J24-06 K92-006 | Dr 2600:CHR1 5,000.00 | Dr 2114 5,000.00 |
| J24-11 K92-009 | Dr 2300 6,000.00 | Dr 2111 6,000.00 (adjusted to `loan_repayment` IND1, listed with interest 0); F4 |
| J25-02 K92-102 | Dr 2600:CHR1 4,000.00 | Dr 2114 4,000.00 |

Every other entry, the profit and loss, the partner shares and the whole tie-out (5.9) are the same as run A. Bank postings do not change.

### 6.2 Trial balance (before closing)

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1010 BK1 | 30,950.00 | | 40,900.00 | |
| 1020 BK2 | 4,000.00 | | 1,000.00 | |
| 1500 Fixed assets | 0.00 | | 0.00 | |
| 2111 Opening debt OD1 (IND1) | | 16,000.00 | | 4,000.00 |
| 2112 Opening debt OD2 (BNK1) | | 79,500.00 | | 56,000.00 |
| 2113 Opening debt OD3 (APP1) | | 6,000.00 | | 3,000.00 |
| 2114 Opening debt OD5 (CHR1) | | 8,000.00 | | 4,000.00 |
| 2200, 2300, 2400, 2500, 2600 | | 0.00 each | | 0.00 each |
| 3150 Gifts received | | 25,000.00 | | 25,000.00 |
| 3160 Opening balance, not yet attributed | 135,000.00 | | 135,000.00 | |
| 3210 P1 current (opening) | | 0.00 | | 17,725.00 |
| 3220 P2 current (opening) | | 0.00 | | 17,725.00 |
| 4000 Sales | | 50,000.00 | | 60,000.00 |
| 5000 Purchases | 3,000.00 | | 9,000.00 | |
| 6100 Bank charges | 50.00 | | 50.00 | |
| 6200 Rent | 7,000.00 | | | |
| 6800 Interest paid | 4,500.00 | | 1,500.00 | |
| **Total** | **184,500.00** | **184,500.00** | **187,450.00** | **187,450.00** |

Additions by hand:
- **2024:**
  - Dr: 30,950 + 4,000 + 135,000 + 3,000 + 50 + 7,000 + 4,500 = 184,500.
  - Cr: 16,000 + 79,500 + 6,000 + 8,000 + 25,000 + 50,000 = 184,500.
- **2025:**
  - Dr: 40,900 + 1,000 + 135,000 + 9,000 + 50 + 1,500 = 187,450.
  - Cr: 4,000 + 56,000 + 3,000 + 4,000 + 25,000 + 35,450 + 60,000 = 187,450.

The two loan balances:
- **2111:** 30,000 - 8,000 - 6,000 = 16,000, then 16,000 - 12,000 = 4,000.
- **2114:** 13,000 - 5,000 = 8,000, then 8,000 - 4,000 = 4,000.

### 6.3 Creditor table

| Period | id | Creditor | Basis | Opening | Paid in period | of which interest | Principal repaid | Still owed |
|---|---|---|---|---|---|---|---|---|
| 2024 | OD1 | IND1 | confirmed | 30,000.00 | 14,000.00 | 0.00 | 14,000.00 | 16,000.00 |
| 2024 | OD2 | BNK1 | confirmed | 100,000.00 | 25,000.00 | 4,500.00 | 20,500.00 | 79,500.00 |
| 2024 | OD3 | APP1 | confirmed | 12,000.00 | 6,000.00 | not supplied (F1) | 6,000.00 | 6,000.00 |
| 2024 | OD4 | SUP1 | confirmed | 20,000.00 | 23,000.00 | | 20,000.00 (3,000.00 to purchases, F7) | 0.00 |
| 2024 | OD5 | CHR1 | confirmed (owner's earlier estimate 15,000.00) | 13,000.00 | 5,000.00 | 0.00 | 5,000.00 | 8,000.00 |
| 2025 | OD1 | IND1 | confirmed | 16,000.00 | 12,000.00 | 0.00 | 12,000.00 | 4,000.00 |
| 2025 | OD2 | BNK1 | confirmed | 79,500.00 | 25,000.00 | 1,500.00 | 23,500.00 | 56,000.00 |
| 2025 | OD3 | APP1 | confirmed | 6,000.00 | 3,000.00 | not supplied (F1) | 3,000.00 | 3,000.00 |
| 2025 | OD4 | SUP1 | confirmed | 0.00 | 0.00 | | 0.00 | 0.00 |
| 2025 | OD5 | CHR1 | confirmed (owner's earlier estimate 15,000.00) | 8,000.00 | 4,000.00 | 0.00 | 4,000.00 | 4,000.00 |

### 6.4 Statement of financial position

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| **Total assets** (BK1 + BK2) | **34,950.00** | **41,900.00** |
| Opening debts OD1, OD2, OD3, OD5 | 16,000.00; 79,500.00; 6,000.00; 8,000.00 | 4,000.00; 56,000.00; 3,000.00; 4,000.00 |
| Opening creditors, suspense, repaid not supplied | 0.00 each | 0.00 each |
| **Total liabilities** | **109,500.00** | **67,000.00** |
| Gifts received | 25,000.00 | 25,000.00 |
| Opening balance, not yet attributed | -135,000.00 | -135,000.00 |
| P1 current; P2 current | 17,725.00; 17,725.00 | 42,450.00; 42,450.00 |
| **Total equity** | **-74,550.00** | **-25,100.00** |
| **Liabilities plus equity** | **34,950.00** | **41,900.00** |

### 6.5 Flags

| Period | Flags, in order |
|---|---|
| 2024 | F4 `Adjustment applied: row K92-009, uncategorized to loan_repayment, supplied by synthetic on 2026-11-05`; F1 loan OD3, K92-052, 4,000.00; F1 loan OD3, K92-053, 2,000.00; F7 K92-007, 3,000.00 posted to 5000; F5 25,000.00; F6 `Opening balance not yet attributed: -135,000.00, for the accountant` |
| 2025 | F1 loan OD3, K92-151, 3,000.00; F5 25,000.00; F6 -135,000.00 |

There is no F3 (suspense is nil) and no F8 (no estimate remains).

**Run A to run B check:**
- 3160 moves by exactly the confirmed 13,000.00 (122,000 to 135,000).
- The 2600 balance (9,000.00 at 2025) becomes repayments on 2114, which leaves 13,000 - 9,000 = 4,000.00 owed.
- Suspense of 6,000.00 becomes a repayment on 2111.
- In total, liabilities rise by 13,000.00 and equity falls by 13,000.00:
  - **2024:** liabilities go from 96,500 to 109,500. The 13,000 is made up of +13,000 (2114 opening), +6,000 (suspense cleared) and +5,000 (2600 cleared), less 5,000 (paid on 2114) and less 6,000 (paid on 2111).
  - **2025:** liabilities go from 54,000 to 67,000.

## 7. Stop and error cases for phase 2 (each changes the K92 run A profile or rows in memory)

| Case | Change | Result | Ref | Detail |
|---|---|---|---|---|
| V1 | BK1 `opening_balance` -100 | B10 (loader, unchanged) | `books_profile.accounts[1].opening_balance` | |
| V2 | OD1 `amount` -1 | B10 (loader) | `books_profile.opening_debts[1].amount` | |
| V3 | OD3 `amount` 12,000.005 | B10 (loader) | `books_profile.opening_debts[3].amount` | |
| V4 | OD5 `owner_estimate` -1 | B10 (loader) | `books_profile.opening_debts[5].owner_estimate` | |
| V5 | OD1 gains key `rate` | B1 | `books_profile.opening_debts[1].rate` | a key the script does not know: 'rate' |
| V6 | OD1 `opening_basis` "agreed" | B1 | `books_profile.opening_debts[1].opening_basis` | must be confirmed or estimate |
| V7 | OD1 `amount` null (confirmed) | B1 | `books_profile.opening_debts[1].amount` | a confirmed opening debt needs an amount |
| V8 | OD5 `amount` 15,000 (estimate) | B1 | `books_profile.opening_debts[5].amount` | an estimate has amount null; the figure goes in owner_estimate |
| V9 | OD5 without `owner_estimate` | B1 | `books_profile.opening_debts[5].owner_estimate` | missing key 'owner_estimate' (an estimate needs one) |
| V10 | a sixth item with `id` OD1 | B1 | `books_profile.opening_debts[6]` | 'OD1' is listed twice |
| V11 | OD1 `counterparty` "XX9" | B4 | `books_profile.opening_debts[1]` | opening debt counterparty 'XX9' is not in books_profile.counterparties |
| V12 | OD1 `counterparty` "CUS1" | B4 | `books_profile.opening_debts[1]` | counterparty 'CUS1' has role customer; an opening debt needs lender or supplier |
| V13 | OD1 without `ledger` | B4 | `books_profile.opening_debts[1]` | a lender opening debt needs a ledger and repayments |
| V14 | OD4 gains `ledger` "2115" | B4 | `books_profile.opening_debts[4]` | a supplier opening debt takes no ledger or repayments |
| V15 | a sixth item for IND1, id OD6, ledger 2115 | B4 | `books_profile.opening_debts[6]` | counterparty 'IND1' has more than one opening debt |
| V16 | OD4 `opening_basis` estimate, amount null, owner_estimate 20,000 | B4 | `books_profile.opening_debts[4]` | a supplier opening debt must be confirmed (until Anthony rules, section 9 item 6) |
| V17 | K92-103 debit 23,000 (balances left as they are: B7 runs before B3) | B7 | `K92-103` | principal repaid is above the balance owed (OD1 owed 22,000.00 before the row) |
| V18 | OD2 repayment K92-002 interest 13,000 | B7 | `K92-002` | repayment interest is above the repayment |
| V19 | OD1 `repayments` gains `{row_id K92-001, interest 0}` | B7 | `K92-001` | a repayment entry names a row that is not a loan_repayment from lender 'IND1' |
| V20 | a loan L1 for IND1 (ledger 2120, principal 5,000, received_on 2024-03-01, repayments empty, no receipt row) is added, and K92-003 is removed from OD1's repayments | B7 | `K92-003` | lender 'IND1' has more than one loan and the repayment is listed on none |
| V21 | OD2 (BNK1) is removed from opening_debts; rows unchanged | B7 | `K92-002` | no loan or opening debt for lender 'BNK1' in books_profile |
| V22 | OD3 `ledger` "2112" (same as OD2) | exit 1 | | input error: two accounts, loans or opening debts share a ledger code |
| V23 | OD3 `ledger` "2500" | exit 1 | | input error: books_profile.opening_debts[3].ledger must be a 2100s code |
| V24 | BK2 `opened` 2024-06-01, `opening_balance` 1,000, and every BK2 balance +1,000 (K92-051 11,000; K92-052 7,000; K92-053 5,000; K92-151 2,000) | no stop | | O24-2 dated 2024-06-01, Dr 1020 1,000.00, Cr 3160 1,000.00; 3160 Dr 121,000.00; F6 -121,000.00 in both periods; BK2 checked from 2024-06 (19 month ends); trial balance totals unchanged, 182,500.00 (2024) and 189,450.00 (2025) each side |

V24 working:
- BK2 closes 5,000.00 (2024) and 2,000.00 (2025), each 1,000 more than run A.
- 3160 is Dr 121,000.00, which is 1,000 less than run A. Both lines are in the debit column, so they cancel and the totals are as in 5.4:
  - 2024 Dr: 30,950 + 5,000 + 6,000 + 5,000 + 121,000 + 3,000 + 50 + 7,000 + 4,500 = 182,500.
  - 2025 Dr: 40,900 + 2,000 + 6,000 + 9,000 + 121,000 + 9,000 + 50 + 1,500 = 189,450.
- BK2 month ends 2024-06 to 2025-12 are 19.
- In the 2024 journal, O24-2 is listed after O24-1, and J24-08 (the T1 pair) is unchanged.

## 8. K95 unchanged

The K95 profile has no `opening_debts` key and both opening balances are 0, so it has no opening position (rule 2.1). That means:
- no O entry, and the journal, trial balance lines and flags are as now;
- the JSON output has no `creditors` key;
- the tie-out formula without the `opening_balance +` term gives the same figures, because every opening balance is nil.

The K95 stdout must stay 382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8. The fixture (55c298ff) and `books-expected.md` (2f76becf) are not touched.

## 9. Changes for Anthony to rule on

### 9.1 Profile keys

1. New optional key `opening_debts` with the shape in 1.1. These are additions to the ruling's list:
   - `id`, needed for references and F1;
   - `ledger` and `repayments` for lenders, to give the debt its 21xx ledger and its interest split "from the profile, as now";
   - estimate items carry `amount` null and the figure in `owner_estimate`;
   - `owner_estimate` is allowed on a confirmed item, to keep history.
2. `accounts[].opening_balance`: a non-zero value is allowed. A negative value still stops B10. The `check_supported` input error is removed.
3. Client template (`clients/_template.local.md`): an `opening_debts` example block with one confirmed lender, one estimate lender and one confirmed supplier, all invented.

### 9.2 Stops

| Stop | Change | Proposed final Reason wording |
|---|---|---|
| B1 (loader) | new key checks V5 to V10; Reason text unchanged | unchanged: "books profile missing, or a key the script does not know, or an item without supplied_by and date" (detail lines carry the new cases) |
| B10 (loader) | `amount`, `owner_estimate` and repayment `interest` of opening debts are checked | unchanged |
| B4 | opening-debt cross-checks V11 to V16, after the asset-entry pass | "a row cannot be mapped: its category has no account for its side, its counterparty is unknown or has the wrong role, a required counterparty is missing, a fixed-asset row has no asset entry or its amount differs from the cost, an asset entry names a row that does not exist or is not a fixed-asset purchase, an adjustment names a row that does not exist, or an opening debt names an unknown counterparty, one that is not a lender or supplier, or one with another opening debt, or breaks the ledger rule for its role" |
| B7 | loans and opening debts form one pool per lender; the confirmed-debt balance check; estimate repayments have no balance check | "a loan row has no loan or opening debt for its lender in the schedule, a loan received differs from the schedule principal or is received a second time, a repayment's interest is above the repayment, principal repaid is above the balance owed, or a repayment entry names a row that does not exist or is not a loan repayment from that lender" |
| B3 | ledger formula: postings only (rule 2.8); Reason unchanged | unchanged |
| exit 1 | opening-balance error removed; ledger uniqueness and the 21xx rule cover opening debts (V22, V23) | n/a |

The B4 and B7 Reason lines replace those in `stops-expected-r1.md`. That file stays as it is, and phase 2 tests read the new wording from this file.

### 9.3 Choices set here

1. Codes 2500, 2600 and 3160, and their names.
2. The opening entry is dated the commencement date. A later-opened account gets its own O entry (V24).
3. The 2114 ledger is shown at 0.00 while its item is an estimate.
4. The supplier categories that reduce an opening supplier debt: the seven in rule 2.6, not `fixed_asset_purchase`.
5. A supplier payment's excess goes to the account of its own category (5000 for `purchases`, as ruled). A `rent` row would go to 6200. Confirm, or rule that every excess goes to 5000.
6. An estimate for a supplier stops B4 (V16) until ruled. The reason: a payment to that supplier cannot be told apart from a new purchase, so neither the holding account nor an expense is safe by default. One option is to post every payment to `2600:<code>` until confirmed, with an adjustment to move a new purchase out.
7. Flag codes F7 and F8 and their wording, and the flag order in section 3.
8. F6 and F8 print signed amounts as F3 does (a debit with a leading minus), so F6 reads -122,000.00 when the debts exceed the bank balances.
9. The creditor table lists `opening_debts` items only. Loans received inside the books stay in their ledgers as now. It and the new trial balance lines appear only with an opening position, so the K95 output is unchanged.
10. The ruling asked for "one creditor with a confirmed amount (and show the re-run)". This is met by CHR1, an estimate in run A and confirmed in run B at a different figure (13,000.00 against the 15,000.00 estimate). IND1, BNK1, APP1 and SUP1 are confirmed in both runs.

## 10. Coverage of the B2b ruling

| Required | Where |
|---|---|
| Individual lender | IND1, OD1: K92-003, K92-103, and K92-009 in run B |
| Bank loan with interest | BNK1, OD2: K92-002, K92-011, K92-105 |
| Loan app with no interest split | APP1, OD3: K92-052, K92-053, K92-151 (F1) |
| Supplier on credit, payment above the balance | SUP1, OD4: K92-004, K92-007 (F7), then K92-104 as a normal purchase |
| Creditor with an estimate | CHR1, OD5 in run A: 2600:CHR1, F8, memo |
| Creditor with a confirmed amount, and the re-run | CHR1 in run B (section 6) |
| Non-zero opening bank balance on one account only | BK1 40,000.00; BK2 0.00 |
| Opening equity balance, a debit | 3160 Dr 122,000.00 (run A), Dr 135,000.00 (run B); F6 every period |
| Gifts as built | K92-005: 3150, F5, not revenue, not shared |
| Opening entry, every repayment entry, trial balance and creditor balances for every period, flags, tie-out | sections 5 and 6 |
