# Addendum 3 to individual-expected.md (Step 5.5, job B7): hand cases for the mutation check

Written by hand by Claude on 2026-11-27, during phase 2, after the B7 code and before the tests and mutants that read it. No script was run to produce any value here. Each case is a change to K93 (a2c4423c) in memory. Figures are worked by hand from `individual-expected.md` sections 9 to 16. `individual-expected.md` and addenda 1 and 2 are not changed.

## R1. Share-item shapes (section 25: text, dates, number)

| Case | Change | Expected |
|---|---|---|
| S1 | PS1 `id` 5 | B1, `must be non-empty text`, ref `books_profile.partnership_shares[1].id` |
| S2 | PS1 `partner` `""` | B1, `must be non-empty text`, ref `books_profile.partnership_shares[1].partner` |
| S3 | PS1 `source` `" "` | B1, `must be non-empty text`, ref `books_profile.partnership_shares[1].source` |
| S4 | PS1 `partnership` null | B1, `must be non-empty text`, ref `books_profile.partnership_shares[1].partnership` |
| S5 | PS1 `start` `2024-13-01` | B1, `must be a real date`, ref `books_profile.partnership_shares[1].start` |
| S6 | PS1 `end` `31-12-2024` | B1, `must be a date YYYY-MM-DD`, ref `books_profile.partnership_shares[1].end` |
| S7 | PS1 `amount` `"46250.25"` (text) | B1, `must be a number in naira`, ref `books_profile.partnership_shares[1].amount` |

## R2. More row cases (section 3 sides and counterparties)

| Case | Change | Expected |
|---|---|---|
| W19 | K93-012 counterparty null | B4, ref `K93-012`, detail `category 'partnership_drawing' needs a counterparty` |
| W20 | K93-014 category `dividend_received`, counterparty `DIV1` | B4, ref `K93-014`, detail `category 'dividend_received' has no account for a debit row` |
| W21 | K93-014 category `partnership_drawing`, counterparty `PTN1` | B4, ref `K93-014`, detail `category 'partnership_drawing' has no account for a debit row` |

## R3. Variant WN: a loss year (PS2 `amount` -200000)

- N25-1: Dr 4200 200,000.00, Cr `1600:PTN1` 200,000.00.
- 2025 income by source: business 70,450.55; PTN1 -200,000.00; DIV1 9,000.00; total -120,549.45 (70,450.55 - 200,000.00 + 9,000.00).
- C25-1: Dr 4000 120,000.00; 4300 9,000.00; 3900 120,549.45 / Cr 4200 200,000.00; 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45 (249,549.45 each side).
- C25-2 `result`: Dr 3200 120,549.45, Cr 3900 120,549.45.
- Owner's capital at 2025-12-31: 146,900.75 - 120,549.45 - 40,000.00 = -13,648.70 (a debit), printed `-13,648.70` on the equity line `Owner's capital account`.
- `1600:PTN1`: 26,250.25 - 10,000.00 - 200,000.00 = -183,749.75: liability `Partnership PTN1: drawn ahead of share` 183,749.75.
- SoFP 2025: total assets 246,101.05; total liabilities 232,749.75 (49,000.00 + 183,749.75); net assets 13,351.30 = 15,000.00 + 12,000.00 - 13,648.70.

## R4. Variant WZ: a nil result (PS2 `amount` -79450.55)

- 2025 total income from all sources: 70,450.55 - 79,450.55 + 9,000.00 = 0.00.
- C25-1: Dr 4000 120,000.00; 4300 9,000.00 / Cr 4200 79,450.55; 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45 (129,000.00 each side; no 3900 line).
- C25-2 `result`: no lines.
- Owner's capital at 2025-12-31: 146,900.75 + 0.00 - 40,000.00 = 106,900.75.

## R5. Variant WD: drawings in credit (2025)

Changes: K93-152 category `drawings`, counterparty null (money back to the taxpayer's drawings); K93-107 and K93-154 category `purchases`, counterparty null.
- 2025 business: purchases 35,000.00 + 15,000.00 + 20,000.00 = 70,000.00; total expenses 84,549.45; profit 120,000.00 - 84,549.45 = 35,450.55.
- Total income from all sources: 35,450.55 + 25,000.10 + 9,000.00 = 69,450.65.
- 3300 before closing: Cr 12,000.00 (K93-152) and Dr 5,000.00 (K93-153), a credit of 7,000.00. C25-4 `drawings`: Dr 3300 7,000.00, Cr 3200 7,000.00.
- 3170 nil, so 2025 flags are F1, F5 and F10 (no F11).
- Owner's capital at 2025-12-31: 146,900.75 + 69,450.65 + 7,000.00 = 223,351.40. SoFP equity 15,000.00 + 0.00 + 223,351.40 = 238,351.40 (net assets unchanged).
- Cash flow 2025 totals: Operating 84,549.45; Drawings -7,000.00; Family support in 0.00; net 17,450.55 (unchanged).
- Statement 2025, note 5.4: `| 146,900.75 | 0.00 | 69,450.65 | -7,000.00 | none | 5,000.00 (K93-153) | 223,351.40 |`.

## R6. Variant WQ: a second partnership with no activity

Change: a counterparty `{"code": "PTN2", "role": "partnership", ...}` after PTN1.
- SoFP, both periods: after `Partnership PTN1: share not yet drawn`, an asset line `Partnership PTN2: share not yet drawn` 0.00 (a nil balance is on the asset side, section 15). Totals unchanged.
- Statement 2025, note 5.5: PTN1 only (PTN2 has no share item, no row and nil balances).

## R7. Variant WX: no partnership at all

Changes: `partnership_shares` removed; PTN1 removed from `counterparties`; K93-012 and K93-109 category `customer_income`, counterparty `CUS1`.
- Statement 2025: note 5.1 has no second sentence; note 5.5 reads `No partnership shares in the period.`; 7.2 has no `Partnership share` record; part 4 has no `Share of partnership profit` line.

## R8. Variant WG: a gift given with no counterparty

Change: K93-153 counterparty null. Statement 2025, note 5.3, gifts given table: `| none | 5,000.00 | K93-153 |`.

## R9. Variant WA: 2024 with K93-013 settled by an adjustment

Change: `adjustments` gains `{"row_id": "K93-013", "category": "customer_income", "counterparty": "CUS2", "reason": "client confirms a customer payment (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}`. Suspense is then nil at 2024-12-31, so the 2024 statement passes A1.
- 2024 business: sales 127,000.50 + 18,000.00 = 145,000.50; expenses 51,350.00; profit 93,650.50. Total income from all sources 93,650.50 + 46,250.25 = 139,900.75.
- Owner's capital: 0.00 + 50,000.00 + 139,900.75 - 25,000.00 = 164,900.75.
- Statement 2024 lines:
  - 5.3 family: `| FAM1 | 0.00 | 0.00 | 7,000.00 | 0.00 | 0.00 | K93-053 |`; gifts received `| GFT1 | 15,000.00 | K93-008 |`; then `Gifts held in equity at the period end: 15,000.00.`; no family-support-held line (3170 nil).
  - 5.4: `| 0.00 | 50,000.00 | 139,900.75 | 25,000.00 | 7,000.00 (K93-053) | none | 164,900.75 |`.
  - 5.5: `| PTN1 | 0.00 | 46,250.25 | 20,000.00 | 26,250.25 | PS1 | K93-012 |`.
  - 5.6: `No dividends received.`
  - Lender schedule L1 as section 16, 2024 row (interest paid 1,250.00); under WP as well (addendum P1.4).

## R10. Rules made explicit for the code

1. **C3 `capital`:** 3100 only takes credits (`capital_introduced` is a credit only), so C3 is Dr 3100, Cr 3200 for a credit balance, and no lines when nil. There is no debit-balance branch.
2. **Hand-off:** an individual's hand-off has no rounding difference (null), as a company's (section 20).
3. **Names (section 2):** in the books JSON the trial-balance names of 1600, 3100, 3170, 3200, 3300, 4200 and 4300 are the section 2 names, and the sub-ledger `1600:<code>` is named `Partnership <code>: share not yet drawn`.
