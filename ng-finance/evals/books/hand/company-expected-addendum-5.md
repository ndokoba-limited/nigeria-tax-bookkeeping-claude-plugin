# Addendum 5 to company-expected.md (Step 5.5, job B6): Anthony's phase 2 review

Written by hand by Claude on 2026-11-27, after Anthony's review of phase 2 and before any code for it. No script was run to produce any value here. The figures are worked from the K94 rows and sections 8 to 14 of `company-expected.md` (b59e05d8) with addenda G1 to G4. Where this file differs from `company-expected.md` or its addenda 1 to 4, this file holds.

## M1. Directors in 5.4 and 7.2 (fault 1; replaces the director rows of 20.3 for 5.4 and 7.2)

- **5.4** lists every director in the books profile, in profile order: the same set as the loan-account lines of part 3.
- **7.2** lists every director in office at any time in the period, in profile order. That is every director whose `from` is on or before the period end, and whose `to` is null or on or after the period start.

**Case VD3 (Anthony's).** K94 with a director added last, `{"code": "D3", "from": "2026-06-01", "to": null}`, and K94-106 (2026-08-10, credit 15,000.00) moved to counterparty D3. The 2026 statement uses the inputs of 20.1 and the T0 tax-tests result, and exits 0.

D1's 2026 account: Cr 40,000.00, then Dr 60,000.00 (K94-102) and Dr 7,000.00 (K94-109), which ends Dr 27,000.00. D3: Cr 15,000.00.

Part 3, the whole table:

`| Fixed assets at cost | 120,000.00 |`
`| BK1 | 302,351.10 |`
`| Owed by director D1 | 27,000.00 |`
`| **Total assets** | **449,351.10** |`
`| Funds held for others | 0.00 |`
`| Suspense | 0.00 |`
`| Reversals clearing | 0.00 |`
`| Director's loan account D2 | 0.00 |`
`| Director's loan account D3 | 15,000.00 |`
`| **Total liabilities** | **15,000.00** |`
`| **Net assets** | **434,351.10** |`
`| Share capital | 150,000.00 |`
`| Gifts received | 0.00 |`
`| Retained result | 284,351.10 |`
`| **Total equity** | **434,351.10** |`

5.4 table body:

`| D1 | 40,000.00 | 0.00 | 67,000.00 | 7,000.00 (K94-109) | -27,000.00 |`
`| D2 | 0.00 | 0.00 | 0.00 | none | 0.00 |`
`| D3 | 0.00 | 15,000.00 | 0.00 | none | 15,000.00 |`

7.2 director rows:

`| Director D1 | from 2025-04-01 to open | synthetic | 2026-11-27 |`
`| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |`
`| Director D3 | from 2026-06-01 to open | synthetic | 2026-11-27 |`

Flag: `F9: Director's loan account overdrawn at the period end: D1 owes the company 27,000.00, for the accountant`

## M2. Signers in force on the period's last day (fault 2; replaces 20.4 and the A4 detail of 5.1)

- A signer must be a director in force on the period's last day; otherwise it is the input error of 21.3.
- At least one is needed (A4).
- With no director in force on that day, A4's detail is `no director in force on the period's last day`, ref `principal officer`.
- O7 (D1 and D2 with `to` 2025-12-31) still stops A4, with this detail.

**Case VS.** K94 with these directors, in this order:
- D1, `to` 2026-06-30;
- D2, as supplied;
- D3, added `{"code": "D3", "from": "2026-07-01", "to": null}`;
- D4, added `{"code": "D4", "from": "2025-04-01", "to": "2025-12-31"}`.

Each added item has `supplied_by` synthetic and `date` 2026-11-27. The rows are unchanged; K94-106 still names D1 after D1's `to` date, which is the open B8 point in M7.

- **Signers file `{"signers": [{"signer": "D3", "name": "Director Three (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}]}`:** exit 0.
  - 7.3 holds one row, `| Director D3 | Director Three (synthetic) | not signed | not dated |`, with the singular wording of 20.5.
  - 7.2 director rows, D4 left out (out of office before 2026):

    `| Director D1 | from 2025-04-01 to 2026-06-30 | synthetic | 2026-11-27 |`
    `| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |`
    `| Director D3 | from 2026-07-01 to open | synthetic | 2026-11-27 |`

  - 5.4 table body (all four, profile order):

    `| D1 | 40,000.00 | 15,000.00 | 67,000.00 | 7,000.00 (K94-109) | -12,000.00 |`
    `| D2 | 0.00 | 0.00 | 0.00 | none | 0.00 |`
    `| D3 | 0.00 | 0.00 | 0.00 | none | 0.00 |`
    `| D4 | 0.00 | 0.00 | 0.00 | none | 0.00 |`

  - Part 3 liability lines for directors: `| Director's loan account D2 | 0.00 |`, `| Director's loan account D3 | 0.00 |`, `| Director's loan account D4 | 0.00 |`; total liabilities 0.00.
- **The signers file of 20.1 (D1):** exit 1, stderr `input error: attestation: signer D1 is not a director in force for the period`.

## M3. A tax-tests line that disagrees with its own figures (fault 3; set here)

The small-company result implied by the `small_company_2026` line's own figures:
- FAIL if `professional_services` is true, or `gross_turnover` is above the NTA-003 amount, or `total_fixed_assets` is above the NTA-004 amount;
- PASS otherwise.

If the line's `result` is not that, it is an input error, checked after the STOP check of 21.3 and before A2:

`input error: tax-tests: the small_company_2026 line says <result>, but its own figures give <implied>`

| Case | Change to a tax_tests.py result | stderr |
|---|---|---|
| Q1 | T0's result with `result` set to FAIL | `input error: tax-tests: the small_company_2026 line says FAIL, but its own figures give PASS` |
| Q2 | T2's result with `result` set to PASS | `input error: tax-tests: the small_company_2026 line says PASS, but its own figures give FAIL` |
| Q3 | T1's result with `result` set to PASS | `input error: tax-tests: the small_company_2026 line says PASS, but its own figures give FAIL` |

In each case stdout is empty, the exit is 1 and `--out` is not created.

## M4. Test gaps (Anthony's survivors)

1. **Family support for D2, case VF2.** K94 with FAM1's `drawings_partner` set to D2, so K94-109's 7,000.00 posts Dr 2700:D2. The 2026 statement (inputs of 20.1, T0) exits 0.
   - 5.3: `| FAM1 | D2 | 0.00 | 0.00 | 7,000.00 | 0.00 | K94-109 |`
   - 5.4: `| D1 | 40,000.00 | 15,000.00 | 60,000.00 | none | -5,000.00 |` and `| D2 | 0.00 | 0.00 | 7,000.00 | 7,000.00 (K94-109) | -7,000.00 |`
   - Part 3 assets: `| Owed by director D1 | 5,000.00 |` and `| Owed by director D2 | 7,000.00 |`, total assets 434,351.10; no director liability line; total liabilities 0.00.
   - Flags, in order: `F9: Director's loan account overdrawn at the period end: D1 owes the company 5,000.00, for the accountant`, `F9: Director's loan account overdrawn at the period end: D2 owes the company 7,000.00, for the accountant`
   - **The surviving mutant** (the check `family.get(cp) == code` dropped) is equivalent, on the same reasoning as B5's M06. A line on `2700:<code>` from a `funds_held_out` or `family_support` row exists only when `<code>` is that row's `drawings_partner`, because `books.lines_for` posts nowhere else. So the check can never be false for a line in that director's own hits. Set here: the check is removed from the code as redundant, so the mutant no longer exists. VF2 tests the D2 path.
2. **7.2 listing:** cases VD3 (a director appointed in the period) and VS (one who left in the period, and D4, out of office all period).
3. **A nil-result company year, case VN.** K94 with:
   - K94-101 as `share_capital`, SH1;
   - K94-103, K94-104, K94-105, K94-107 and K94-108 as `drawings`, counterparty D1.

   The 2026 profit and loss is nil in every line, and the result is 0.00.
   - C26-1 (`close`) and C26-2 (`retain`) have no lines; each amount is 0.00.
   - 3800 at 2026-12-31: Cr 177,900.55 (unchanged from 2025).
   - 3010: Cr 360,000.00.
   - D1: Cr 40,000.00 - 60,000.00 + 15,000.00 - 103,549.45 (the five rows) - 7,000.00 (K94-109) = Dr 115,549.45.
   - Flag: `F9: Director's loan account overdrawn at the period end: D1 owes the company 115,549.45, for the accountant`.
4. **Signers in reverse order.** The file `[D2, D1]` (D1's item as 20.1; D2 `Director Two (synthetic)`) gives 7.3 rows in profile order, `Director D1` then `Director D2`, with the plural wording of 20.5.
5. **`lines` not a list.** A tax-tests file whose `header` is T0's and whose `lines` is `{}` gives exit 1, stderr `input error: tax-tests: not a tax_tests.py result (needs header and lines)`.

## M5. Company gift wording (Anthony's ruling 3; set here for 5.3)

- **F5 for a company:** `F5: Gifts received of <x> are held in equity: for the accountant`. The partnership text is unchanged.
- **5.3 for a company (set here, to match):** the held line is `Gifts held in equity at the period end: <x>.`, with no "(not allocated to partners)".

**Case VGC.** K94 with a counterparty `{"code": "GFT1", "role": "gift_giver"}` added last, and K94-010 (2025-09-15, credit 95,000.55) changed to `gift_received`, GFT1.
- 2025: sales 150,000.00, expenses 67,100.00, profit 82,900.00. Flags: the F4 of section 15, then `F5: Gifts received of 95,000.55 are held in equity: for the accountant`.
- 2026: flags `F5: Gifts received of 95,000.55 are held in equity: for the accountant`, then the F9 of section 15 (D1 owes 12,000.00).
- 2026 statement (inputs of 20.1, T0): exit 0.
  - 5.1 lists both flags in that order.
  - 5.3 has no gift table (no gift in 2026) and the line `Gifts held in equity at the period end: 95,000.55.`
  - Part 3: `| Gifts received | 95,000.55 |`, `| Retained result | 189,350.55 |` (82,900.00 + 106,450.55), total equity 434,351.10.
  - 5.4 retained line: `Retained result: brought forward 82,900.00, result for the period 106,450.55, carried forward 189,350.55.`

## M6. Choices for Anthony (set here)

1. M3's input-error wording, and its place after the STOP check.
2. M4.1: removing the redundant check, in place of keeping it as an equivalent.
3. M5: the company 5.3 held-gift line drops "(not allocated to partners)", to match F5.

## M7. Logged for B8 (Anthony, not fixed in B6)

1. A company with an opening position (no hand case yet).
2. A row with a director's code dated outside that director's `from` and `to` passes today (K94-102 moved to D3 from 2026-06-01 ran). B8 decides whether it stops or flags.
