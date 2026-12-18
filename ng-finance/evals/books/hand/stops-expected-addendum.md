# Hand expectations, addendum: cases for the B2 mutation survivors

Written by hand by Claude on 2026-11-05, after the first mutation run of `books.py` and before any test for these cases exists. Four mutants survived (M01, M31, M32, M38); each needs a case K95 does not cover. Every case is one invented change to K95, made in memory. The K95 fixture (55c298ff), `books-expected.md` (2f76becf) and `stops-expected.md` (88b1f9a2) are not changed. Figures below are worked by hand from `books-expected.md` sections 4, 10 and 13.

## X1 (M01: a negative amount just below nil)

Change: K95-020 `credit` -0.01.
Expected: stop B10, ref `K95-020.credit`, detail `an amount is negative`.

## X2 (M31: entries numbered by date-time, ties by row id, not by input order)

Change: K95-017 `trans_date` 2023-11-07 10:00:00 (same as K95-016); K95-017 moved before K95-016 in the input; balances follow the new statement order: K95-017 `balance` 25407.51, K95-016 `balance` 15407.51.
Expected: no stop. J23-19 rows [K95-016], Dr 3310 10,000.00, Cr 1010. J23-20 rows [K95-017], Dr 3320 10,000.00, Cr 1010. The month-end tie-out still passes (BK1 2023-11-30: 15,407.51; the last row in statement order is K95-016).

## X3 (M32: funds held not nil at a period end)

Change: K95-110 `category` family_support (FAM1, drawings partner P1).
Working: K95-110 52,000.00 all goes to 3310 (nothing cleared from 2200:FAM1, no F2). 2200:FAM1 at 2024-12-31: Cr 40,000.00 (K95-109). 3310 before closing: 52,000.00 + 15,000.00 = Dr 67,000.00.
Expected: 2024 trial balance 2200 Cr 40,000.00, 3310 Dr 67,000.00; totals Dr 429,000.00 - 27,000.00 + 67,000.00 = 469,000.00 and Cr 429,000.00 + 40,000.00 = 469,000.00. 2025 trial balance 2200 Cr 40,000.00. 2024 flags: F4, F1, F5 (no F2).

## X4 (M38: a loss period)

Change: K95-201 `category` uncategorized, `counterparty` null.
Working, 2025: income nil; expenses 5000 35,000.00, 6100 50.00, 6200 30,000.00 = 65,050.00; loss 65,050.00; each partner 1/2 = 32,525.00.
Expected:
- C25-1: Dr 3900 65,050.00; Cr 5000 35,000.00, 6100 50.00, 6200 30,000.00; amount 65,050.00.
- C25-2: Dr 3210 32,525.00, 3220 32,525.00; Cr 3900 65,050.00; amount 65,050.00.
- 2025 flags: `F3 Suspense not nil at the period end: 90,000.00, rows K95-201`, then F5.
- 2027 F3: `Suspense not nil at the period end: 108,000.00, rows K95-201, K95-403` (90,000.00 + 18,000.00).

## X5 (M38: a period with no income or expense)

Change: K95-301, K95-302 and K95-351 `category` uncategorized; K95-301 `counterparty` null.
Working, 2026: no income or expense account moves; 2300 takes Cr 120,000.00, Dr 50.00, Dr 2,000.00 = Cr 117,950.00.
Expected: C26-1 no lines, amount 0.00; C26-2 no lines, amount 0.00; C26-3 as in `books-expected.md` (Dr 3210 20,000.00, 3220 20,000.00; Cr 3310 20,000.00, 3320 20,000.00). 2026 trial balance 2300 Cr 117,950.00.
