# Addendum to b5-expected.md (Step 5.5, job B5)

Written by hand by Claude on 2026-11-26, after the first mutation run and before the tests that read it. No script was run to produce any expected value in this file. `b5-expected.md` (7f498bc7) is not changed. Figures for variant VT are copied from `b4-expected.md` section 5 (6b5ec4a5).

Why: the first mutation run left 12 survivors (S06, S13, S21, S28, S30, S35, S37, S40, S41, S61, S65, S66). Each is a rule that `b5-expected.md` states but that K95 as supplied never exercises: a partner not in force, a current-account rounding line, a family balance with no row, a loan, account or asset that starts after the period end, an account with no row and an opening balance, an opening debt, an unreadable attestation file, a non-ASCII name in the JSON, and a nested `--out`.

## D1. One rule set here

In note 5.3, a family counterparty listed for its held balance alone (no row in the period) prints `none` in the Rows cell. In the JSON its `rows` is `[]`. This replaces nothing in `b5-expected.md`; section 3.5 did not say what an empty rows cell prints.

## D2. Variant VT (a partner not in force, current-account rounding lines)

K95 with `books_profile.partners` replaced by the five entries of `b4-expected.md` section 5 (P1, P2 at 1/2 to 2024-12-31; P1, P2, P3 at 1/3 from 2025-01-01, open; `supplied_by` synthetic, `date` 2026-11-26).

- **2024**, signers P1 and P2: exit 0.
  - Shares table rows: `| P1 | 1/2 | 68,403.51 |` and `| P2 | 1/2 | 68,403.51 |`, and no P3 row.
  - 5.4 rows: P1 and P2 as section 4 of `b5-expected.md`, then `| P3 | 0.00 | not in force | 0.00 | none | 0.00 | none |`.
  - 7.2 partner records: `| Partner P1 | 1/2 from 2023-05-31 to 2024-12-31 | synthetic | 2026-11-26 |` and the same for P2.
  - A signers file that also names P3 is an input error, `input error: attestation: signer P3 is not a partner in force for the period`.
- **2025**, signers P1 and P2 only: stop A4, ref `partner P3`, detail `no attestation name supplied`.
- **2025**, signers P1, P2 and P3: exit 0.
  - Shares table rows: `| P1 | 1/3 | 8,316.67 |`, `| P2 | 1/3 | 8,316.67 |`, `| P3 | 1/3 | 8,316.67 |`, then `Rounding difference (display only, not posted): -0.01`.
  - 5.4 rows: `| P1 | 38,332.14 | 8,316.67 | 0.00 | none | 46,648.81 | none |`, `| P2 | 43,332.14 | 8,316.67 | 0.00 | none | 51,648.81 | none |`, `| P3 | 0.00 | 8,316.67 | 0.00 | none | 8,316.67 | none |`.
  - Part 3: P1, P2 and P3 current accounts 46,648.81, 51,648.81 and 8,316.67. With gifts 25,000.00 the printed parts are 131,614.29 against total equity 131,614.28, so the row `| Rounding difference (display only, not posted) | -0.01 |` comes before total equity.
  - 7.3 has three signer rows, P1, P2, P3.
- **2026**, signers P1, P2 and P3: exit 0. 5.4 rows:
  - `| P1 | 46,648.81 | 39,316.67 | 20,000.00 | none | 65,965.47 | -0.01 |`
  - `| P2 | 51,648.81 | 39,316.67 | 20,000.00 | none | 70,965.47 | -0.01 |`
  - `| P3 | 8,316.67 | 39,316.67 | 0.00 | none | 47,633.33 | -0.01 |`

## D3. Variant VH (a family balance held across a period with no row)

K95 with K95-201 (2025-03-10, credit 90,000.00, `customer_income`, CUS1) changed to `funds_held_in`, counterparty FAM1 (rule case R1 of `b5-expected.md`). FAM1 then holds Cr 90,000.00 from 2025 on.
- **2025** note 5.3: `| FAM1 | P1 | 90,000.00 | 0.00 | 0.00 | 90,000.00 | K95-201 |`, the only row.
- **2026** note 5.3: `| FAM1 | P1 | 0.00 | 0.00 | 0.00 | 90,000.00 | none |`, the only row (rule D1). FAM2 has no row and nil balances, so it is not listed.

## D4. Profile items that start after the period end (the evidence and schedule functions)

A K95 profile copy with three items appended (`supplied_by` synthetic, `date` 2026-11-26), passed to the statement's lender-schedule, bank-statement and profile-record steps with the K95 books as supplied:
- loan `{"id": "L2", "lender": "LND1", "ledger": "2102", "principal": 10000, "received_on": "2026-03-01", "repayments": []}`;
- account `{"code": "BK3", "ledger": "1030", "name": "Savings account (synthetic)", "opened": "2025-06-01", "opening_balance": 5000}`;
- asset `{"id": "FA2", "description": "Spinning wheel (synthetic)", "cost": 20000, "row_id": "K95-351", "bought_on": "2026-03-01"}`.

Expected:
- 2024: the lender schedule lists L1 only; the bank statements list BK1 and BK2 only; the profile records have no L2 and no FA2.
- 2025: the bank statements list BK3 last: rows 0, first and last row none, closing statement balance 5,000.00 (its opening balance; it has no row). The lender schedule still lists L1 only.
- 2026: the lender schedule lists L1, then L2 at 0.00 at the start, 0.00 received, 0.00 repaid, 0.00 interest and 0.00 at the end (no posting to 2102). The profile records include `Loan L2 | LND1, principal 10,000.00, received on 2026-03-01` after Loan L1, and `Asset FA2 | Spinning wheel (synthetic), cost 20,000.00, row K95-351, bought on 2026-03-01` after Asset FA1.

## D5. Opening debts in the evidence index (K92 run A)

The profile records of K92 run A for its period 2024 (2024-03-01 to 2024-12-31) hold these five rows, in this order and one after the other, from its `opening_debts` (93f99a42):

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Opening debt OD1 | IND1, confirmed 30,000.00 | synthetic | 2026-11-05 |
| Opening debt OD2 | BNK1, confirmed 100,000.00 | synthetic | 2026-11-05 |
| Opening debt OD3 | APP1, confirmed 12,000.00 | synthetic | 2026-11-05 |
| Opening debt OD4 | SUP1, confirmed 20,000.00 | synthetic | 2026-11-05 |
| Opening debt OD5 | CHR1, estimate, owner's estimate 15,000.00 | synthetic | 2026-11-05 |

## D6. Command-line cases

- An `--attestation` path that does not exist: exit 1, stdout empty, stderr starting `input error: attestation: cannot read`, `--out` not created.
- K95 2024 with signer P1's name `Ọla Partner (synthetic)` (U+1ECC): exit 0. 7.3 holds `| Partner P1 | Ọla Partner (synthetic) | not signed | not dated |`. The JSON file holds `"name": "Ọla Partner (synthetic)"` with the letter as bytes `E1 BB 8C`, not as `Ọ`.
- K95 2024 with `--out` a nested folder `n1/n2/out`, none of which exists: exit 0, both files written, the markdown equal to section 4 of `b5-expected.md`.
