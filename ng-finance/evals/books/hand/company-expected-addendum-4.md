# Addendum 4 to company-expected.md (Step 5.5, job B6): a company loss year with no income

Written by hand by Claude on 2026-11-27, during phase 2, while planning the mutants and before any test reads it. No script was run to produce any value here. The figures are worked from the K94 rows and sections 8 to 14 of `company-expected.md` (b59e05d8).

Why: every K94 period has income and a profit. So nothing reaches:
- the loss branch of the company C2 entry (Dr 3800, Cr 3900);
- the company statement's "Income and expenditure account" heading.

A company statement is possible for 2026 only (addendum G3), so the variant changes 2026.

## L1. Variant VZ

K94 with K94-101 (2026-01-20, credit 210,000.00) changed to `share_capital`, counterparty SH1. Bank rows and balances are unchanged. 2025 is unchanged.

**2026 books:**
- P&L: total income 0.00; total expenses 103,549.45 (as section 12); cash-basis profit -103,549.45.
- C26-1 (`close`): Dr 3900 103,549.45; Cr 5000 48,500.00, 6100 50.00, 6200 30,000.00, 6400 9,999.45, 6500 15,000.00. Amount 103,549.45.
- C26-2 (`retain`): Dr 3800 103,549.45, Cr 3900 103,549.45. Amount 103,549.45.
- 3010 Share capital: Cr 150,000.00 + 210,000.00 = Cr 360,000.00.
- 3800 Retained result: Cr 177,900.55 - 103,549.45 = Cr 74,351.10.
- Statement of financial position at 2026-12-31:
  - assets as addendum G1: 120,000.00 + 302,351.10 + 12,000.00 (owed by D1) = 434,351.10;
  - liabilities 0.00 (D2 0.00);
  - equity: share capital 360,000.00, gifts 0.00, retained result 74,351.10; total 434,351.10.
- Flags 2026: F9 as section 15 (D1 owes 12,000.00).
- Cash flow 2026 total: Sales 0.00; Share capital 210,000.00; Director in 15,000.00; Operating 103,549.45; Director out 67,000.00; Net 54,450.55; closing cash 302,351.10.

**2026 statement** (inputs as section 20.1, T0 tax-tests result): exit 0. These lines differ from addendum G4, and every other line is as G4:
- `## 4. Income and expenditure account (cash basis), 2026-01-01 to 2026-12-31`
- `| Sales and customer income | 0.00 |`
- `| **Total income** | **0.00** |`
- `| **Cash-basis profit for the period** | **-103,549.45** |`
- `Result for the period carried to the retained result: -103,549.45.`
- `| Share capital | 360,000.00 |`
- `| Retained result | 74,351.10 |`
- `Retained result: brought forward 177,900.55, result for the period -103,549.45, carried forward 74,351.10.`
- `| Sales and customer income | 0.00 |` in part 6, then `| Share capital paid in | 210,000.00 |`
- `- Books' cash-basis total income for the period, for comparison: 0.00.`
