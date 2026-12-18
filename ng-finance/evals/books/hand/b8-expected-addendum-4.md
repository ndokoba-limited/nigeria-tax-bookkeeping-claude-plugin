# Addendum 4 to b8-expected.md (Step 5.5, job B8): a survivor of the earlier-harness reruns

Written by hand on 2026-11-30 after `mutate_statement_of_accounts.py` part 21 to 40 on the B8 review code, before any test for it; hashed before any script reads it. No script changes.

## R6. A partner not in force who has a posting keeps the row, with "not in force" in the share cell (mutant S28)

Ruling 5 left VT 2024's P3 row out of note 5.4 (`b8-expected.md` 3.2 R1). That row was the only case that printed the cell `not in force`, so mutant S28 (the cell printed as the share's text, or `0.00`) now survives. The cell is still reached: a partner with no share in the period but a posting in it is kept (3.1 rule 3).

Case: VT (the five partner entries of `b4-expected.md` 5) with row 40 (K95-115, 2024-11-11, drawings 15,000.00) given counterparty P3 in place of P2, as VP1 of addendum H3; `--period 2024`, signers P1 and P2.

- P3 has no share entry in force in 2024. It has a posting in 2024 (K95-115 to its drawings 3330, closed to its current account 3230), so it is not idle and is kept.
- P3 in 2024: opening 0.00 (no posting before 2024), no share, drawings 15,000.00, no family support, closing a debit of 15,000.00.
- P2 in 2024: as VT 2024 but without the 15,000.00 drawing, so its closing current account is 43,332.14 + 15,000.00 = 58,332.14.

Expected: exit 0.
- Note 5.4 row for P3: `| P3 | 0.00 | not in force | 15,000.00 | none | -15,000.00 | none |`.
- Part 3 holds `| P3 current account | -15,000.00 |` after `| P2 current account | 58,332.14 |`; total equity stays `106,664.28` (P2's 15,000.00 more and P3's 15,000.00 less).
