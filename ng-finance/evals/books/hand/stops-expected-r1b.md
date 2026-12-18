# Hand expectations, B2 revision 1b: case for mutation survivor M54

Written by hand by Claude on 2026-11-05, after the revision 1 mutation run and before any test for this case. M54 (the `loan_repayment` category test removed from the repayment-entry check) survived: N5 names a row from another counterparty, so the lender test alone still stops it. This case names a row from the right lender that is not a repayment. Invented change to K95, in memory. No other hand file changes.

| Case | Change | Code | Row or input | Detail |
|---|---|---|---|---|
| N8 | L1 `repayments` gains `{row_id K95-001, interest 0}` (K95-001 is L1's `loan_received` row from LND1) | B7 | `K95-001` | `a repayment entry names a row that is not a loan_repayment from lender 'LND1'` |

Working: the row pass in posting order passes (K95-001 receives L1; K95-011 is listed on L1; K95-106 goes to L1 with F1). The repayment-entry pass then reaches K95-001 in L1's list: its category is `loan_received`, not `loan_repayment`, so B7 stops on it.
