# Hand calculation, revision 1: opening position (Step 5.5, job B2b)

Calculated by hand by Claude on 2026-11-05, after Anthony's acceptance of phase 1 and before any phase 2 code. Synthetic data only (K92, Savanna Clayworks (synthetic)), with invented codes and invented amounts. Nothing here comes from the B11 acceptance case.

This file amends `opening-expected.md` (sha256 8583e7b089643512289a52431c97060e664440de9870988b6f56470ee92546f7), which stays as it is. Phase 2 tests read the F6 wording, the supplier-estimate rule, run C and the stop details from this file, and everything else from the original.

## 0. What this file overrides

| Original section | Overridden by | Change |
|---|---|---|
| 3, F6 row | 1 | F6 wording: deficit or surplus, no bare negative |
| 3, F7 row | 2.3 | F7 gains a second wording, for a supplier on an estimate |
| 3, order line | 3.1 | the row flags are grouped by code, as 5.8 lists them |
| 5.8 and 6.5, the F6 texts | 7 | full flag text for every run |
| 7, V16 | 2 and 8 | V16 removed: a supplier estimate no longer stops |
| 7, V24, the F6 text | 7 | F6 wording |
| 7, Detail column | 8 | the exact detail strings |
| 9.3 item 6 | 2 | Anthony's ruling of 2026-11-05 |
| 9.3 item 8, for F6 only | 1 | F6 no longer prints a signed figure; F3 and F8 are unchanged |

The original's sections 1, 2, 4, 5 (except the F6 texts in 5.8), 6 (except the F6 texts in 6.5), 8, 9.1, 9.2 and 10 stand. The B4 and B7 Reason wording is in its 9.2.

## 1. F6 wording (Anthony, 2026-11-05)

The amount is the 3160 balance after the period's closing entries (3160 is not closed), printed without a sign.

| 3160 balance | F6 text |
|---|---|
| Dr (the debts exceed the cash) | `Opening balance not yet attributed: deficit of <x> (the debts exceed the cash), for the accountant` |
| Cr (the cash exceeds the debts) | `Opening balance not yet attributed: surplus of <x> (the cash exceeds the debts), for the accountant` |
| nil | no F6 |

F3 keeps its wording (a signed figure).

## 2. Supplier on an estimate (Anthony, 2026-11-05; replaces V16 and 9.3 item 6)

### 2.1 Rule 2.6b

A supplier opening debt may be `estimate` (amount null, `owner_estimate` given). It does not stop. A payment to the supplier (a debit row in one of the seven categories of rule 2.6, with the supplier as counterparty) posts as follows:

1. While the total posted to `2600:<code>` is below the owner's estimate, the payment posts to `2600:<code>` up to the estimate.
2. The part above the estimate posts to the account of the row's own category (5000 for `purchases`, 6300 for `transport`, and so on), and raises F7 in its estimate wording (2.3).
3. Once the total posted to `2600:<code>` equals the estimate, later payments post as normal, with no flag.
4. F8 is raised in every period for the item, as for a lender estimate.
5. The supplier's payment rows (all of them, also those after the estimate is reached) are listed on the clarification list with reason E (`clarification-expected-r1.md`).

The cap is cumulative over all periods. A credit row from the supplier (a refund) posts as normal, for a confirmed debt and for an estimate **(set here)**.

### 2.2 When the figure is confirmed

The item becomes `confirmed` with its `amount`, and the books are re-run. Rule 2.6 then applies: the amount is in the opening entry, Cr `2500:<code>`, and payments clear it first. Run C2 (section 6) shows this.

### 2.3 F7 wordings

| Debt | F7 text |
|---|---|
| confirmed (unchanged) | `Supplier payment above the opening balance owed: row <row_id>, <excess> posted to <account>` |
| estimate (new) | `Supplier payment above the opening estimate: row <row_id>, <excess> posted to <account>` |

F7 is raised only when one row both posts to 2500 or 2600 and has an excess.

## 3. Points read from the accepted file, written down for phase 2 (set here)

1. **Flag order in a period:** F4; then the row flags grouped by code, F1, then F2, then F7, each group in posting order; then F3, F5, F6; then F8 in `opening_debts` order. This is how 5.8 lists them (F1 K92-052 and K92-053 before F7 K92-007, although K92-007 posted first). For K95 the order is unchanged.
2. **Opening entry lines:** the debit lines are the bank ledgers in `accounts` order, then 3160 when it is a debit. The credit lines are the debts in account-code order, then 3160 when it is a credit. That gives 5.1 and 6.1. When 3160 is nil it has no line (V26).
3. **O entry numbers:** O entries are numbered within their period, `O<yy>-1`, `O<yy>-2`, ..., in date order, the commencement entry first. They are listed at the start of the period's journal, before the J entries, and do not change the J numbers. An account opened in a later period with a non-zero `opening_balance` gets `O<yy>-1` of that period.
4. **F8 rows:** the rows whose principal (lender) or payment (supplier) was posted to `2600:<code>`, to date over all periods. When there are none, the text ends `repaid to date 0.00 (no rows)`.
5. **Creditor table output.** Each period of the books JSON has a `creditors` list, only when the run has an opening position. It has one object per `opening_debts` item, in list order, with these keys:

   | Key | Value |
   |---|---|
   | `id`, `counterparty`, `basis` | as in the profile |
   | `account` | the ledger (lender, confirmed), `2500:<code>` (supplier, confirmed) or `2600:<code>` (estimate) |
   | `owner_estimate` | the figure, or null |
   | `opening` | confirmed: the balance owed after the period's O entries; estimate: null |
   | `paid` | the full cash amount of the period's rows that posted to `account`. A supplier payment after the debt or estimate is used up is not counted |
   | `interest` | lender: the supplied interest of those rows; supplier: null |
   | `interest_not_supplied` | lender: the row ids with no split (F1); supplier: an empty list |
   | `principal` | the amount posted to `account` in the period |
   | `excess` | supplier: the part posted to the category account (F7); lender: null |
   | `still_owed` | confirmed: the balance owed at the period end; estimate: null |
   | `repaid_to_date` | estimate: the `2600:<code>` balance at the period end; confirmed: null |
   | `estimate_still_owed` | estimate: `owner_estimate` less `repaid_to_date`; confirmed: null |
   | `rows` | the row ids counted in `paid` |

   Every amount is a money object (`text`, `exact`), as elsewhere in the books JSON.
6. **Stop details:** the exact detail strings are in section 8. Text in brackets in the original's Detail column for V17 was a working note; the detail is S42's.

## 4. Run C (a changed copy of run A: a second supplier on an estimate)

### 4.1 Profile changes from run A

- `counterparties` gains `{code SUP2, role supplier}` (last in the list).
- `opening_debts` gains OD6, last in the list: `{id OD6, counterparty SUP2, opening_basis estimate, amount null, owner_estimate 10,000}`, with no `ledger` and no `repayments`.
- Everything else is as in run A. OD5 (CHR1) stays an estimate, and K92-009 stays in suspense.

### 4.2 Row changes from run A (all on BK2)

| id | account | trans_date | remarks | debit | credit | balance | category | counterparty | Placed after |
|---|---|---|---|---|---|---|---|---|---|
| K92-054 | BK2 | 2024-07-10 12:00:00 | Payment for mugs CUS1 (synthetic) | 0 | 15,500 | 21,500 | customer_income | CUS1 | K92-052 |
| K92-055 | BK2 | 2024-07-15 18:00:00 | Firewood SUP2 (synthetic) | 6,000 | 0 | 15,500 | purchases | SUP2 | K92-054 |
| K92-056 | BK2 | 2024-10-20 18:00:00 | Kiln transport SUP2 (synthetic) | 7,000 | 0 | 6,500 | transport | SUP2 | K92-053 |
| K92-152 | BK2 | 2025-05-12 18:00:00 | Firewood SUP2 (synthetic) | 2,500 | 0 | 4,000 | purchases | SUP2 | K92-104 |

K92-053's balance becomes 13,500 (it was 4,000). K92-151's stays 1,000. The BK2 chain: 10,000 (K92-051), 6,000 (052), 21,500 (054), 15,500 (055), 13,500 (053), 6,500 (056), 4,000 (152), 1,000 (151). The rows' `reference`, `beneficiary` and `source` follow the rule in 4.4.

### 4.3 What the SUP2 payments show

| Row | Paid | Posted to 2600:SUP2 before | Room under the 10,000 estimate | To 2600:SUP2 | Excess | Case |
|---|---|---|---|---|---|---|
| K92-055 | 6,000.00 | 0.00 | 10,000.00 | 6,000.00 | 0.00 | fully inside the estimate |
| K92-056 | 7,000.00 | 6,000.00 | 4,000.00 | 4,000.00 | 3,000.00 to 6300 (transport), F7 | crosses the estimate |
| K92-152 | 2,500.00 | 10,000.00 | 0.00 | 0.00 | none; 2,500.00 to 5000 as normal, no flag | after the estimate |

### 4.4 Fixture text fields (all runs, set here)

For row `K92-<n>`: `reference` `K92-REF-<n>`, `beneficiary` `SYNTH-BEN-<n>`, `source` `SYNTH-SRC-<n>`. These fields are not used by the books.

## 5. Run C results

### 5.1 Journal, period 2024

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| O24-1 | opening | 1010 40,000.00; 3160 122,000.00 | 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; 2500:SUP1 20,000.00 | 162,000.00 |
| J24-01 | K92-001 | 1010 | 4000 | 50,000.00 |
| J24-02 | K92-002 | 2112 10,000.00; 6800 2,500.00 | 1010 | 12,500.00 |
| J24-03 | K92-003 | 2111 | 1010 | 8,000.00 |
| J24-04 | K92-004 | 2500:SUP1 | 1010 | 15,000.00 |
| J24-05 | K92-005 | 1010 | 3150 | 25,000.00 |
| J24-06 | K92-006 | 2600:CHR1 | 1010 | 5,000.00 |
| J24-07 | K92-007 | 2500:SUP1 5,000.00; 5000 3,000.00 | 1010 | 8,000.00 |
| J24-08 | K92-008, K92-051 | 1020 | 1010 | 10,000.00 |
| J24-09 | K92-052 | 2113 | 1020 | 4,000.00 |
| J24-10 | K92-054 | 1020 | 4000 | 15,500.00 |
| J24-11 | K92-055 | 2600:SUP2 | 1020 | 6,000.00 |
| J24-12 | K92-053 | 2113 | 1020 | 2,000.00 |
| J24-13 | K92-009 | 2300 | 1010 | 6,000.00 |
| J24-14 | K92-010 | 6200 | 1010 | 7,000.00 |
| J24-15 | K92-056 | 2600:SUP2 4,000.00; 6300 3,000.00 | 1020 | 7,000.00 |
| J24-16 | K92-011 | 2112 10,500.00; 6800 2,000.00 | 1010 | 12,500.00 |
| J24-17 | K92-012 | 6100 | 1010 | 50.00 |
| C24-1 | close | 4000 65,500.00 | 5000 3,000.00; 6100 50.00; 6200 7,000.00; 6300 3,000.00; 6800 4,500.00; 3900 47,950.00 | 65,500.00 |
| C24-2 | share | 3900 47,950.00 | 3210 23,975.00; 3220 23,975.00 | 47,950.00 |
| C24-3 | drawings | none (no drawings) | | 0.00 |

O24-1 is the same as run A's: the estimate OD6 is not posted.

### 5.2 Journal, period 2025

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J25-01 | K92-101 | 1010 | 4000 | 60,000.00 |
| J25-02 | K92-102 | 2600:CHR1 | 1010 | 4,000.00 |
| J25-03 | K92-103 | 2111 | 1010 | 12,000.00 |
| J25-04 | K92-104 | 5000 | 1010 | 9,000.00 |
| J25-05 | K92-152 | 5000 | 1020 | 2,500.00 |
| J25-06 | K92-151 | 2113 | 1020 | 3,000.00 |
| J25-07 | K92-105 | 2112 23,500.00; 6800 1,500.00 | 1010 | 25,000.00 |
| J25-08 | K92-106 | 6100 | 1010 | 50.00 |
| C25-1 | close | 4000 60,000.00 | 5000 11,500.00; 6100 50.00; 6800 1,500.00; 3900 46,950.00 | 60,000.00 |
| C25-2 | share | 3900 46,950.00 | 3210 23,475.00; 3220 23,475.00 | 46,950.00 |
| C25-3 | drawings | none (no drawings) | | 0.00 |

### 5.3 Trial balance (before closing entries)

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1010 BK1 | 30,950.00 | | 40,900.00 | |
| 1020 BK2 | 6,500.00 | | 1,000.00 | |
| 1500 Fixed assets | 0.00 | | 0.00 | |
| 2111 Opening debt OD1 (IND1) | | 22,000.00 | | 10,000.00 |
| 2112 Opening debt OD2 (BNK1) | | 79,500.00 | | 56,000.00 |
| 2113 Opening debt OD3 (APP1) | | 6,000.00 | | 3,000.00 |
| 2114 Opening debt OD5 (CHR1) | | 0.00 | | 0.00 |
| 2200 Funds held | | 0.00 | | 0.00 |
| 2300 Suspense | 6,000.00 | | 6,000.00 | |
| 2400 Reversals clearing | | 0.00 | | 0.00 |
| 2500 Opening creditors | | 0.00 | | 0.00 |
| 2600 Repaid, opening balance not supplied | 15,000.00 | | 19,000.00 | |
| 3150 Gifts received | | 25,000.00 | | 25,000.00 |
| 3160 Opening balance, not yet attributed | 122,000.00 | | 122,000.00 | |
| 3210 P1 current (opening) | | 0.00 | | 23,975.00 |
| 3220 P2 current (opening) | | 0.00 | | 23,975.00 |
| 4000 Sales | | 65,500.00 | | 60,000.00 |
| 5000 Purchases | 3,000.00 | | 11,500.00 | |
| 6100 Bank charges | 50.00 | | 50.00 | |
| 6200 Rent | 7,000.00 | | | |
| 6300 Transport | 3,000.00 | | | |
| 6800 Interest paid | 4,500.00 | | 1,500.00 | |
| **Total** | **198,000.00** | **198,000.00** | **201,950.00** | **201,950.00** |

Additions by hand:
- **2024:**
  - Dr: 30,950 + 6,500 + 6,000 + 15,000 + 122,000 + 3,000 + 50 + 7,000 + 3,000 + 4,500 = 198,000.
  - Cr: 22,000 + 79,500 + 6,000 + 25,000 + 65,500 = 198,000.
- **2025:**
  - Dr: 40,900 + 1,000 + 6,000 + 19,000 + 122,000 + 11,500 + 50 + 1,500 = 201,950.
  - Cr: 10,000 + 56,000 + 3,000 + 25,000 + 23,975 + 23,975 + 60,000 = 201,950.

Workings:
- **2600:** CHR1 5,000 + SUP2 (6,000 + 4,000) = 15,000 at 2024; CHR1 9,000 + SUP2 10,000 = 19,000 at 2025.
- **BK2:** 10,000 - 4,000 + 15,500 - 6,000 - 2,000 - 7,000 = 6,500; then 6,500 - 2,500 - 3,000 = 1,000.
- **BK1:** as run A (no BK1 row changes).

### 5.4 Creditor table

| Period | id | Creditor | Basis | Opening (period start) | Paid in period (cash) | of which interest | Principal repaid | Still owed (period end) |
|---|---|---|---|---|---|---|---|---|
| 2024 | OD1 | IND1 | confirmed | 30,000.00 | 8,000.00 | 0.00 | 8,000.00 | 22,000.00 |
| 2024 | OD2 | BNK1 | confirmed | 100,000.00 | 25,000.00 | 4,500.00 | 20,500.00 | 79,500.00 |
| 2024 | OD3 | APP1 | confirmed | 12,000.00 | 6,000.00 | not supplied (F1) | 6,000.00 | 6,000.00 |
| 2024 | OD4 | SUP1 | confirmed | 20,000.00 | 23,000.00 | | 20,000.00 (3,000.00 to purchases, F7) | 0.00 |
| 2024 | OD5 | CHR1 | estimate | memo: owner's estimate 15,000.00 | 5,000.00 | 0.00 | 5,000.00 to 2600:CHR1 | memo: 10,000.00 would still be owed (owner's estimate, not confirmed) |
| 2024 | OD6 | SUP2 | estimate | memo: owner's estimate 10,000.00 | 13,000.00 | | 10,000.00 to 2600:SUP2 (3,000.00 to 6300, F7) | memo: 0.00 would still be owed (owner's estimate, not confirmed) |
| 2025 | OD1 | IND1 | confirmed | 22,000.00 | 12,000.00 | 0.00 | 12,000.00 | 10,000.00 |
| 2025 | OD2 | BNK1 | confirmed | 79,500.00 | 25,000.00 | 1,500.00 | 23,500.00 | 56,000.00 |
| 2025 | OD3 | APP1 | confirmed | 6,000.00 | 3,000.00 | not supplied (F1) | 3,000.00 | 3,000.00 |
| 2025 | OD4 | SUP1 | confirmed | 0.00 | 0.00 (K92-104 9,000.00 is a new purchase) | | 0.00 | 0.00 |
| 2025 | OD5 | CHR1 | estimate | memo: owner's estimate 15,000.00 | 4,000.00 | 0.00 | 4,000.00 to 2600:CHR1 | memo: repaid to date 9,000.00; 6,000.00 would still be owed (owner's estimate, not confirmed) |
| 2025 | OD6 | SUP2 | estimate | memo: owner's estimate 10,000.00 | 0.00 (K92-152 2,500.00 is a new purchase) | | 0.00 | memo: repaid to date 10,000.00; 0.00 would still be owed (owner's estimate, not confirmed) |

### 5.5 Profit and loss, partner shares

| Line | 2024 | 2025 |
|---|---|---|
| Sales and customer income | 65,500.00 | 60,000.00 |
| Purchases | 3,000.00 | 11,500.00 |
| Bank charges | 50.00 | 50.00 |
| Rent | 7,000.00 | 0.00 |
| Transport | 3,000.00 | 0.00 |
| Interest paid | 4,500.00 | 1,500.00 |
| **Total expenses** | **17,550.00** | **13,050.00** |
| **Cash-basis profit** | **47,950.00** | **46,950.00** |
| P1 (1/2) | 23,975.00 | 23,475.00 |
| P2 (1/2) | 23,975.00 | 23,475.00 |

The 10,000.00 posted to 2600:SUP2 is not an expense. Only the 3,000.00 above the estimate (K92-056) and the payment after it (K92-152, 2,500.00) are.

### 5.6 Statement of financial position (after closing)

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| **Total assets** (BK1 + BK2) | **37,450.00** | **41,900.00** |
| Opening debts OD1, OD2, OD3 | 22,000.00; 79,500.00; 6,000.00 | 10,000.00; 56,000.00; 3,000.00 |
| Opening creditors | 0.00 | 0.00 |
| Suspense | -6,000.00 | -6,000.00 |
| Repaid, opening balance not supplied (CHR1 and SUP2) | -15,000.00 | -19,000.00 |
| **Total liabilities** | **86,500.00** | **44,000.00** |
| Gifts received | 25,000.00 | 25,000.00 |
| Opening balance, not yet attributed | -122,000.00 | -122,000.00 |
| P1 current; P2 current | 23,975.00; 23,975.00 | 47,450.00; 47,450.00 |
| **Total equity** | **-49,050.00** | **-2,100.00** |
| **Liabilities plus equity** | **37,450.00** | **41,900.00** |

The check: 86,500 - 49,050 = 37,450 and 44,000 - 2,100 = 41,900.

### 5.7 Month-end tie-out

BK1 is as in the original's 5.9 (22 month ends). BK2:

| Account | Month end | Balance |
|---|---|---|
| BK2 | 2024-03 to 2024-05 | 0.00 |
| | 2024-06 | 10,000.00 |
| | 2024-07 | 15,500.00 |
| | 2024-08, 2024-09 | 13,500.00 |
| | 2024-10 to 2025-04 | 6,500.00 |
| | 2025-05 | 4,000.00 |
| | 2025-06 to 2025-12 | 1,000.00 |

That makes 44 checks in all.

## 6. Run C2 (the re-run once OD6 is confirmed)

### 6.1 Profile change from run C

OD6 becomes `opening_basis` confirmed, `amount` 12,000, `owner_estimate` 10,000 (kept as history). There is no other change, so OD5 stays an estimate.

### 6.2 Journal, period 2024

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| O24-1 | opening | 1010 40,000.00; 3160 134,000.00 | 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; 2500:SUP1 20,000.00; 2500:SUP2 12,000.00 | 174,000.00 |
| J24-01 | K92-001 | 1010 | 4000 | 50,000.00 |
| J24-02 | K92-002 | 2112 10,000.00; 6800 2,500.00 | 1010 | 12,500.00 |
| J24-03 | K92-003 | 2111 | 1010 | 8,000.00 |
| J24-04 | K92-004 | 2500:SUP1 | 1010 | 15,000.00 |
| J24-05 | K92-005 | 1010 | 3150 | 25,000.00 |
| J24-06 | K92-006 | 2600:CHR1 | 1010 | 5,000.00 |
| J24-07 | K92-007 | 2500:SUP1 5,000.00; 5000 3,000.00 | 1010 | 8,000.00 |
| J24-08 | K92-008, K92-051 | 1020 | 1010 | 10,000.00 |
| J24-09 | K92-052 | 2113 | 1020 | 4,000.00 |
| J24-10 | K92-054 | 1020 | 4000 | 15,500.00 |
| J24-11 | K92-055 | 2500:SUP2 | 1020 | 6,000.00 |
| J24-12 | K92-053 | 2113 | 1020 | 2,000.00 |
| J24-13 | K92-009 | 2300 | 1010 | 6,000.00 |
| J24-14 | K92-010 | 6200 | 1010 | 7,000.00 |
| J24-15 | K92-056 | 2500:SUP2 6,000.00; 6300 1,000.00 | 1020 | 7,000.00 |
| J24-16 | K92-011 | 2112 10,500.00; 6800 2,000.00 | 1010 | 12,500.00 |
| J24-17 | K92-012 | 6100 | 1010 | 50.00 |
| C24-1 | close | 4000 65,500.00 | 5000 3,000.00; 6100 50.00; 6200 7,000.00; 6300 1,000.00; 6800 4,500.00; 3900 49,950.00 | 65,500.00 |
| C24-2 | share | 3900 49,950.00 | 3210 24,975.00; 3220 24,975.00 | 49,950.00 |
| C24-3 | drawings | none (no drawings) | | 0.00 |

Working:
- **O24-1:** the debts are 162,000 + 12,000 = 174,000, and 3160 is 174,000 - 40,000 = 134,000.
- **K92-055:** clears 6,000 of 2500:SUP2, which leaves 6,000.
- **K92-056 (7,000):** clears the last 6,000, and the excess of 1,000 goes to 6300 (F7, confirmed wording).

### 6.3 Journal, period 2025

As run C, 5.2, entry for entry: J25-01 to J25-08, C25-1 (3900 46,950.00), C25-2 (3210 and 3220 23,475.00 each) and C25-3 nil. K92-152 is a new purchase, Dr 5000 2,500.00, because 2500:SUP2 is nil.

### 6.4 Trial balance (before closing entries)

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1010 BK1 | 30,950.00 | | 40,900.00 | |
| 1020 BK2 | 6,500.00 | | 1,000.00 | |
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
| 3160 Opening balance, not yet attributed | 134,000.00 | | 134,000.00 | |
| 3210 P1 current (opening) | | 0.00 | | 24,975.00 |
| 3220 P2 current (opening) | | 0.00 | | 24,975.00 |
| 4000 Sales | | 65,500.00 | | 60,000.00 |
| 5000 Purchases | 3,000.00 | | 11,500.00 | |
| 6100 Bank charges | 50.00 | | 50.00 | |
| 6200 Rent | 7,000.00 | | | |
| 6300 Transport | 1,000.00 | | | |
| 6800 Interest paid | 4,500.00 | | 1,500.00 | |
| **Total** | **198,000.00** | **198,000.00** | **203,950.00** | **203,950.00** |

Additions by hand:
- **2024:**
  - Dr: 30,950 + 6,500 + 6,000 + 5,000 + 134,000 + 3,000 + 50 + 7,000 + 1,000 + 4,500 = 198,000.
  - Cr: 22,000 + 79,500 + 6,000 + 25,000 + 65,500 = 198,000.
- **2025:**
  - Dr: 40,900 + 1,000 + 6,000 + 9,000 + 134,000 + 11,500 + 50 + 1,500 = 203,950.
  - Cr: 10,000 + 56,000 + 3,000 + 25,000 + 24,975 + 24,975 + 60,000 = 203,950.

### 6.5 Creditor table

The rows for OD1 to OD5 are as in run C (5.4). OD6 is now:

| Period | id | Creditor | Basis | Opening (period start) | Paid in period (cash) | of which interest | Principal repaid | Still owed (period end) |
|---|---|---|---|---|---|---|---|---|
| 2024 | OD6 | SUP2 | confirmed (owner's earlier estimate 10,000.00) | 12,000.00 | 13,000.00 | | 12,000.00 (1,000.00 to 6300, F7) | 0.00 |
| 2025 | OD6 | SUP2 | confirmed (owner's earlier estimate 10,000.00) | 0.00 | 0.00 (K92-152 2,500.00 is a new purchase) | | 0.00 | 0.00 |

### 6.6 Profit and loss, statement of financial position

| Line | 2024 | 2025 |
|---|---|---|
| Total expenses | 15,550.00 (6300 is 1,000.00) | 13,050.00 |
| Cash-basis profit | 49,950.00 | 46,950.00 |
| P1 and P2 (1/2 each) | 24,975.00 each | 23,475.00 each |
| Total assets | 37,450.00 | 41,900.00 |
| Total liabilities (22,000 + 79,500 + 6,000 - 6,000 - 5,000; then 10,000 + 56,000 + 3,000 - 6,000 - 9,000) | 96,500.00 | 54,000.00 |
| Total equity (25,000 - 134,000 + 49,950; then + 46,950) | -59,050.00 | -12,100.00 |
| Liabilities plus equity | 37,450.00 | 41,900.00 |

The tie-out is as in run C (5.7): bank postings do not change.

**Run C to run C2 check:**
- 3160 moves by exactly the confirmed 12,000.00 (122,000 to 134,000).
- The 10,000.00 held in 2600:SUP2 becomes payments on 2500:SUP2.
- The excess on K92-056 falls from 3,000.00 to 1,000.00, so the 2024 profit rises by 2,000.00 (47,950 to 49,950).
- At 2024:
  - liabilities rise by 10,000.00 (86,500 to 96,500), which is 2600:SUP2 of -10,000 cleared;
  - equity falls by 10,000.00 (-49,050 to -59,050), which is -12,000 on 3160 and +2,000 of profit.
- At 2025:
  - liabilities rise by 10,000.00 (44,000 to 54,000);
  - equity falls by 10,000.00 (-2,100 to -12,100).

## 7. Full flag text, every run (overrides the F6 texts of the original's 5.8 and 6.5)

Run A, 2024:
- `F1 Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal`
- `F1 Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal`
- `F7 Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 5,000.00 (rows K92-006)`

Run A, 2025:
- `F1 Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 9,000.00 (rows K92-006, K92-102)`

Run B, 2024:
- `F4 Adjustment applied: row K92-009, uncategorized to loan_repayment, supplied by synthetic on 2026-11-05`
- `F1 Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal`
- `F1 Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal`
- `F7 Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 135,000.00 (the debts exceed the cash), for the accountant`

Run B, 2025:
- `F1 Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 135,000.00 (the debts exceed the cash), for the accountant`

Run C, 2024:
- `F1 Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal`
- `F1 Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal`
- `F7 Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000`
- `F7 Supplier payment above the opening estimate: row K92-056, 3,000.00 posted to 6300`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 5,000.00 (rows K92-006)`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD6 SUP2, owner's estimate 10,000.00, repaid to date 10,000.00 (rows K92-055, K92-056)`

Run C, 2025:
- `F1 Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 9,000.00 (rows K92-006, K92-102)`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD6 SUP2, owner's estimate 10,000.00, repaid to date 10,000.00 (rows K92-055, K92-056)`

Run C2, 2024:
- `F1 Interest split not supplied: loan OD3, row K92-052, whole amount 4,000.00 treated as principal`
- `F1 Interest split not supplied: loan OD3, row K92-053, whole amount 2,000.00 treated as principal`
- `F7 Supplier payment above the opening balance owed: row K92-007, 3,000.00 posted to 5000`
- `F7 Supplier payment above the opening balance owed: row K92-056, 1,000.00 posted to 6300`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 134,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 5,000.00 (rows K92-006)`

Run C2, 2025:
- `F1 Interest split not supplied: loan OD3, row K92-151, whole amount 3,000.00 treated as principal`
- `F3 Suspense not nil at the period end: -6,000.00, rows K92-009`
- `F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`
- `F6 Opening balance not yet attributed: deficit of 134,000.00 (the debts exceed the cash), for the accountant`
- `F8 Opening amount is an estimate, to be confirmed with the creditor: OD5 CHR1, owner's estimate 15,000.00, repaid to date 9,000.00 (rows K92-006, K92-102)`

The F6 lines of V24, V25 and V26 are in section 8. Their other flags are as in run A.

## 8. Stop and no-stop cases (overrides the original's section 7 table; the changes are made to run A in memory)

| Case | Change | Result | Ref | Detail |
|---|---|---|---|---|
| V1 | BK1 `opening_balance` -100 | B10 | `books_profile.accounts[1].opening_balance` | `an amount is negative` |
| V2 | OD1 `amount` -1 | B10 | `books_profile.opening_debts[1].amount` | `an amount is negative` |
| V3 | OD3 `amount` 12,000.005 | B10 | `books_profile.opening_debts[3].amount` | `an amount is not a whole number of kobo` |
| V4 | OD5 `owner_estimate` -1 | B10 | `books_profile.opening_debts[5].owner_estimate` | `an amount is negative` |
| V5 | OD1 gains key `rate` | B1 | `books_profile.opening_debts[1].rate` | `a key the script does not know: 'rate'` |
| V6 | OD1 `opening_basis` "agreed" | B1 | `books_profile.opening_debts[1].opening_basis` | `must be confirmed or estimate` |
| V7 | OD1 `amount` null (confirmed) | B1 | `books_profile.opening_debts[1].amount` | `a confirmed opening debt needs an amount` |
| V8 | OD5 `amount` 15,000 (estimate) | B1 | `books_profile.opening_debts[5].amount` | `an estimate has amount null; the figure goes in owner_estimate` |
| V9 | OD5 without `owner_estimate` | B1 | `books_profile.opening_debts[5].owner_estimate` | `missing key 'owner_estimate' (an estimate needs one)` |
| V10 | a sixth item, a copy of OD1 (id OD1) | B1 | `books_profile.opening_debts[6]` | `'OD1' is listed twice` |
| V11 | OD1 `counterparty` "XX9" | B4 | `books_profile.opening_debts[1]` | `opening debt counterparty 'XX9' is not in books_profile.counterparties` |
| V12 | OD1 `counterparty` "CUS1" | B4 | `books_profile.opening_debts[1]` | `counterparty 'CUS1' has role customer; an opening debt needs lender or supplier` |
| V13 | OD1 without `ledger` | B4 | `books_profile.opening_debts[1]` | `a lender opening debt needs a ledger and repayments` |
| V14 | OD4 gains `ledger` "2115" | B4 | `books_profile.opening_debts[4]` | `a supplier opening debt takes no ledger or repayments` |
| V15 | a sixth item for IND1, id OD6, ledger 2115, repayments empty | B4 | `books_profile.opening_debts[6]` | `counterparty 'IND1' has more than one opening debt` |
| V17 | K92-103 debit 23,000 (balances as they are: B7 runs before B3) | B7 | `K92-103` | `principal repaid is above the balance owed` |
| V18 | OD2 repayment K92-002 interest 13,000 | B7 | `K92-002` | `repayment interest is above the repayment` |
| V19 | OD1 `repayments` gains `{row_id K92-001, interest 0}` | B7 | `K92-001` | `a repayment entry names a row that is not a loan_repayment from lender 'IND1'` |
| V20 | `loans` gains L1 (lender IND1, ledger 2120, principal 5,000, received_on 2024-03-01, repayments empty; no receipt row), and K92-003 is removed from OD1's repayments | B7 | `K92-003` | `lender 'IND1' has more than one loan and the repayment is listed on none` |
| V21 | OD2 (BNK1) removed from `opening_debts`; rows unchanged | B7 | `K92-002` | `no loan or opening debt for lender 'BNK1' in books_profile` |
| V22 | OD3 `ledger` "2112" (as OD2) | exit 1 | | `input error: two accounts, loans or opening debts share a ledger code` |
| V23 | OD3 `ledger` "2500" | exit 1 | | `input error: books_profile.opening_debts[3].ledger must be a 2100s code` |
| V24 | BK2 `opened` 2024-06-01, `opening_balance` 1,000; every BK2 balance +1,000 | no stop | | as the original's V24; F6 in both periods `Opening balance not yet attributed: deficit of 121,000.00 (the debts exceed the cash), for the accountant` |
| V25 | BK1 `opening_balance` 200,000; every BK1 balance +160,000 | no stop | | see below |
| V26 | BK1 `opening_balance` 162,000; every BK1 balance +122,000 | no stop | | see below |

V16 is removed: a supplier estimate is run C.

A receipt (`loan_received`) from a lender with no loan keeps the B2 detail `no loan for lender '<code>' in books_profile.loans` (S38). The V21 wording is for a repayment, whose pool includes opening debts.

V22: the B2 text `input error: two accounts or loans share a ledger code` is kept when the clash is between accounts and loans only (r1 C3 and C4). The V22 text is used when an opening-debt ledger is in the clash.

**V25 (3160 a credit):**
- O24-1: Dr 1010 200,000.00; Cr 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; 2500:SUP1 20,000.00; 3160 38,000.00. Amount 200,000.00. Working: 200,000 - 162,000 = 38,000 Cr.
- F6 in both periods: `Opening balance not yet attributed: surplus of 38,000.00 (the cash exceeds the debts), for the accountant`.
- Trial balance totals: 220,500.00 (2024) and 227,450.00 (2025) each side. Working:
  - 2024 Dr: 190,950 + 4,000 + 6,000 + 5,000 + 3,000 + 50 + 7,000 + 4,500 = 220,500.
  - 2024 Cr: 182,500 - 0 + 38,000 = 220,500 (run A's credits plus 3160).
  - 2025 Dr: 200,900 + 1,000 + 6,000 + 9,000 + 9,000 + 50 + 1,500 = 227,450.
  - 2025 Cr: 189,450 + 38,000 = 227,450.
- BK1 month ends: run A's figures plus 160,000.00 (2024-03 is 237,500.00).
- Profit and the other flags are as in run A.

**V26 (3160 nil):**
- O24-1: Dr 1010 162,000.00; Cr 2111 30,000.00; 2112 100,000.00; 2113 12,000.00; 2500:SUP1 20,000.00. Amount 162,000.00, with no 3160 line.
- No F6 in either period. 3160 is listed at 0.00 in the trial balance.
- Trial balance totals are as in run A: 182,500.00 and 189,450.00. Working:
  - 2024 Dr: 152,950 + 4,000 + 6,000 + 5,000 + 3,000 + 50 + 7,000 + 4,500 = 182,500.
  - 2025 Dr: 162,900 + 1,000 + 6,000 + 9,000 + 9,000 + 50 + 1,500 = 189,450.
- BK1 month ends: run A's figures plus 122,000.00.

## 9. K95 unchanged

Nothing in this file applies to K95, which has no opening position. The flag grouping (3.1) leaves K95's order as it is: its only period with two row flags (2024) has F1 K95-106 before F2 K95-110. The K95 stdout must stay 382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8. Fixture 55c298ff and `books-expected.md` 2f76becf are not touched.
