# Addendum 6 to company-expected.md (Step 5.5, job B6): director date boundaries

Written by hand by Claude on 2026-11-27, after Anthony's ruling on addendum 5 M6 and before any test for it. No script was run to produce any value here. It adds cases to addendum 5's M1 and M2 rules and changes no rule. `statement_of_accounts.py` is not changed for it.

## N1. The rules at their boundaries

Both ends of every date are inclusive.
- **In office (7.2, M1):** a director whose `from` is the period's last day is in office; a director whose `to` is the period's first day is in office.
- **In force on the last day (signers, M2):** a director whose `from` is the period's last day is in force; a director whose `to` is the period's last day is in force; a director whose `to` is the period's first day is not.

## N2. Case VB

K94 with these directors, in this order:
- D1 and D2, as supplied;
- D5, added `{"code": "D5", "from": "2026-12-31", "to": null}`;
- D6, added `{"code": "D6", "from": "2025-04-01", "to": "2026-12-31"}`;
- D7, added `{"code": "D7", "from": "2025-04-01", "to": "2026-01-01"}`.

Each added item has `supplied_by` synthetic and `date` 2026-11-27. The rows are unchanged. The 2026 statement uses the inputs of 20.1 and the T0 tax-tests result, with these signers files.

- **Signers file `{"signers": [{"signer": "D5", "name": "Director Five (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}, {"signer": "D6", "name": "Director Six (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}]}`:** exit 0.
  - 7.3 holds two rows in profile order, with the plural wording of 20.5:

    `| Director D5 | Director Five (synthetic) | not signed | not dated |`
    `| Director D6 | Director Six (synthetic) | not signed | not dated |`

  - 7.2 director rows, all five in profile order:

    `| Director D1 | from 2025-04-01 to open | synthetic | 2026-11-27 |`
    `| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |`
    `| Director D5 | from 2026-12-31 to open | synthetic | 2026-11-27 |`
    `| Director D6 | from 2025-04-01 to 2026-12-31 | synthetic | 2026-11-27 |`
    `| Director D7 | from 2025-04-01 to 2026-01-01 | synthetic | 2026-11-27 |`

- **Signers file `{"signers": [{"signer": "D7", "name": "Director Seven (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}]}`:** exit 1, stdout empty, `--out` not created, stderr `input error: attestation: signer D7 is not a director in force for the period`.

## N3. By function, for the VB profile and the period 2026-01-01 to 2026-12-31

- In office: D1, D2, D5, D6, D7.
- In force on 2026-12-31: D1, D2, D5, D6.

## N4. Mutants added to mutate_statement_company.py

1. In office, `from` on or before the period end made strictly before.
2. In office, `to` on or after the period start made strictly after.
3. In force, `to` on or after the day made strictly after.
4. In force, `from` on or before the day made strictly before.

## N5. Logged for B8 (Anthony)

`mutate_books.py` prints a "harness fault" line in every part when it runs in parts, because it expects each retired mutant in every run. B8 makes that check count across the parts, so a clean run prints no fault.
