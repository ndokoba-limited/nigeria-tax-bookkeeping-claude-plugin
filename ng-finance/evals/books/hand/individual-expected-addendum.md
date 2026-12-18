# Addendum to individual-expected.md (Step 5.5, job B7): Anthony's rulings on section 28

Written by hand by Claude on 2026-11-27, after Anthony's rulings and before any B7 code. No script was run to produce any value here. `individual-expected.md` (6d151d50) is not changed; where this file differs, this file holds. Figures are worked by hand from the K93 rows.

Rulings: choices 1, 2, 4 to 13, 15 to 23, 25 and 26 accepted as set. Choice 24 accepted (employment income, rental income and interest received outside the business are logged as sources for a later job, after Step 5.5). Choice 9 accepted for B7 (rules for the four new categories in `categorize.py` are logged for B9 and B11). Choices 3 and 14 changed, as below.

## P1. A purpose key on an individual's loan (replaces choice 14)

1. **Key.** A `loans` item gains `purpose`, value `business` or `personal`.
   - For an individual it is required: missing, B1 `missing key 'purpose' (an individual's loan needs one)`, ref `books_profile.loans[n].purpose`.
   - Any other value: B1 `must be business or personal`, ref `books_profile.loans[n].purpose`.
   - For a partnership and a company nothing changes: the key is still unknown there, B1 `a key the script does not know: 'purpose'`, ref `books_profile.loans[n].purpose`, the same text as today.
2. **Posting.** A business loan's interest posts to 6800, inside the business result, as today. A personal loan's interest posts to 3300 Drawings: the repayment entry is Dr loan ledger (principal), Dr 3300 (interest), Cr bank, lines in that order. The interest is then not in the business result and not in income by source.
3. **F1** (no interest split supplied) is unchanged for both purposes: the whole repayment is principal.
4. **Lender schedule** (statement part 3): `Interest paid` is the interest lines of the entries posting to the loan ledger, on 6800 or on 3300 (**set here**), so a personal loan's interest still shows there.
5. **Cash flow** (B3 and part 6): a personal loan's interest is in the Drawings column, because it posts to 3300 (**set here**). The Interest column stays 6800 only, so Operating plus Interest still equals the business's total expenses.
6. **Statement text** (**set here**), only when the profile has a personal loan:
   - the loans policy (item 4 of 23.4) ends with one more sentence: `Interest on a personal loan is drawings, not an expense of the business.`
   - note 5.2 gives, after the rows lines and before the F1 lines, one line per personal loan in the lender schedule: `- <id> (<lender>) is a personal loan: its interest is in drawings, not in the business result.`
   With no personal loan, both are as in 23.4.

## P2. K93 changed: L1 purpose `business`

`K93-books-individual.json` gains `"purpose": "business"` on L1, and nothing else changes. No figure in `individual-expected.md` moves: K93-009's interest 1,250.00 stays in 6800, inside the business result.

- Old hash: f299ab82d6e0cf9298aa805759cbb040d965b98360ba1cc5784e80a08238687b (72 lines, 13,323 bytes).
- New hash: logged in `progress.md` with this file's hash.

## P3. Variant WP: L1 purpose `personal` (period 2024 by hand)

Only K93-009 carries an interest split (1,250.00). K93-105 (2025) has none, so 2025 figures do not move.

| Item, 2024 | K93 (business) | WP (personal) |
|---|---|---|
| J24-10 | Dr 2101 25,000.00; Dr 6800 1,250.00; Cr 1010 26,250.00 | Dr 2101 25,000.00; Dr 3300 1,250.00; Cr 1010 26,250.00 |
| 6800 Interest paid (TB and P&L) | 1,250.00 | 0.00 |
| Total expenses of the business | 51,350.00 | 50,100.00 |
| Cash-basis profit of the business | 75,650.50 | 76,900.50 |
| Income by source: business | 75,650.50 | 76,900.50 |
| Income by source: PTN1 share | 46,250.25 | 46,250.25 |
| **Total income from all sources** | **121,900.75** | **123,150.75** |
| 3300 Drawings before closing | Dr 25,000.00 | Dr 26,250.00 |
| C24-1 | Dr 4000 127,000.50; Dr 4200 46,250.25 / Cr 5000 20,000.00; 6100 100.00; 6200 30,000.00; 6800 1,250.00; 3900 121,900.75 (173,250.75) | Dr 4000 127,000.50; Dr 4200 46,250.25 / Cr 5000 20,000.00; 6100 100.00; 6200 30,000.00; 3900 123,150.75 (173,250.75) |
| C24-2 `result` | 3900 to 3200, 121,900.75 | 3900 to 3200, 123,150.75 |
| C24-3 `capital` | 3100 to 3200, 50,000.00 | 3100 to 3200, 50,000.00 (unchanged) |
| C24-4 `drawings` | 3200 to 3300, 25,000.00 | 3200 to 3300, 26,250.00 |
| Owner's capital: drawings | 25,000.00 | 26,250.00 (K93-052 8,000.00, K93-009 interest 1,250.00, K93-011 10,000.00, K93-053 7,000.00) |
| Owner's capital: closing | 146,900.75 | 146,900.75 |

Checks:
- C24-1, WP: 20,000 + 100 + 30,000 + 123,150.75 = 173,250.75 = 127,000.50 + 46,250.25.
- Owner's capital, WP: 0 + 50,000.00 + 123,150.75 - 26,250.00 = 146,900.75. The 1,250.00 moves from the result to drawings, so the closing is the same.
- Trial balance 2024, WP: 3300 Dr 26,250.00 and 6800 0.00; totals 331,250.75 on each side (unchanged).
- Unchanged in 2024: the cash book, every bank, loan, 1600, 2300, 3150 and 3200 closing balance, the SoFP, the tie-out, the customer and supplier ledgers, the clarification list.

**Flags, 2024:** unchanged (F3, F5, F10, as `individual-expected.md` section 17). No new flag for personal interest.

**B3 lines that move, 2024:**
- P&L of the business: `Interest paid` 0.00; `Total expenses` 50,100.00; `Cash-basis profit` 76,900.50.
- Income by source: business 76,900.50; total 123,150.75.
- Hand-off: `2024-04-01 to 2024-12-31 | 76,900.50 | 46,250.25 | 0.00 | 123,150.75`.
- Cash flow 2024-08: Interest `-`, Drawings 1,250.00 (Gifts 15,000.00, Principal 25,000.00, net -11,250.00 unchanged). 2024 totals: Interest `-`, Drawings 26,250.00; Operating 50,100.00 and net 228,650.50 unchanged.
- Trial balance and ledger 3300 as above; ledger 3300 2024 postings: J24-08 Dr 8,000.00; J24-10 Dr 1,250.00; J24-12 Dr 10,000.00; J24-13 Dr 7,000.00; C24-4 Cr 26,250.00.

**Statement, WP:**
- 2024: stops A1 as K93 does (`individual-expected.md` 23.6), because K93-013 is in suspense. The lines that would move are those of the B3 list above (parts 4 and 6, 5.4), and part 3's lender schedule keeps `Interest paid` 1,250.00 (P1.4).
- 2025: the file of 23.4, with F11 (P5), differs in two places only:
  - policy item 4 reads `Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it. Interest on a personal loan is drawings, not an expense of the business.`
  - note 5.2 reads:

```
- L1 (LND1): rows in the period K93-105
- L1 (LND1) is a personal loan: its interest is in drawings, not in the business result.
- F1: Interest split not supplied: loan L1, row K93-105, whole amount 26,000.00 treated as principal
```

## P4. Purpose cases

| Case | Change | Expected |
|---|---|---|
| WP1 | K93, `purpose` removed from L1 | B1, `missing key 'purpose' (an individual's loan needs one)`, ref `books_profile.loans[1].purpose` |
| WP2 | K93, L1 `purpose` `car` | B1, `must be business or personal`, ref `books_profile.loans[1].purpose` |
| WP3 | K95 as supplied (L1 has no `purpose`) | passes `check_profile`; K95 stdout 382bb616 |
| WP4 | K94 as supplied (no loans), and K94 with a loan item without `purpose` (`{"id": "L9", "lender": "SUP1", "ledger": "2101", "principal": 1000, "received_on": "2025-05-01", "repayments": [], "supplied_by": "synthetic", "date": "2026-11-27"}`) | both pass `check_profile` |
| WP5 | K95, L1 with `"purpose": "business"` | B1, `a key the script does not know: 'purpose'`, ref `books_profile.loans[1].purpose` (as today) |

## P5. F11, family support received (replaces choice 3)

- **Wording:** `F11: Family support received of <x> is held in equity: for the accountant`, where x is the credit balance of 3170 at the period end.
- **When:** every period of an individual where 3170 is not nil at the period end; after F10 in the flag order.
- **K93:** 2024 has none (3170 nil). 2025 flags become, in order:
  - `F1: Interest split not supplied: loan L1, row K93-105, whole amount 26,000.00 treated as principal`
  - `F5: Gifts received of 15,000.00 are held in equity: for the accountant`
  - `F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), 25,000.10 for 2025-01-01 to 2025-12-31, for the accountant`
  - `F11: Family support received of 12,000.00 is held in equity: for the accountant`
- **The 2025 statement (23.4):** the only place it lists flags is 5.1. Its flag list gains one last bullet, after the F10 bullet:

```
- F11: Family support received of 12,000.00 is held in equity: for the accountant
```

  Nothing else in 23.4 changes. 5.2 lists only F1 lines, as before.
- WL and WH (24.2, 24.3) keep F11 in 2025 in the same place.

## P6. Logged for later (no B7 code)

- After Step 5.5: employment income, rental income and interest received outside the business as income sources (choice 24). Until then such a credit with no category goes to suspense and the statement stops A1.
- B9 and B11: `categorize.py` rules for `capital_introduced`, `partnership_drawing`, `dividend_received` and `gift_given`, so real rows reach them without a hand adjustment (choice 9).

## P7. Choices set here, for Anthony's ruling

1. P1.1: on a partnership or company loan `purpose` stays an unknown key (today's B1 text), rather than being accepted and ignored.
2. P1.4: the lender schedule's `Interest paid` counts a personal loan's interest too (it was paid to the lender).
3. P1.5: a personal loan's interest is in the cash flow's Drawings column, not Interest.
4. P1.6: the extra policy sentence and the 5.2 line appear only when the profile has a personal loan, so K93's 2025 statement changes only by F11.
5. No flag for personal-loan interest (the 5.2 line says it).
