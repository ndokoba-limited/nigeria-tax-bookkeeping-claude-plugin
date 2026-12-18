# Hand expectations, B2 revision 1 (Anthony's review of 2026-11-05)

Written by hand by Claude on 2026-11-05, before any code or test change for revision 1. Every case is an invented change to K95, made in memory. The K95 fixture (55c298ff), `books-expected.md` (2f76becf), `stops-expected.md` (88b1f9a2) and `stops-expected-addendum.md` (528149fe) are not changed; no case in them changes its expected result.

## 1. Amended final wording (same style as `books-expected.md` section 5)

Two Reason lines gain the new alternatives. All other codes keep the section 5 wording.

| Order | Code | Reason (final wording, revision 1) | Ref |
|---|---|---|---|
| 7 | B4 | a row cannot be mapped: its category has no account for its side, its counterparty is unknown or has the wrong role, a required counterparty is missing, a fixed-asset row has no asset entry or its amount differs from the cost, an asset entry names a row that does not exist or is not a fixed-asset purchase, or an adjustment names a row that does not exist | the row id |
| 8 | B7 | a loan row has no loan for its lender in the schedule, a loan received differs from the schedule principal or is received a second time, a repayment's interest is above the repayment, principal repaid is above the balance owed, or a repayment entry names a row that does not exist or is not a loan repayment from that loan's lender | the row id |

Order inside a code (adds to `stops-expected.md` section 6):
- B4: adjustments, then rows in input order, then asset entries in list order.
- B7: rows in posting order, then each loan's repayment entries (loans in list order, repayments in list order). On a receipt, "received a second time" is checked before the amount.

## 2. Loans: two loans from one lender

Base for W1 to W6 ("two-loan K95"): K95-020 `category` loan_received, `counterparty` LND1 (credit 3,200.00, 2023-12-14); `loans` gains L2 (lender LND1, ledger 2102, principal 3200, received_on 2023-12-14, repayments none, supplied_by synthetic, date 2026-11-05); L1 `repayments` gains `{row_id K95-106, interest 0}`.

| Case | Change to the base | Expected |
|---|---|---|
| W1 | none | no stop; see below |
| W2 | L2 `received_on` 2023-12-15 | B7, `K95-020`, `no loan for lender 'LND1' has received_on equal to this row's date` |
| W3 | L2 `received_on` 2023-05-31 | B7, `K95-001`, `more than one loan for lender 'LND1' matches this row` |
| W4 | K95-106 listed on L2 with interest 46800 instead of on L1 | no stop; see below |
| W5 | L2 `repayments` gains `{row_id K95-011, interest 0}` (K95-011 is now on L1 and L2) | B7, `K95-011`, `the repayment is listed on more than one loan` |
| W6 | K95-106 removed from L1 `repayments` | B7, `K95-106`, `lender 'LND1' has more than one loan and the repayment is listed on none` |

W1 working. K95-001 (2023-05-31) matches L1 by `received_on`; K95-020 (2023-12-14) matches L2. K95-020 leaves 4100: 2023 income 127,500.51, expenses 116,843.25, profit 10,657.26, each partner 5,328.63.
- J23-24 (K95-020): Dr 1010 3,200.00; Cr 2102 3,200.00.
- C23-1: 3900 Cr 10,657.26; amount 127,500.51. C23-2: Cr 3210 5,328.63, 3220 5,328.63.
- 2023 trial balance: 2101 Cr 210,000.00; 2102 Cr 3,200.00; 4100 nil; totals Dr 340,700.51, Cr 340,700.51 (Cr 210,000.00 + 3,200.00 + 127,500.51).
- J24-06 (K95-106, listed on L1 at interest 0): Dr 2101 50,000.00; Cr 1010 50,000.00; no 6800 line; no F1.
- 2024 flags: F4, F2, F5. 2024 trial balance: 2101 Cr 160,000.00; 2102 Cr 3,200.00; 3210 Dr 4,671.37 and 3220 Dr 4,671.37 (5,328.63 - 10,000.00); totals Dr 432,200.00 and Cr 432,200.00 (429,000.00 + 3,200.00 on each side).

W4 working. K95-106 50,000.00 on L2 at interest 46,800.00: principal 3,200.00, equal to L2 owed, so L2 is cleared.
- J24-06: Dr 2102 3,200.00, Dr 6800 46,800.00; Cr 1010 50,000.00.
- 2024 trial balance: 2101 Cr 210,000.00; 2102 nil; 6800 Dr 46,800.00; totals Dr 429,000.00 + 3,200.00 + 46,800.00 = 479,000.00 and Cr 429,000.00 + 50,000.00 = 479,000.00.

## 3. New stops (single changes to K95)

| Case | Change | Code | Row or input | Detail |
|---|---|---|---|---|
| N1 | `assets` gains FA2 (row_id K95-098, cost 1000, bought_on 2023-06-05) | B4 | `K95-098` | `an asset entry names a row that does not exist` |
| N2 | `assets` gains FA2 (row_id K95-005, cost 40000, bought_on 2023-06-20) | B4 | `K95-005` | `an asset entry names a row that is not a fixed_asset_purchase` |
| N3 | `assets` gains FA2 (row_id K95-002, cost 180000, bought_on 2023-06-05) | B4 | `K95-002` | `a row has more than one asset entry` |
| N4 | L1 `repayments` gains `{row_id K95-097, interest 0}` | B7 | `K95-097` | `a repayment entry names a row that does not exist` |
| N5 | L1 `repayments` gains `{row_id K95-005, interest 0}` | B7 | `K95-005` | `a repayment entry names a row that is not a loan_repayment from lender 'LND1'` |
| N6 | `loans` gains L2 (lender LND9, ledger 2102, principal 1000, received_on 2026-01-01, repayments `{row_id K95-106, interest 0}`) | B7 | `K95-106` | `a repayment entry names a row that is not a loan_repayment from lender 'LND9'` |
| N7 | K95-020 `category` loan_received, `counterparty` LND1, `credit` 250000 | B7 | `K95-020` | `the loan was already received in row K95-001` |

N3 is added by Claude: with two asset entries for one row, only the first was compared with the row's amount. N6: K95-106 is a repayment from LND1, so for L2 (LND9) it is the wrong lender; in the row pass K95-106 still goes to L1 (the only LND1 loan), with F1.

## 4. B11 reached through the script

| Case | How | Expected |
|---|---|---|
| R1 | `run()` on K95 with the trial balance helper patched to add 0.01 to the first account | B11, `2023`, `the trial balance before closing does not balance` |
| R2 | `run()` on K95 with the financial position helper patched to add 0.01 to assets | B11, `2023`, `the statement of financial position does not balance` |
| R3 | `main()` with the R1 patch | exit 3; stdout is the five stop lines: status line, `Stop: B11`, `Reason: <B11 final wording>`, `Row or input: 2023`, `Detail: the trial balance before closing does not balance` |
| R4 | `main()` with the R2 patch | exit 3; the same five lines with `Detail: the statement of financial position does not balance` |

## 5. Unsupported input (exit 1), stderr

| Case | Change | stderr starts |
|---|---|---|
| C1 | `accounts[2].ledger` 1500 | `input error: books_profile.accounts[2].ledger must be a 1000s code other than 1500` |
| C2 | `loans[1].ledger` 2200 | `input error: books_profile.loans[1].ledger must be a 2100s code` |
| C3 | `accounts[2].ledger` 1010 | `input error: two accounts or loans share a ledger code` |
| C4 | `loans` gains L2 (lender LND1, ledger 2101, principal 1000, received_on 2026-01-01, no repayments) | `input error: two accounts or loans share a ledger code` |
| C5 | `partners` replaced by P1 to P10, each 1/10 from 2023-05-31, `to` null | `input error: more than 9 partners (accounts 32n0 and 33n0)` |

## 6. Accepted equivalent mutants (Anthony's list, 2026-11-05)

| Mutant | Why it cannot change any output |
|---|---|
| `abs()` in the trial balance credit total | the total is taken over negative balances only, so `-sum(v)` and `sum(abs(v))` are the same number |
| `+ 0` in C3 | adds nil to an exact Fraction |
| `g[1]` instead of `g[0]` for the pair date | B5 has already required both rows of a pair to have the same date-time |
| shares looked up at the period end instead of the start | B8 has already stopped any share change inside a period, so the shares in force are the same on every day of it |
| held balance not clamped at nil | 2200:<code> is credited only by `funds_held_in` and debited only up to its credit balance, so it is never a debit before a `funds_held_out` row |
| 29 February anniversary (28 February instead of 1 March) | a period ends on 31 December, and no 31 December falls between 28 February and 1 March, so "end on or after the anniversary" gives the same answer |
