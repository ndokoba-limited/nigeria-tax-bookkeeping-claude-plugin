# Hand oracle addendum: B3, a confirmed supplier debt still owing at a period end (Step 5.5, job B3)

Worked by hand by Claude on 2026-11-05, after Anthony's B3 review and before the test that reads it. Synthetic data only, with invented codes and amounts. `b3-expected.md` (7d1f121a62f370f1742acafca5bd6e1b4044aced7741965897afe5a11b25dc2b) is not changed; this file adds one case to it.

Anthony's review found the gap. No test checked the "Opening creditors" line of the statement of financial position at a non-zero balance, that is, with a confirmed supplier debt still owing at a period end. In runs A to C2, 2500 is nil at both period ends.

## 1. The variant (K92 run A, changed in memory)

One change to `K92-run-a.json`: OD4 (SUP1, confirmed) `amount` 40,000 (it was 20,000). Rows, other opening debts and everything else are as in run A.

## 2. Workings

- **Opening entry O24-1:**
  - Dr 1010 40,000.00 and Dr 3160 142,000.00;
  - Cr 2111 30,000.00, 2112 100,000.00, 2113 12,000.00 and 2500:SUP1 40,000.00;
  - amount 182,000.00. The debts are 30,000 + 100,000 + 12,000 + 40,000 = 182,000, and 3160 is 182,000 - 40,000 = 142,000.
- **2500:SUP1:**
  - K92-004 (15,000) clears 15,000, which leaves 25,000.
  - K92-007 (8,000) clears 8,000, which leaves 17,000. There is no excess, so no F7.
  - At 2024-12-31 the balance is Cr 17,000.00.
  - K92-104 (2025, 9,000) clears 9,000, which leaves Cr 8,000.00 at 2025-12-31. There is no excess, so no F7.
- **Profit:**
  - In 2024, purchases (5000) is nil, because the 3,000 that run A posted from K92-007 now clears the debt. Profit is 35,450 + 3,000 = 38,450.00, or 19,225.00 each.
  - In 2025, purchases is nil, because K92-104 clears the debt. Profit is 49,450 + 9,000 = 58,450.00, or 29,225.00 each.
- **Total expenses:** 14,550 - 3,000 = 11,550.00 (2024) and 10,550 - 9,000 = 1,550.00 (2025).

## 3. Expected: statement of financial position

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| **Total assets** (BK1 + BK2) | **34,950.00** | **41,900.00** |
| Opening debt OD1 (IND1) | 22,000.00 | 10,000.00 |
| Opening debt OD2 (BNK1) | 79,500.00 | 56,000.00 |
| Opening debt OD3 (APP1) | 6,000.00 | 3,000.00 |
| Opening debt OD5 (CHR1) | 0.00 | 0.00 |
| Funds held for others | 0.00 | 0.00 |
| Suspense | -6,000.00 | -6,000.00 |
| Reversals clearing | 0.00 | 0.00 |
| Opening creditors | 17,000.00 | 8,000.00 |
| Repaid, opening balance not supplied | -5,000.00 | -9,000.00 |
| **Total liabilities** | **113,500.00** | **62,000.00** |
| **Net assets** | **-78,550.00** | **-20,100.00** |
| Gifts received | 25,000.00 | 25,000.00 |
| Opening balance, not yet attributed | -142,000.00 | -142,000.00 |
| P1 current account | 19,225.00 | 48,450.00 |
| P2 current account | 19,225.00 | 48,450.00 |
| **Total equity** | **-78,550.00** | **-20,100.00** |

Additions by hand:
- **Liabilities 2024:** 22,000 + 79,500 + 6,000 + 17,000 - 6,000 - 5,000 = 113,500.
- **Liabilities 2025:** 10,000 + 56,000 + 3,000 + 8,000 - 6,000 - 9,000 = 62,000.
- **Equity 2024:** 25,000 - 142,000 + 19,225 + 19,225 = -78,550.
- **Equity 2025:** 25,000 - 142,000 + 48,450 + 48,450 = -20,100.

The check: 113,500 - 78,550 = 34,950 and 62,000 - 20,100 = 41,900. No rounding line.

## 4. Expected: the rest of the run

| Item | 2024 | 2025 |
|---|---|---|
| Purchases and cost of sales | 0.00 | 0.00 |
| Total expenses | 11,550.00 | 1,550.00 |
| Cash-basis profit | 38,450.00 | 58,450.00 |
| Cash flow Operating | 7,050.00 | 50.00 |
| Cash flow Opening creditors | 23,000.00 | 9,000.00 |
| Cash flow closing cash | 34,950.00 | 41,900.00 |

Cash-flow workings:
- **Operating:** 2024 is 7,000 (rent) + 50; 2025 is 50.
- **Opening creditors:** 2024 is 15,000 + 8,000; 2025 is 9,000.
- **Check:** Operating plus interest equals total expenses: 7,050 + 4,500 = 11,550 and 50 + 1,500 = 1,550.

Flags:
- No F7 in either period.
- F6 in both periods: `Opening balance not yet attributed: deficit of 142,000.00 (the debts exceed the cash), for the accountant`.
- The supplier ledger is as run A (SUP1: K92-004 15,000.00, K92-007 8,000.00 in 2024; K92-104 9,000.00 in 2025), at full cash.
- The clarification list is as run A (`b3-expected.md` 4.6, 6 rows).
