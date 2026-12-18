# Addendum to company-expected.md (Step 5.5, job B6): Anthony's rulings on section 25

Written by hand by Claude on 2026-11-27, after Anthony's rulings and before any B6 code. No script was run to produce any expected value in this file. `company-expected.md` (b59e05d8) is not changed; where this file differs, this file holds. Figures are from sections 8 to 14 of that file, worked by hand from the K94 rows.

Rulings: choices 1 to 6, 8, 11 to 18 and 20 to 22 accepted. Choices 7, 9 and 10 changed as below. Choice 19 accepted: the company case of the B5 test `test_same_as_books` becomes an individual case, on a review copy.

## G1. Directors' loan accounts in the statement of financial position (replaces choice 7 and the director lines of section 13)

- Each director has one line, on the side of its balance at the period end:
  - **Debit (the director owes the company):** an asset line `Owed by director <code>`, printed positive, after the bank lines and before total assets.
  - **Credit or nil:** a liability line `Director's loan account <code>`, printed as a credit, after 2400 (and after 2500 and 2600 with an opening position).
- Directors keep profile order within each side. F9 stays as written.
- The trial balance is unchanged (2700 summed, section 11).
- The 5.4 table is unchanged: it keeps credit signs, because it is the account's history.
- The B3 `financial_position` items for these lines carry the sub-ledger code as `account` (`2700:D1`).

Section 13 becomes:

| Line | 2025-12-31 | 2026-12-31 |
|---|---|---|
| Fixed assets at cost | 120,000.00 | 120,000.00 |
| BK1 | 247,900.55 | 302,351.10 |
| Owed by director D1 | (not listed) | 12,000.00 |
| **Total assets** | **367,900.55** | **434,351.10** |
| Funds held for others | 0.00 | 0.00 |
| Suspense | 0.00 | 0.00 |
| Reversals clearing | 0.00 | 0.00 |
| Director's loan account D1 | 40,000.00 | (not listed) |
| Director's loan account D2 | 0.00 | 0.00 |
| **Total liabilities** | **40,000.00** | **0.00** |
| **Net assets** | **327,900.55** | **434,351.10** |
| Share capital | 150,000.00 | 150,000.00 |
| Gifts received | 0.00 | 0.00 |
| Retained result | 177,900.55 | 284,351.10 |
| **Total equity** | **327,900.55** | **434,351.10** |

Checks:
- 2025: assets 120,000 + 247,900.55 = 367,900.55; net 367,900.55 - 40,000 = 327,900.55.
- 2026: assets 120,000 + 302,351.10 + 12,000 = 434,351.10; liabilities 0.00; net 434,351.10 = 150,000 + 284,351.10.

**B3 lines.** In `books-report.md` the financial-position table of each period holds exactly the lines above, in that order. For 2025 the D1 line is a liability; for 2026 D1 is an asset and D2 stays a liability. The JSON lists the same names, in the same order, in `assets`, `liabilities` and `equity`.

## G2. Books' total income beside the tax-tests figures (replaces choice 9)

- There is no stop.
- 7.1 prints a new bullet after the small-company line: `Books' cash-basis total income for the period, for comparison: <x>.`, where x is part 4's total income.
- The JSON `small_company_test` gains `books_total_income` (a money object) as its last key.

## G3. Year of assessment equals the calendar year of the period end (replaces choice 10)

- The `header.year_of_assessment` of the tax-tests result must equal the year of the period's end date (every period ends on 31 December). Otherwise it is an input error.
- **Order of the tax-tests checks (set here):**
  1. When the file is read, before the books run: it can be read, and it is an object with `header` and `lines`.
  2. After the period is known: `client_code`, then `entity`, then the year of assessment, then the regime, then the `small_company_2026` line and its result.

| Case | Change | stderr (exit 1, stdout empty, `--out` not created) |
|---|---|---|
| Y1 | period 2026, the tax-tests result for `K94-tax-tests-2026.json` with `year_of_assessment` 2027 | `input error: tax-tests: year of assessment 2027 is not the period's year 2026` |
| Y2 | `--period 2025`, the YA 2026 result of T0 | `input error: tax-tests: year of assessment 2026 is not the period's year 2025` |
| Y3 | `--period 2025`, the result for `year_of_assessment` 2025 (old law) | `input error: tax-tests: regime old law (YA 2023-2025) is not 2026 law; the company statement is built on the 2026 law only` |

Y3 replaces the YA 2025 row of section 21.3; that row was written for period 2026. In Y1, `tax_tests.py` gives a YA 2027 result with no `small_company_2026` line, and the YA check comes first.

## G4. The 2026 statement, byte for byte (replaces section 20.5's block; inputs as 20.1)

Changed from 20.5:
- part 3 (G1);
- 7.1 (G2): total income 210,000.00, part 4.

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Statement of accounts: Harmattan Kilnworks Ltd (synthetic), 2026

## 1. Cover

| Item | Detail |
|---|---|
| Entity | Harmattan Kilnworks Ltd (synthetic) |
| Client code | K94 |
| Entity type | company |
| Period | 2026 (2026-01-01 to 2026-12-31) |
| Basis | cash basis, reconstructed from bank statements |
| Status | draft statement of accounts for review, not audited, not attested |

## 2. Statement of accounting policies

- Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.
- Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.
- Money received for others is a liability (funds held for others), not income. A payment to the same person clears it first; any excess is family support, recorded in the director's loan account of the director named in the books profile.
- Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it.
- Credits that no rule or register entry settles are held in suspense and never counted as sales.
- Transfers between the company's own accounts are neither income nor expense.
- Gifts received are held in equity.
- Money paid by a director to the company, or by the company to a director, goes to that director's loan account. It is neither income nor expense. A debit balance means the director owes the company.
- Share capital is the amount shareholders have paid in through the bank. Shares allotted but not paid for are not recorded.
- Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a printed total, a rounding line shows the difference; it is display only and not posted.

## 3. Statement of financial position at 2026-12-31

| Line | Amount |
|---|---|
| Fixed assets at cost | 120,000.00 |
| BK1 | 302,351.10 |
| Owed by director D1 | 12,000.00 |
| **Total assets** | **434,351.10** |
| Funds held for others | 0.00 |
| Suspense | 0.00 |
| Reversals clearing | 0.00 |
| Director's loan account D2 | 0.00 |
| **Total liabilities** | **0.00** |
| **Net assets** | **434,351.10** |
| Share capital | 150,000.00 |
| Gifts received | 0.00 |
| Retained result | 284,351.10 |
| **Total equity** | **434,351.10** |

No loans.

## 4. Profit and loss account (cash basis), 2026-01-01 to 2026-12-31

| Line | Amount |
|---|---|
| Sales and customer income | 210,000.00 |
| Other income | 0.00 |
| **Total income** | **210,000.00** |
| Purchases and cost of sales | 48,500.00 |
| Bank charges | 50.00 |
| Rent | 30,000.00 |
| Transport | 0.00 |
| Utilities | 9,999.45 |
| Wages | 15,000.00 |
| Professional fees | 0.00 |
| Interest paid | 0.00 |
| Other expenses | 0.00 |
| **Total expenses** | **103,549.45** |
| **Cash-basis profit for the period** | **106,450.55** |

Result for the period carried to the retained result: 106,450.55.

## 5. Notes

### 5.1 Basis of preparation

Cash-based reconstruction from the bank statements of BK1. Every bank row is one journal entry, and each account's ledger balance equals its statement balance at every month end of the books.

Flags for the period:

- F9: Director's loan account overdrawn at the period end: D1 owes the company 12,000.00, for the accountant

### 5.2 Loans and interest

No loans.

### 5.3 Family and related-party transfers

| Counterparty | Director (loan account) | Held in | Paid out against the held balance | Family support (to the loan account) | Held at the end | Rows |
|---|---|---|---|---|---|---|
| FAM1 | D1 | 0.00 | 0.00 | 7,000.00 | 0.00 | K94-109 |

No gifts received.

### 5.4 Directors' loan accounts and retained result

| Director | Opening | Paid in | Paid out | Of which family support | Closing |
|---|---|---|---|---|---|
| D1 | 40,000.00 | 15,000.00 | 67,000.00 | 7,000.00 (K94-109) | -12,000.00 |
| D2 | 0.00 | 0.00 | 0.00 | none | 0.00 |

Retained result: brought forward 177,900.55, result for the period 106,450.55, carried forward 284,351.10.

## 6. Statement of cash flows, 2026-01-01 to 2026-12-31

Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out (net nil).

| Line | Amount |
|---|---|
| Cash at the start of the period | 247,900.55 |
| Opening balances brought in | 0.00 |
| Sales and customer income | 210,000.00 |
| Other income | 0.00 |
| Funds held for others received | 0.00 |
| Gifts received | 0.00 |
| Share capital paid in | 0.00 |
| Director's loan account paid in | 15,000.00 |
| Loans received | 0.00 |
| Unsettled receipts (suspense) | 0.00 |
| Operating payments | -103,549.45 |
| Interest paid | 0.00 |
| Fixed assets bought | 0.00 |
| Loan principal repaid | 0.00 |
| Opening creditors paid | 0.00 |
| Funds held for others paid out | 0.00 |
| Director's loan account paid out | -67,000.00 |
| Unsettled payments (suspense) | 0.00 |
| **Net cash flow for the period** | **54,450.55** |
| **Cash at the end of the period** | **302,351.10** |

## 7. Supporting schedules and attestation

### 7.1 Supporting schedules

- Tax computation: supplied by the accountant, not computed here.
- Capital allowances: supplied by the accountant, not computed here.
- Effective tax rate computation: supplied by the accountant, not computed here.
- The cash-basis profit goes to the accountant as the hand-off; the plugin makes no tax adjustment.
- Small-company test (tax tests, YA 2026, 2026 law): PASS; gross turnover 210,000.00, total fixed assets 120,000.00, professional services false.
- Books' cash-basis total income for the period, for comparison: 210,000.00.

### 7.2 Evidence index (by reference only)

Bank and wallet statements:

| Account | Ledger | Name | Rows in the period | First row | Last row | Closing statement balance |
|---|---|---|---|---|---|---|
| BK1 | 1010 | Bank current account (synthetic) | 9 | 2026-01-20 | 2026-12-31 | 302,351.10 |

Books profile records relied on:

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Director D1 | from 2025-04-01 to open | synthetic | 2026-11-27 |
| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |
| Asset FA1 | Kiln (synthetic), cost 120,000.00, row K94-004, bought on 2025-04-15 | synthetic | 2026-11-27 |

### 7.3 Attestation (unsigned)

I, the principal officer of the company named below, declare that the information supplied in this statement of accounts is true and complete.

| Signer | Name | Signature | Date |
|---|---|---|---|
| Director D1 | Director One (synthetic) | not signed | not dated |

The principal officer signs and dates this statement after reviewing it. The plugin never signs, files or sends it.
```

Summary line on stdout: `Statement of accounts: K94, period 2026 (2026-01-01 to 2026-12-31). Draft for review, unsigned.`

## G5. The new 7.1 line in the tax-tests cases

In T3 and T5 the small-company line is as section 21.1, and the next bullet stays `Books' cash-basis total income for the period, for comparison: 210,000.00.`, because the books do not change.

## G6. The B5 test changed on a review copy (choice 19)

`test_statement_of_accounts.py` (placed 987e9f39). In `InputErrors.test_same_as_books`, the company input becomes an individual one:
- entity `individual`;
- `partners` removed;
- the comment says A2 and A3 are reached from B6.

stderr must still equal `books.py`'s for the same file, which is the `check_supported` input error for an individual (B7). No other line of the file changes.
