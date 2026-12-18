# Addendum 4 to individual-expected.md (Step 5.5, job B7): Anthony's phase 2 review

Written by hand by Claude on 2026-11-28, after Anthony's review of the B7 build and before any test or harness change. No script was run to produce any value here. `individual-expected.md` (6d151d50) and addenda 1 to 3 (adf87607, 7b6f3a71, b96302c0) are not changed; this file adds to them.

Rulings: addendum P7 choices 1 to 5 accepted; `mutate_books_company.py` B01 retired (T5); books E01 and E02 and statement E01 accepted as equivalents; addendum 2 Q2 and addendum 3 R10 accepted; the B8 item on `test_k92_runs` is settled by the pinned hashes in `test_books_individual.py` (T7).

## T1. Variant WE: a share ending on a period's first day

Change: PS2 `start` 2025-01-01 and `end` 2025-01-01 (a partnership period of one day, ending on the first day of K93's 2025 period).

- The share is income of the period that holds its end (section 4.2), so it posts in 2025, the first day included: N25-1 is Dr `1600:PTN1` 25,000.10, Cr 4200 25,000.10, as in K93.
- Every 2025 figure, entry and balance is as in K93 (sections 10.2 to 19, with addendum P5). 2024 is unchanged.
- Only the 2025 F10 text differs: `F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), 25,000.10 for 2025-01-01 to 2025-01-01, for the accountant`.

## T2. Case WS6: a wrong signer in a period that would also stop A1

| Case | Change | Expected |
|---|---|---|
| WS6 | `--period 2024`, signer `P2` | exit 1, stderr `input error: attestation: signer P2 is not the taxpayer`; stdout empty; `--out` not created (the signer check comes before A1, 24.4) |

## T3. Statement mutant S42 removed

S42 made two changes in one mutant (the J filter dropped and the row lookup made tolerant), so it is not a valid single mutant, and its survival shows nothing. It is removed from `mutate_statement_individual.py`, with its EQUIVALENT entry E02. S42b (the J filter dropped alone) stays.

## T4. Anthony's two surviving mutants, added

| Harness | Mutant | Change | Caught by |
|---|---|---|---|
| `mutate_books_individual.py` | B50 share filter strict at the start | `if start <= day(item["end"]) <= end]` to `if start < day(item["end"]) <= end]` | WE (T1): PS2 would post in no period |
| `mutate_statement_individual.py` | S47 A1 before the signer check | `check_a1(period)` moved before `check_a4_individual(signers_given)` | WS6 (T2): A1 would stop before the input error |

## T5. `mutate_books_company.py` B01 retired

B01 mutates `if entity not in ("partnership", "company"):` in `books.check_supported`. B7 removes that line on purpose: after B7 no entity is refused there (the entity check is B9 in `books_profile.py`). B01 is retired with that reason, as `mutate_books.py` retires M19, M32 and M33.
- At placement (a logged edit to a closed, placed file): `mutate_books_company.py` gains a `RETIRED` entry for B01 and leaves it out of the run, the old text being absent, as `mutate_books.py` does.
- For the rerun before placement (T6), the wrapper leaves B01 out and counts it as retired. The other 48 entries run unchanged.

## T6. Rerun of the seven earlier harnesses against the final B7 review code

As the B6 wrapper (`work/step5.5/review/b6/rerun_earlier_harness.py`): each placed harness is loaded unchanged, its source and tests point at the review folder where B7 changed them, and each mutant runs in a temporary folder holding all five review scripts.
- Harnesses: `mutate_books.py`, `mutate_books_b2b.py`, `mutate_books_report.py`, `mutate_books_partners.py`, `mutate_statement_of_accounts.py`, `mutate_books_company.py`, `mutate_statement_company.py`.
- Tests: the review copy where B7 changed the placed test (section 26 and addendum 2 Q1), otherwise the placed test.
- `run_old_suites.py` (a test of `mutate_books_b2b.py`) loads its suites from the plugin, so it would run the placed `test_books_profile.py`, whose `test_partners_only_for_a_partnership` B7 changes. A review copy `run_old_suites.py` in `review/b7/` is the same file but loads that one suite's review copy (with the plugin's paths), so every suite tests what will be placed. Its count stays 49 run, 2 left out.
- Expected counts, as at each job's close: `mutate_books_partners.py` 70, Q1 to Q4 survive; `mutate_books_b2b.py` 123, E1 to E9 survive; `mutate_books.py` 52 caught, 3 retired, E1 to E6 survive; `mutate_books_report.py` 60, Q1 survives; `mutate_statement_of_accounts.py` 99, M04, M06 and M16 survive; `mutate_books_company.py` 48 of 48 (B01 retired); `mutate_statement_company.py` 55 of 55.
- Parts: each its own foreground command, under 10 minutes, at most 25 entries.

## T7. B8 item settled

`test_books_individual.py` `CommandLine.test_unchanged_outputs` pins the full sha256 of the K95, K94 and K92 run A, B, C and C2 books stdout and books reports, taken from the plugin before B7. The B8 item "pin the K92 output hashes in `test_books_company.py` `test_k92_runs`" is done by these pins; `test_books_company.py` is not changed for it.
