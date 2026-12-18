# Addendum 2 to b5-expected.md (Step 5.5, job B5): opening debts, review faults and mutants

Written by hand by Claude on 2026-11-26, after Anthony's B5 review and before any code for it. No script was run to produce any expected value in this file. `b5-expected.md` (7f498bc7) and `b5-expected-addendum.md` (0e097a4f) are not changed, except where E1 replaces choice 12 and the "No loans." rules of sections 3.3 and 3.5 for a run with opening debts. The K95 2024 statement of section 4 is unchanged byte for byte, and so is its JSON (E1.5).

Sources of the figures: `opening-expected.md` (8583e7b0) sections 5.5 to 5.7 and 6.1 to 6.5; `opening-expected-r1.md` (803f2426) section 7 (flag texts); `b3-expected.md` (7d1f121a) sections 2.4, 4.1 to 4.5 and 5; the K92 run A fixture (93f99a42) and run B fixture (c48389b6); the K95 fixture (55c298ff). The rest is worked here by hand from the fixture rows.

## E1. Opening debts (Anthony's ruling, 2026-11-26; details marked set here)

1. **Part 3 table.** After the lender schedule, the line `Opening debts owed:` and a table with one row per `opening_debts` item, in profile order. Columns: Opening debt (id), Counterparty, Basis, At the start, Repaid in the period, Interest paid, At the end. With no opening debt, nothing is printed.
2. **The debt's account (set here).** The ruling says "all from 2600:<code>". In `books.py` only an estimate posts to `2600:<code>`. A confirmed lender debt posts to its own ledger (`2111` to `2114` in K92), and a confirmed supplier debt posts to `2500:<code>`. Each row is read from the debt's own account, so the table ties to the part 3 lines:
   - a confirmed debt to a lender: its `ledger`;
   - a confirmed debt to a supplier: `2500:<code>`;
   - an estimate: `2600:<code>`.
3. **Figures (set here):**
   - **At the start:** the credit balance of the account at the period start, plus the opening entry's credit to it in the period. The commencement entry O24-1 is dated on the first period's first day.
   - **Repaid in the period:** the debits to the account in the period. This is principal only. For a supplier it is the part that cleared the debt; the excess goes to the category account, F7.
   - **Interest paid:** the 6800 debits in the entries that post to the account. A supplier debt has none, so 0.00.
   - **At the end:** the credit balance at the period end.
   - **An estimate:** its `2600:<code>` account has a debit balance, so At the start and At the end print with a leading minus, as part 3's line `Repaid, opening balance not supplied` does.
4. **Basis (set here):** `confirmed`, or `estimate, owner's estimate <x>`. An item that is confirmed and also keeps an `owner_estimate` (OD5 in run B) prints `confirmed`.
5. **JSON (set here).** The statement gains the key `opening_debts`, after `loan_schedule`, and `notes` gains `opening_debts`, after `loans`. Both are present only when the books have an opening position (`books.has_opening`), the same test `books.py` uses for its `creditors` key and B3 uses for its 2500 and 2600 lines. K95 has no opening position, so its JSON keys and bytes do not change.
   - Each `opening_debts` item, in this key order: `debt`, `counterparty`, `basis` (`confirmed` or `estimate`), `owner_estimate` (a money object when the item has one, else null), `account`, `at_start`, `repaid`, `interest_paid`, `at_end`.
   - Each `notes.opening_debts` item: `debt`, `counterparty`, `rows`.
6. **`No loans.` in part 3 (set here, as the ruling gives for note 5.2):** printed only when no loan is received by the period end and there is no opening debt. With opening debts and no loan, the lender schedule prints nothing and the opening-debts table follows the part 3 table.
7. **Note 5.2:** first the loan lines, as before. Then one line per opening debt, in profile order:
   - `- <id> (<counterparty>): rows in the period <ids>`, listing the rows of the period's entries that post to the debt's account, in posting order. The opening entry (rows `opening`) is not a row.
   - `- <id> (<counterparty>): no rows in the period.` when it has none.

   Then every F1 line of the period. `No loans.` is printed only when there is no loan and no opening debt.

## E2. K92 run B, period 2024, the expected statement

Input: the K92 run B fixture as supplied, `--period 2024`, and this attestation file:

```json
{"signers": [{"signer": "P1", "name": "Partner One (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}, {"signer": "P2", "name": "Partner Two (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}]}
```

Hand workings:
- **A1 passes.** At 2024-12-31 suspense and reversals are 0.00 (`opening-expected.md` 6.2), because K92-009 is settled by adjustment.
- **Part 3:**
  - the lines are B3 2.4 with an opening position: four lender opening debts (OD4 is a supplier, inside "Opening creditors"), then 2200, 2300, 2400, 2500 and 2600;
  - figures from 6.2 and 6.4: total liabilities 16,000 + 79,500 + 6,000 + 8,000 = 109,500.00;
  - net assets 34,950 - 109,500 = -74,550.00;
  - equity 25,000 - 135,000 + 17,725 + 17,725 = -74,550.00.
- **Opening debts, 2024** (6.1 to 6.3):

  | Debt | Account | At the start | Repaid | Interest | At the end |
  |---|---|---|---|---|---|
  | OD1 | 2111 | 0 + O24-1 30,000 | K92-003 8,000 + K92-009 6,000 = 14,000 | 0 | 16,000 |
  | OD2 | 2112 | 100,000 | 10,000 (K92-002) + 10,500 (K92-011) = 20,500 | 2,500 + 2,000 = 4,500 | 79,500 |
  | OD3 | 2113 | 12,000 | 4,000 (K92-052) + 2,000 (K92-053) = 6,000 | 0 (F1) | 6,000 |
  | OD4 | 2500:SUP1 | 20,000 | 15,000 (K92-004) + 5,000 (K92-007) = 20,000 | 0 | 0 |
  | OD5 | 2114 | 13,000 | 5,000 (K92-006) | 0 | 8,000 |

  K92-007 pays 8,000.00 in cash; 3,000.00 of it is the purchases excess (F7), so OD4 shows 20,000.00 repaid. The at-the-end figures add to 109,500.00, the part 3 liabilities.
- **Part 4:** `opening-expected.md` 5.6, which is the same in run B (6.1). Shares are 17,725.00 each, exact, so there is no rounding line.
- **5.1 flags:** `opening-expected-r1.md` section 7, run B 2024, in that order.
- **5.3:** K92 has no family counterparty, and GFT1 gave 25,000.00 (K92-005).
- **5.4:** this is the first period, so both openings are 0.00. Drawings are 0.00 and the closing is the share.
- **Part 6** (`b3-expected.md` 4.4 as amended by 5):
  - cash in: Opening 40,000, Sales 50,000, Gifts 25,000;
  - cash out: Operating 10,050, Interest 4,500, Principal 45,500, Opening creditors 20,000, Unsettled out 0;
  - net 115,000 - 80,050 = 34,950.00, and closing cash 34,950.00;
  - cash at the start 34,950 - 34,950 = 0.00.
- **7.2:**
  - BK1 rows K92-001 to K92-012: 12 rows, 2024-03-05 to 2024-12-31, last balance 30,950.00;
  - BK2 rows K92-051 to K92-053: 3 rows, 2024-06-20 to 2024-08-14, balance 4,000.00;
  - profile records: no loan or asset; five opening debts; the K92-009 adjustment (2024-09-09).

The file `statement-of-accounts.md`, byte for byte (the block below, each line ended by one LF):

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Statement of accounts: Savanna Clayworks (synthetic), 2024

## 1. Cover

| Item | Detail |
|---|---|
| Entity | Savanna Clayworks (synthetic) |
| Client code | K92 |
| Entity type | partnership |
| Period | 2024 (2024-03-01 to 2024-12-31) |
| Basis | cash basis, reconstructed from bank statements |
| Status | draft statement of accounts for review, not audited, not attested |

## 2. Statement of accounting policies

- Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.
- Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.
- Money received for others is a liability (funds held for others), not income. A payment to the same person clears it first; any excess is family support, recorded as drawings of the partner named in the books profile.
- Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it.
- Credits that no rule or register entry settles are held in suspense and never counted as sales.
- Transfers between the partnership's own accounts are neither income nor expense.
- Gifts received are held in equity and are not allocated to partners.
- Drawings are not expenses. They reduce the partner's current account.
- Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a printed total, a rounding line shows the difference; it is display only and not posted.

## 3. Statement of financial position at 2024-12-31

| Line | Amount |
|---|---|
| Fixed assets at cost | 0.00 |
| BK1 | 30,950.00 |
| BK2 | 4,000.00 |
| **Total assets** | **34,950.00** |
| Opening debt OD1 (IND1) | 16,000.00 |
| Opening debt OD2 (BNK1) | 79,500.00 |
| Opening debt OD3 (APP1) | 6,000.00 |
| Opening debt OD5 (CHR1) | 8,000.00 |
| Funds held for others | 0.00 |
| Suspense | 0.00 |
| Reversals clearing | 0.00 |
| Opening creditors | 0.00 |
| Repaid, opening balance not supplied | 0.00 |
| **Total liabilities** | **109,500.00** |
| **Net assets** | **-74,550.00** |
| Gifts received | 25,000.00 |
| Opening balance, not yet attributed | -135,000.00 |
| P1 current account | 17,725.00 |
| P2 current account | 17,725.00 |
| **Total equity** | **-74,550.00** |

Opening debts owed:

| Opening debt | Counterparty | Basis | At the start | Repaid in the period | Interest paid | At the end |
|---|---|---|---|---|---|---|
| OD1 | IND1 | confirmed | 30,000.00 | 14,000.00 | 0.00 | 16,000.00 |
| OD2 | BNK1 | confirmed | 100,000.00 | 20,500.00 | 4,500.00 | 79,500.00 |
| OD3 | APP1 | confirmed | 12,000.00 | 6,000.00 | 0.00 | 6,000.00 |
| OD4 | SUP1 | confirmed | 20,000.00 | 20,000.00 | 0.00 | 0.00 |
| OD5 | CHR1 | confirmed | 13,000.00 | 5,000.00 | 0.00 | 8,000.00 |

## 4. Profit and loss account (cash basis), 2024-03-01 to 2024-12-31

| Line | Amount |
|---|---|
| Sales and customer income | 50,000.00 |
| Other income | 0.00 |
| **Total income** | **50,000.00** |
| Purchases and cost of sales | 3,000.00 |
| Bank charges | 50.00 |
| Rent | 7,000.00 |
| Transport | 0.00 |
| Utilities | 0.00 |
| Wages | 0.00 |
| Professional fees | 0.00 |
| Interest paid | 4,500.00 |
| Other expenses | 0.00 |
| **Total expenses** | **14,550.00** |
| **Cash-basis profit for the period** | **35,450.00** |

Partners' shares of the cash-basis profit:

| Partner | Share | Amount |
|---|---|---|
| P1 | 1/2 | 17,725.00 |
| P2 | 1/2 | 17,725.00 |

## 5. Notes

### 5.1 Basis of preparation

Cash-based reconstruction from the bank statements of BK1 and BK2. Every bank row is one journal entry, and each account's ledger balance equals its statement balance at every month end of the books.

Flags for the period:

- F4: Adjustment applied: row K92-009, uncategorized to loan_repayment, supplied by synthetic on 2026-11-05
- F1: Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal
- F1: Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal
- F7: Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000
- F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant
- F6: Opening balance not yet attributed: deficit of 135,000.00 (the debts exceed the cash), for the accountant

### 5.2 Loans and interest

- OD1 (IND1): rows in the period K92-003, K92-009
- OD2 (BNK1): rows in the period K92-002, K92-011
- OD3 (APP1): rows in the period K92-052, K92-053
- OD4 (SUP1): rows in the period K92-004, K92-007
- OD5 (CHR1): rows in the period K92-006
- F1: Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal
- F1: Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal

### 5.3 Family and related-party transfers

No family or related-party transfers in the period.

| Gift giver | Received in the period | Rows |
|---|---|---|
| GFT1 | 25,000.00 | K92-005 |

Gifts held in equity at the period end: 25,000.00 (not allocated to partners).

### 5.4 Drawings and current accounts

| Partner | Opening | Share of profit | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|
| P1 | 0.00 | 17,725.00 | 0.00 | none | 17,725.00 | none |
| P2 | 0.00 | 17,725.00 | 0.00 | none | 17,725.00 | none |

## 6. Statement of cash flows, 2024-03-01 to 2024-12-31

Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out (net nil).

| Line | Amount |
|---|---|
| Cash at the start of the period | 0.00 |
| Opening balances brought in | 40,000.00 |
| Sales and customer income | 50,000.00 |
| Other income | 0.00 |
| Funds held for others received | 0.00 |
| Gifts received | 25,000.00 |
| Loans received | 0.00 |
| Unsettled receipts (suspense) | 0.00 |
| Operating payments | -10,050.00 |
| Interest paid | -4,500.00 |
| Fixed assets bought | 0.00 |
| Loan principal repaid | -45,500.00 |
| Opening creditors paid | -20,000.00 |
| Funds held for others paid out | 0.00 |
| Drawings and family support | 0.00 |
| Unsettled payments (suspense) | 0.00 |
| **Net cash flow for the period** | **34,950.00** |
| **Cash at the end of the period** | **34,950.00** |

## 7. Supporting schedules and attestation

### 7.1 Supporting schedules

- Tax computation: supplied by the accountant, not computed here.
- Capital allowances: supplied by the accountant, not computed here.
- The cash-basis profit and each partner's share go to the accountant as the hand-off; the plugin makes no tax adjustment.

### 7.2 Evidence index (by reference only)

Bank and wallet statements:

| Account | Ledger | Name | Rows in the period | First row | Last row | Closing statement balance |
|---|---|---|---|---|---|---|
| BK1 | 1010 | Bank current account (synthetic) | 12 | 2024-03-05 | 2024-12-31 | 30,950.00 |
| BK2 | 1020 | Payment app wallet (synthetic) | 3 | 2024-06-20 | 2024-08-14 | 4,000.00 |

Books profile records relied on:

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Partner P1 | 1/2 from 2024-03-01 to open | synthetic | 2026-11-05 |
| Partner P2 | 1/2 from 2024-03-01 to open | synthetic | 2026-11-05 |
| Opening debt OD1 | IND1, confirmed 30,000.00 | synthetic | 2026-11-05 |
| Opening debt OD2 | BNK1, confirmed 100,000.00 | synthetic | 2026-11-05 |
| Opening debt OD3 | APP1, confirmed 12,000.00 | synthetic | 2026-11-05 |
| Opening debt OD4 | SUP1, confirmed 20,000.00 | synthetic | 2026-11-05 |
| Opening debt OD5 | CHR1, confirmed 13,000.00 | synthetic | 2026-11-05 |
| Adjustment K92-009 | to loan_repayment, IND1: client says the cash was paid to IND1 (synthetic) | synthetic | 2026-11-05 |

### 7.3 Attestation (unsigned)

We, the partners named below, declare that the information supplied in this statement of accounts is true and complete.

| Signer | Name | Signature | Date |
|---|---|---|---|
| Partner P1 | Partner One (synthetic) | not signed | not dated |
| Partner P2 | Partner Two (synthetic) | not signed | not dated |

Each partner signs and dates this statement after reviewing it. The plugin never signs, files or sends it.
```

Summary line on stdout: `Statement of accounts: K92, period 2024 (2024-03-01 to 2024-12-31). Draft for review, unsigned.`

JSON, 2024:
- the statement's keys are those of `b5-expected.md` section 4, with `opening_debts` after `loan_schedule`;
- `notes` keys: `basis`, `flags`, `loans`, `opening_debts`, `family`, `gifts`, `gifts_held`, `current_accounts`;
- `loan_schedule` and `notes.loans` are `[]`;
- `opening_debts` accounts in order: `2111`, `2112`, `2113`, `2500:SUP1`, `2114`;
- `owner_estimate` is null for OD1 to OD4, and `{"text": "15,000.00", "exact": "15000"}` for OD5.

## E3. K92 run B, period 2025 (same attestation file): exit 0

Opening debts owed (`opening-expected.md` 6.2 and 6.3):

`| OD1 | IND1 | confirmed | 16,000.00 | 12,000.00 | 0.00 | 4,000.00 |`
`| OD2 | BNK1 | confirmed | 79,500.00 | 23,500.00 | 1,500.00 | 56,000.00 |`
`| OD3 | APP1 | confirmed | 6,000.00 | 3,000.00 | 0.00 | 3,000.00 |`
`| OD4 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |`
`| OD5 | CHR1 | confirmed | 8,000.00 | 4,000.00 | 0.00 | 4,000.00 |`

The at-the-end figures add to 67,000.00, the 2025 total liabilities. K92-104 (9,000.00 to SUP1) is a new purchase: OD4 is already cleared, so nothing posts to 2500:SUP1.

Note 5.2, the whole subsection body, in this order:

`- OD1 (IND1): rows in the period K92-103`
`- OD2 (BNK1): rows in the period K92-105`
`- OD3 (APP1): rows in the period K92-151`
`- OD4 (SUP1): no rows in the period.`
`- OD5 (CHR1): rows in the period K92-102`
`- F1: Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`

## E4. K92 run A (estimate OD5), the opening-debt rows by function

Run A stops A1 in both periods (K92-009 in suspense), so no statement is written. The table rows are tested on the statement's opening-debt step with the run A books (`opening-expected.md` 5.4 and 5.5).

2024:

`| OD1 | IND1 | confirmed | 30,000.00 | 8,000.00 | 0.00 | 22,000.00 |`
`| OD2 | BNK1 | confirmed | 100,000.00 | 20,500.00 | 4,500.00 | 79,500.00 |`
`| OD3 | APP1 | confirmed | 12,000.00 | 6,000.00 | 0.00 | 6,000.00 |`
`| OD4 | SUP1 | confirmed | 20,000.00 | 20,000.00 | 0.00 | 0.00 |`
`| OD5 | CHR1 | estimate, owner's estimate 15,000.00 | 0.00 | 5,000.00 | 0.00 | -5,000.00 |`

2025:

`| OD1 | IND1 | confirmed | 22,000.00 | 12,000.00 | 0.00 | 10,000.00 |`
`| OD2 | BNK1 | confirmed | 79,500.00 | 23,500.00 | 1,500.00 | 56,000.00 |`
`| OD3 | APP1 | confirmed | 6,000.00 | 3,000.00 | 0.00 | 3,000.00 |`
`| OD4 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |`
`| OD5 | CHR1 | estimate, owner's estimate 15,000.00 | -5,000.00 | 4,000.00 | 0.00 | -9,000.00 |`

OD5's account is `2600:CHR1`. Its rows are K92-006 (2024) and K92-102 (2025), and its at-the-end figures are the part 3 line "Repaid, opening balance not supplied" (`opening-expected.md` 5.7: -5,000.00 and -9,000.00).

## E5. Variant VL (a loan and an opening debt with interest in one period; mutant M05)

K92 run B with:
- a counterparty `{"code": "LND1", "role": "lender"}` added last;
- `loans` = `[{"id": "L1", "lender": "LND1", "ledger": "2101", "principal": 60000, "received_on": "2025-02-03", "repayments": [{"row_id": "K92-104", "interest": 1000}]}]`;
- K92-101 changed to `loan_received`, LND1;
- K92-104 changed to `loan_repayment`, LND1.

Each added item has `supplied_by` synthetic and `date` 2026-11-26.

**2025, exit 0.** Lender schedule row:

`| L1 | LND1 | 60,000.00 | 2025-02-03 | 0.00 | 60,000.00 | 8,000.00 | 1,000.00 | 52,000.00 |`

The 9,000.00 repayment is 1,000.00 of interest and 8,000.00 of principal. The period's 6800 total is 2,500.00 (K92-104 1,000.00 and K92-105 1,500.00). L1 must show only its own 1,000.00, and OD2 only its own 1,500.00:

`| OD2 | BNK1 | confirmed | 79,500.00 | 23,500.00 | 1,500.00 | 56,000.00 |`

Note 5.2, the whole subsection body:

`- L1 (LND1): rows in the period K92-101, K92-104`
`- OD1 (IND1): rows in the period K92-103`
`- OD2 (BNK1): rows in the period K92-105`
`- OD3 (APP1): rows in the period K92-151`
`- OD4 (SUP1): no rows in the period.`
`- OD5 (CHR1): rows in the period K92-102`
`- F1: Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`

**2024, exit 0.**
- Part 3 has neither `Loans owed (lender schedule):` nor `No loans.`, because L1 is received after the period end.
- Its opening-debts table equals E2's.
- Note 5.2 equals E2's.

## E6. Variant VO (other income and no sales; mutant M08)

K92 run B with K92-101 changed to `refund_unmatched` (counterparty CUS1 kept). The credit posts to 4100.

2025, exit 0:
- part 4's heading is `## 4. Profit and loss account (cash basis), 2025-01-01 to 2025-12-31`;
- its first three rows are `| Sales and customer income | 0.00 |`, `| Other income | 60,000.00 |` and `| **Total income** | **60,000.00** |`.

## E7. Variant VG (two gift givers; mutant M14)

K95 with:
- a counterparty `{"code": "GFT2", "role": "gift_giver"}` added after GFT1;
- K95-103 (2024-02-10, 30,000.00) and K95-113 (2024-10-14, 64,000.00) changed to `gift_received`, GFT2.

GFT1 keeps K95-107 (2024-04-02, by adjustment).

2024, exit 0. The gifts table body, in this order:

`| GFT2 | 94,000.00 | K95-103, K95-113 |`
`| GFT1 | 25,000.00 | K95-107 |`

Then `Gifts held in equity at the period end: 119,000.00 (not allocated to partners).` (25,000 + 94,000; 3150 was nil at 2023-12-31).

GFT2's first row comes before GFT1's, but its last row comes after GFT1's row. It is also second by code and second in the profile. So the order of first rows differs from:
- code order;
- profile order;
- last-row order;
- the reverse of the first-row order.

## E8. K95 period 2025, the profile records (mutant M07)

The K95-107 adjustment is a 2024 row, so the 2025 evidence index lists no adjustment. The whole table body, in this order:

`| Partner P1 | 1/2 from 2023-05-31 to 2026-12-31 | synthetic | 2026-11-04 |`
`| Partner P2 | 1/2 from 2023-05-31 to 2026-12-31 | synthetic | 2026-11-04 |`
`| Loan L1 | LND1, principal 250,000.00, received on 2023-05-31 | synthetic | 2026-11-04 |`
`| Asset FA1 | Loom (synthetic), cost 180,000.00, row K95-002, bought on 2023-06-05 | synthetic | 2026-11-04 |`

## E9. Attestation file faults (input errors, exit 1, stdout empty, `--out` not created)

Each item is checked in this order (set here): its keys, `signer`, `name`, `supplied_by`, `date`, and then whether the signer appears twice. Each case changes signer P1's item in the K95 2024 file of section 4:

| Change | stderr |
|---|---|
| `signer` a list `["P1"]` | `input error: attestation: signers[0].signer must be non-empty text` |
| `signer` an object `{"code": "P1"}` | `input error: attestation: signers[0].signer must be non-empty text` |
| `signer` `"  "` | `input error: attestation: signers[0].signer must be non-empty text` |
| `date` `2026-02-30` | `input error: attestation: signers[0].date must be a real date` |
| `supplied_by` `"   "` | `input error: attestation: signers[0].supplied_by must be non-empty text` |

The date check is the one `books_profile.py` uses: `YYYY-MM-DD` first (the message stays `must be YYYY-MM-DD`), then a real calendar date.

## E10. Equivalent mutants (Anthony's three, reasons checked by hand)

- **M04: the signers read at the period end instead of the start.** `books.check_shares` (B8) adds every entry's `from`, and the day after every `to`, as a test point. Any test point inside a period that is not a period start stops B8. So no partner entry starts or ends strictly inside a period, and the entries in force on the first and last day of every period are the same, in the same profile order. Checked against `books.py` lines 330 to 352 (2fe6c7f1).
- **M06: family support summed from any drawings account in the counterparty's entries.** `books.lines_for` posts a `funds_held_out` row as `2200:<code>` and, for any excess, the drawings of `drawings_partner`. It posts a `family_support` row to that drawings account only. Each such entry is a single row with one bank line, so it has no other `33n0` line. The two sums are equal.
- **M16: the opening balance dropped from the test for listing a family counterparty.** For the result to differ, a counterparty must have no row in the period, a held balance that is not nil at the start, and nil at the end. Moving `2200:<code>` from not nil to nil needs a line on it in the period. That line comes from a `funds_held_in` or `funds_held_out` row of that counterparty, which is then in the Rows list. So the case cannot happen.

## E11. Open for B8 (logged, not fixed in B5)

1. A pipe or a newline in an attestation name breaks the 7.3 table.
2. `--out` pointing at a file ends in a `FileExistsError` traceback.
3. In variant VT, P3 joins in 2025, yet the 2024 statement shows a P3 current account of 0.00 in part 3 (from B3) and a P3 row in 5.4.

## E12. Choices for Anthony

1. E1.2: each debt's figures come from its own account (ledger, `2500:<code>` or `2600:<code>`), not from `2600:<code>` for all.
2. E1.3: an estimate prints its 2600 balances with a leading minus (repaid to date), as part 3 does, rather than the owner's estimate less the amount repaid.
3. E1.3: "Repaid in the period" is principal only. For a supplier, the excess over the debt (F7) is not in it; the cash paid stays in the B3 supplier ledger.
4. E1.5: the JSON keys `opening_debts` appear only with an opening position, so K95's JSON is unchanged.
5. E1.6: part 3 prints `No loans.` on the same test as note 5.2.
6. The accounting policies (part 2) are unchanged. They have no line on opening debts. A line could be added, for example: "Debts owed when the books start are liabilities brought in at their confirmed amount; repayments reduce them and are not expenses."
7. E9: the order of the item checks, and the new message `must be a real date`.
