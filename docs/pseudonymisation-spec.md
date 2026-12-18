# Pseudonymisation spec: client data sent to workers

> **Note for readers of this repository.** This is the working design the plugin was built to, published as written. Two documents it cites are internal and not in this repository: `docs\model-selection.md` and `Book Keeping VA\docs\book-keeping-VA_1strun.md`. The folder paths, the OpenCode session handling and the plan step numbers describe the owner's own setup. For plain-language definitions and the limits, see [GLOSSARY.md](../GLOSSARY.md).

**Date:** 2026-10-21
**Status:** APPROVED by owner 2026-10-21 (with the `opencode.log` check in §9 and §10). Built in plan Step 4 (pseudonymisation component). Owner confirmed on 2026-10-21: exception rows only; `work\` folder; no running balances; bank words kept; collision check; first-send narration check; `work\` deletion and OpenCode session clearing after check 2.
**Decision:** owner, 2026-10-21. OpenCode workers use a non-local model provider, so they get only pseudonymised extracts of client data (the "anonymised extracts" option in `Book Keeping VA\docs\book-keeping-VA_1strun.md` §3).

## 0. Rule
- OpenCode workers build and maintain the plugin.
- They may also do run-time judgement work, such as suggesting categories for exception rows, but only on pseudonymised extracts built to this spec.
- Real client statements never go to a worker. All runs on real data are Claude plus local scripts.

## 1. Where things live

| Item | Location | Ever in `ng-finance\`? |
|---|---|---|
| Original statements and ledgers | `Book Keeping VA\clients\<client>\raw\`, `\reconciled\` | Never |
| Mapping file (real value to code) | `Book Keeping VA\clients\<client>\pseudonym-map.json` | Never |
| Per-run restore table (exact original text per replacement) | `Book Keeping VA\clients\<client>\worker-runs\<run-id>\restore.json` | Never |
| Per-run log | `Book Keeping VA\clients\<client>\worker-runs\<run-id>\log.json` | Never |
| Disguised extract for the worker | `ng-finance\work\<run-id>\extract.csv` (gitignored) | Yes, only for the run; deleted by Claude after check 2 passes |
| Worker reply | `ng-finance\work\<run-id>\reply.csv` (gitignored) | Yes, only for the run; deleted with the extract |
| Scripts (generic, no client data) | `ng-finance\ng-finance\scripts\` | Yes |
| Planted-identifier test fixtures (all fake) | `ng-finance\ng-finance\evals\pseudonymisation\` | Yes |
| OpenCode session history (prompts, file reads, replies) | Outside `ng-finance\`, in the OpenCode data folder `C:\Users\<user>\.local\share\opencode\`: `opencode.db` (tables `session`, `message`, `part`, `event`), plus `tool-output\` and `log\opencode.log` | No; cleared per run (§9) |

Where OpenCode keeps sessions: the OpenCode troubleshooting docs (opencode.ai/docs/troubleshooting) place sessions, messages and logs under `~/.local/share/opencode/`. On this device, OpenCode 1.18.30 keeps them in `opencode.db` there (`opencode db path`, checked 2026-10-21). Re-check this path whenever OpenCode is updated.

Claude runs every step that touches original data, locally, from `Book Keeping VA\`. The worker sees only `ng-finance\work\<run-id>\extract.csv`.

## 2. Codes

- Stable per client: the same real value gets the same code in every run. New values are appended to the mapping file; existing codes never change or get reused.
- Format: `<client code>-<type><number>`, for example `K01-P007`. The client code is itself a pseudonym (`K01`, `K02`...); the real client name is only in the local mapping file.

| Type | Code letter | Example |
|---|---|---|
| Person or business name | P | `K01-P007` |
| Account number (NUBAN or wallet) | A | `K01-A003` |
| Phone number | T | `K01-T002` |
| Email address | E | `K01-E001` |
| BVN | B | `K01-B001` |
| Transaction reference or session ID | R | `K01-R0412` |

- Matching uses a normalised form (upper case, single spaces, punctuation stripped, digits only for numbers, `+234` and leading `0` phone forms treated as the same number). The code identifies the entity. The exact original text of each replacement goes into the per-run restore table, so re-identification gives back the original byte for byte.
- Structural tokens the worker needs are kept, not coded, from a fixed list in the bank profile (for example the `_RVSL` reversal suffix, `NIP`, `POS`, `ATM`, `USSD`, `TRANSFER`).
- Before replacing, the script checks that no code string already appears in the original data (collision check). If one does, the run stops.

## 3. Disguising, in this order

1. **Load** the statement with its bank profile. Give every row a row ID (`<run-id>-<seq>`) and keep it in the local original. Claude and the local scripts apply the local rules first. **Only the rows they could not settle (the exception queue) go on to the next steps and are sent.** Settled rows are never sent.
2. **Replace by column.** Each bank profile marks its columns: `name`, `account`, `phone`, `email`, `bvn`, `reference`, `free_text`, `keep`. Marked columns are replaced whole with codes. `keep` columns (date, debit, credit, channel/type) pass through unchanged.
3. **Scan free text.** In narration and any `free_text` column, replace:
   - every name in the client counterparty register (`clients\<client>.local.md`), including recorded variants (surname first, initials, nicknames). Matching is longest first, case-insensitive, on word boundaries;
   - any number, phone or email that matches the patterns in §4. Coding: email E; 11 digits matching the phone pattern T, other 11 digits B; 10 digits A; 12 or more digits R.
4. **Drop columns the worker does not need:** running balance, balance before/after, value date if not used, and any column the bank profile does not list. Fewer columns means fewer ways to match rows back to the bank records.
5. **Write** the extract with only: `row_id, date, debit, credit, channel, counterparty, narration`.

## 4. Leak check (blocks the send)

Run on the extract file as it will be sent. Text columns are checked after spaces, dots and dashes between digits are removed, so that `080 3123 4567` is still caught. Amount and date columns must parse as numbers and dates only; anything else is a failure.

| Check | Pattern | Allowed hits |
|---|---|---|
| NUBAN | any run of exactly 10 digits | 0 |
| BVN | any run of exactly 11 digits | 0 |
| Any longer digit run | 12 or more digits | 0 |
| Phone | `(\+?234` or `0)` then `[789][01]\d{8}`, including the international `+` form | 0 |
| Email | `[^\s@]+@[^\s@]+\.[^\s@]+` | 0 |
| Known names | every register name, variant and name token of 4+ letters (case-insensitive, word boundary) | 0 |

Any hit stops the run. Nothing is sent, the hits go into the log as row ID, column and check name, and the actual text stays out of the log. Claude fixes the bank profile or the register and runs it again.

> **APPROVED by owner 2026-10-22** (proposed the same day; amended on approval: the control applies before every real send, and the audit lists new words).
> **Known limits and the control for them.** The leak check and the disguise step catch a name only if it is in the client register or sits in the counterparty column. A person's or business's name in free-text narration that is not in the register passes through both (test `TestKnownLimits`: an unregistered fixture name was not blocked). A masked number such as `0803*****67` also passes, because the `*` characters break the digit run (same test). Foreign numbers of 12 or more digits are blocked as long runs (`+44 7700 900000` was blocked). The 10, 11 and 12+ digit rules stay as they are. Control: every run writes a non-blocking word audit to the run folder under the client directory (`worker-runs\<run-id>\word-audit.json`; never to `ng-finance\` or the console): each distinct alphabetic word in the sent columns that is not a bank keep-token, not part of a code and not a register name word, with its count, plus the list of those words not seen in any earlier audit for that client. The words already seen are kept in `clients\<client>\seen-words.json` (client folder only, never in `ng-finance\`) and updated after each audit. Before every real send, not only the first (new counterparties appear each month), Claude reads the new-words list with the owner and adds every person or business name found to the register, then repeats the run. Masked numbers are recorded as a residual risk: they show only part of a number, and the owner decides whether to code them in a later change.

## 5. Check 1: disguise round trip (local, before sending)

Original → disguised → re-identified (mapping file + restore table) must equal the original exactly, for every column that is sent: same row IDs, same values, compared field by field after the same serialisation. Columns dropped in §3 step 4 are never sent, so they are not part of the round trip. Any difference stops the run.

## 6. What the worker gets and returns

- **Gets:** the extract (amounts and dates kept, so it can judge rows), the fixed category list with its version, and the generic narration rules. It does not get the mapping file, the register, real names, balances or other clients' data.
- **Returns:** `reply.csv` with exactly three columns: `row_id, category, reason`. `category` must come from the fixed list. An `uncertain` category is allowed for rows it cannot judge. `reason` is one short sentence.
- **Never a source of figures.** Totals, ledgers and tax figures are always computed locally from the original data. The worker's output only supplies a suggested category per row ID.

## 7. Check 2: merge (local, after the worker replies)

Join `reply.csv` to the local original by `row_id`. All of these must hold:
- every row ID sent appears exactly once;
- no row IDs that were not sent;
- no columns other than `row_id, category, reason`;
- every category is in the fixed list (same version that was sent);
- the merged rows' debit and credit totals equal the totals of the same row IDs in the local original, to the kobo.

Any failure rejects the whole reply. Nothing is merged and the reason is logged.

## 8. Per-run log (`worker-runs\<run-id>\log.json`)

Run ID, date and time, client code, source files (names only), bank profile and version, category list version, rows in the statement, rows sent (exception rows), columns sent, codes by type (new and reused), leak-check result per check, check 1 result, SHA-256 of the extract as sent, SHA-256 of the reply, OpenCode session ID, check 2 result per test, rows by category, `uncertain` count, `work\<run-id>\` deleted (yes/no), OpenCode session cleared and verified (yes/no), overall pass/fail. No real values in the log.

## 9. After each run (pass or fail)
1. **Before sending:** start a fresh OpenCode session for the run (`oc_new_session`), so the session holds only that run. Record its session ID.
2. **Log first:** write the check 2 result to the run log, whether it passed or failed.
3. **Delete `ng-finance\work\<run-id>\`** (the extract and the reply), pass or fail. Record it in the log.
4. **Clear the OpenCode session:** `opencode session delete <sessionID>`. Then check that `opencode.db` has 0 rows for that session ID in `session`, `message`, `part` and `event` (`aggregate_id`), and that `tool-output\` holds nothing from the run. Also search `log\opencode.log` for anything from the run: the run ID, a sample of the codes sent, and sample lines of extract text. If the log holds run content, clear or trim it, and record what was found and what was removed (no real values). Record the result in the log.
5. If any rows or files remain, stop and report to the owner. Do not edit the database by hand without the owner's approval.

How `session delete` treats the `event` table and `tool-output\` is to be tested on a fake run in Step 4, before any real use. The same fake run tests whether OpenCode writes request content to `log\opencode.log`. If it does, set a lower log level in `ng-finance\opencode.json`, then `/mcp` Reconnect switchboard, and repeat the test.

## 10. Tests before real use

The scripts must pass a test suite on fake fixtures with planted identifiers before they are run on any real client:
- fake names in narration in upper, lower and mixed case, surname first, with initials, inside a longer vendor name, and split by double spaces;
- fake 10-digit and 11-digit numbers, phones in `080...`, `+234 80...` and spaced forms, emails;
- a code-collision case;
- the leak check must flag the raw fixture on every planted item, and pass the disguised fixture with 0 hits;
- check 1 must give an exact round trip;
- check 2 must reject: a missing row, a duplicate row, an extra row, an unknown category, an extra column, and a reply whose merge breaks the totals.

- §9 must leave 0 session rows and an empty `work\<run-id>\` after a fake run.
- After a fake run, `log\opencode.log` must hold none of that run's planted values, codes or extract text (at the log level set in `opencode.json`).

All fixture values are made up and must not match any real client, account or person. The tests are re-run whenever the scripts, a bank profile or the category list changes.

## 11. Limits

- Worker categories are suggestions only. Claude reviews every row; the owner reviews the `uncertain` ones and any Claude flags; the accountant signs off before anything is filed.
- Pseudonymisation is not anonymisation. Amounts and dates are kept, so in theory someone holding the bank records could match rows back to real transactions.
- Clearing the local session does not clear the model provider's copy. The provider may keep prompts and replies under its own terms. Those terms are recorded per model in `docs\model-selection.md` (plan Step 3.5), and the owner decides there which terms are accepted, before any real send.
- Names in marked name columns are always coded, whatever the register says. A name that appears only in free narration is caught only if it is in the register: the narration scan and the leak check's name list both come from the register, so neither can catch a name the register lacks. Keep the register complete before each run, and Claude reads a sample of disguised narration before the first send for each client and bank.
- Before the first send for any client, that client's go-ahead is recorded (see `book-keeping-VA_1strun.md` §3).
