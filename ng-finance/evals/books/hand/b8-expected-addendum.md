# Addendum to b8-expected.md (Step 5.5, job B8): Anthony's rulings 1, 2 and 7 of 2026-11-30

Written by hand on 2026-11-30, before any B8 code, and hashed before any script reads it. `b8-expected.md` (c4000473) is not edited; where this file differs, this file governs. Rulings 3 to 6 and 8 to 10 accept `b8-expected.md` as written.

## H1. Ruling 1: a pipe or line break in a books-profile field is a B1 stop

Replaces `b8-expected.md` 1.1 for the books-profile fields only. Row fields, top-level fields (`client_code`, `client_name`) and the attestation name stay input errors, worded and ordered as `b8-expected.md` 1.1.

1. **The stop.** `stop("B1", "must not contain a pipe (|) or a line break", <ref>)`, where `<ref>` is the field's B1 ref in the existing form: `books_profile.<list>[<n>].<key>`, `<n>` from 1. stdout is the five stop lines of `books.py` (status line, `Stop: B1`, the B1 reason line unchanged, `Row or input: <ref>`, `Detail: must not contain a pipe (|) or a line break`), exit 3, nothing written.
2. **The B1 reason line is not changed.** It already covers the profile's value checks (`must be non-empty text`, `must be a real date` and the rest) without naming each; changing it would change every B1 stop's output and the wording that earlier tests pin.
3. **Fields:** the books-profile rows of `b8-expected.md` 1.2: `accounts` `code`, `name`; `counterparties` `code`; `partners` `code`, `supplied_by`; `directors` `code`, `supplied_by`; `loans` `id`, `supplied_by`; `assets` `id`, `description`, `supplied_by`; `adjustments` `reason`, `supplied_by`; `opening_debts` `id`, `supplied_by`; `partnership_shares` `id`, `partner`, `source`, `supplied_by`. Line-break set as `b8-expected.md` 1.1 (ruling 3).
4. **Where and in what order (set here):** in `books_profile.check_profile`, as its last step: after the shape checks (B1), the entity check (B9) and the amounts (B10). Lists in the order above, items in list order, keys in the order above. So a profile read with `--profile` and one inside the input get the same check.
5. **Order against the row and top-level input errors:** those are raised in `books.load_input`, before the books run, so a row with a pipe and a profile with a pipe give the row's input error (exit 1).

### H1.1 Cases that replace their rows of `b8-expected.md` 1.3

| Case | Fixture and change | Script | Expected |
|---|---|---|---|
| T6 | K95, `partners[1].supplied_by` `synthetic` LF `x` | `books.py` | exit 3; `Stop: B1`; `Row or input: books_profile.partners[1].supplied_by`; `Detail: must not contain a pipe (|) or a line break` |
| T7 | K95, `adjustments[1].reason` with a pipe | `books_report.py` | exit 3, the same lines with ref `books_profile.adjustments[1].reason`; `--out` not created |
| T8b | K94, `SH1` renamed `SH|1` in `counterparties` and in the K94-001 adjustment | `books.py` | exit 3, ref `books_profile.counterparties[4].code` |
| T9 | K94, `directors[1].supplied_by` with a pipe | `books.py` | exit 3, ref `books_profile.directors[1].supplied_by` |
| T10 | K93, `partnership_shares[2].source` with an LF | `books.py` | exit 3, ref `books_profile.partnership_shares[2].source` |
| T11 | K92 run B, `opening_debts[1].id` `OD|1` | `books.py` | exit 3, ref `books_profile.opening_debts[1].id` |
| T15 | K95, `partners[1].supplied_by` with a pipe and `entity.value` `trust` | `books.py` | exit 3, stop B9 (B9 comes before the text check, H1.4) |
| T16 | K95, `partners[1].supplied_by` with a pipe and `year_end.value` `12-30` | `books.py` | exit 3, the T6 stop with ref `books_profile.partners[1].supplied_by` (B1 in `check_profile` comes before the books run that would stop B6) |
| T17 | K95, `partners[1].supplied_by` with a pipe, given as a `--profile` file (the profile block of a client file, the input without `books_profile`) | `books.py --profile` | exit 3, the T6 stop |
| T18 | K95, `partners[1].supplied_by` with a pipe and row 1 `reference` the number 5 | `books.py` | exit 1, `input error: row 1 reference must be text` (row input errors first, H1.5) |

T5 (`client_name`), T12 (attestation name), T13 (row `reference`) and T8 (the FAM1 rename, which first fails on row 10's counterparty) stay as written in `b8-expected.md`. T1 to T4 and T14 are replaced by H2.

## H2. Ruling 2: `remarks` is shown escaped, never refused

1. **No input error for `remarks`.** A row's `remarks` may hold a pipe or any line-break character. `books.py`, `books_report.py`, `books_partners.py` and `statement_of_accounts.py` all accept it.
2. **The books keep the raw text.** `books.py` does not read `remarks` (its JSON has no row text); the B3 report JSON keeps it as given, in the clarification item's `narration`.
3. **Printed in a markdown table** (the only place is the "Transactions needing clarification" table of `books-report.md`, the probe of phase 1): each `|` is printed as `\|`, and each line-break character (the `str.splitlines()` set) as one space. A CR LF pair is two characters, so it prints as two spaces. Nothing else in the text changes.
4. **Not covered (for Anthony, choice A1):** a backslash already in the narration is printed as it is, so a narration holding `\|` prints `\\|`, which a markdown reader shows as a backslash and then a bare pipe. No invented fixture has a backslash.

### H2.1 Cases (they replace T1 to T4 and T14)

| Case | Change to K95 | Run | Expected |
|---|---|---|---|
| T1 | row 31 (K95-106) `remarks` `Loan repayment | LND1 (synthetic)` | `books.py`; `books_report.py --out D` | `books.py` exit 0, stdout 382bb616. Report exit 0; in `books-report.md` the K95-106 clarification line is `| K95-106 | 2024-03-18 | BK1 | 50,000.00 out | Loan repayment \| LND1 (synthetic) | Interest split not supplied: whole amount treated as principal of L1 (LND1) | How much of this 50,000.00 paid to LND1 was interest? |`; every other line of the file equals the K95 report (md b358ec00); in `books-report.json` that item's `narration` is the raw text |
| T3 | row 31 `remarks` `Loan repayment | LND1` LF `(synthetic)` (a pipe and a line break) | as T1 | as T1, the same line `... | Loan repayment \| LND1 (synthetic) | ...`; JSON `narration` `Loan repayment | LND1\n(synthetic)` (an LF, as given) |
| T4 | row 31 `remarks` `Loan repayment` CR LF `LND1 (synthetic)`, then with U+2028 in place of CR LF (two runs) | `books_report.py` | the remarks cell `Loan repayment  LND1 (synthetic)` (two spaces) for CR LF; `Loan repayment LND1 (synthetic)` (one space) for U+2028 |
| T2 | as T3 | `books_partners.py`; `statement_of_accounts.py --period 2024` (signers P1, P2) | exit 0; `partners-report.md` and `statement-of-accounts.md` equal their K95 files byte for byte (`b4-expected.md` 4 and `b5-expected.md` 4: remarks are not printed there) |
| T14 | as T3, plus `books_profile.year_end.value` `12-30` | `books.py` | exit 3, stop B6 `the year end is not 12-31` (remarks raise nothing) |

## H3. Ruling 7: a partner's drawings row dated outside that partner's dates

1. **The flag.** The same code as the director's flag, F12, worded for a partner: `F12: Row dated outside the partner's dates: row <id>, drawings, partner <code> (from <from> to <to or open>), for the accountant`.
   - `<from>` is the `from` of the partner's first share entry and `<to or open>` the `to` of the partner's last entry (`open` when it is null), in date order of that partner's entries.
2. **When.** For each `drawings` row whose counterparty is a partner code, dated before that first `from` or after that last `to` (both days inside). Only `drawings` rows (Anthony's ruling 7); a family row charged to a partner by `drawings_partner` raises nothing. A row inside a gap between two entries of the same partner is not flagged (the ruling names before the first and after the last only).
3. **Order.** A row flag in the F12 group after F7, in posting order, as the director's F12 (`b8-expected.md` 6.1). A period with both kinds is not possible: one run is a partnership or a company.
4. **Nothing else changes:** the row posts as now, to that partner's drawings account.

### H3.1 Cases (K95, books through `books.py`; flags compared as lists, other outputs as stated)

| Case | Change to K95 | Expected |
|---|---|---|
| VP1 | VT (the five partner entries of `b4-expected.md` 5: P1, P2 1/2 to 2024-12-31; P1, P2, P3 1/3 from 2025-01-01, open) and row 40 (K95-115, 2024-11-11, drawings 15,000) counterparty P3 in place of P2 | exit 0; the 2024 flags are VT's 2024 flags with `F12: Row dated outside the partner's dates: row K95-115, drawings, partner P3 (from 2025-01-01 to open), for the accountant` placed after the F2 line and before the F3 or F5 lines; K95-115's entry is Dr 3330, Cr 1010, 15,000.00; 2025 to 2027 flags as VT |
| VP2 | partners `[P1 1/2 2023-05-31 to 2025-12-31, P2 1/2 2023-05-31 to 2025-12-31, P1 1 from 2026-01-01 open]` (all `supplied_by` synthetic, `date` 2026-11-30) | exit 0; 2026 flags hold `F12: Row dated outside the partner's dates: row K95-304, drawings, partner P2 (from 2023-05-31 to 2025-12-31), for the accountant` in the row-flag place; no F12 for K95-303 (P1, inside) or for any 2023 to 2025 row |
| VP3 | K95 as supplied | no F12 in any period (every drawings row is inside its partner's dates); K95 stdout 382bb616 |
| VP4 | function case on the date test: a P2 drawings row dated 2023-05-31 (the first `from`) and one dated 2025-12-31 (the last `to` in VP2) | neither is flagged (both days inside) |
| VP5 | VP2 with the 2026 P1 entry starting 2026-01-01 and P2 given a second entry `1/2 from 2027-01-01, open` and P1 `1/2 from 2027-01-01` replacing P1's open entry by `to 2026-12-31` | B8 holds (2026 P1 alone; 2027 halves); K95-304 (2026-05-11) lies in P2's gap between 2025-12-31 and 2027-01-01, so no F12 (H3 item 2) |

## H4. Choices for Anthony

A1. A backslash already in a narration: print as is (set here), or also print each `\` as `\\` so the escape always holds.
