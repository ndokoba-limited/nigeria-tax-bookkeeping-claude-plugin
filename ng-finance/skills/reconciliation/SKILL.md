---
name: reconciliation
description: Use when checking that a client's books agree with their bank or wallet statements, or that the statements themselves hold together, before a statement of accounts, at month end, or when a balance looks wrong. Books mode reads the month-end tie-out of the cash-basis books (ledger balance against statement balance for every bank account and month end) and shows where the first difference is. Statement-only mode, before any books exist, runs the ingest checks on one bank's statements: balance reconciliation, duplicates, running-balance contiguity, sign convention, outliers, reversal netting and an independent recount where the bank profile has one. Also explains the own-account transfers, reversals and suspense rows that the books input and the books list.
argument-hint: "<client> <bank or account> [period]"
---

# reconciliation

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built from existing scripts (Step 5.5, skill text B9); it has no script of its own. Not built: a list of every ledger difference, Nigerian timing items (card-terminal and transfer narrations that post in a later period than their stated date), and a reconciliation report file in markdown or JSON.

## Data rule

Runs locally on the client's own folder. Never copy statements, rows or results into this plugin, and never send them to a worker. Never adjust a row or a balance to make a check pass.

## Steps

`${CLAUDE_PLUGIN_ROOT}` stands for this plugin's folder; Claude Code fills it in when it loads the skill. If `python` does not start Python 3, use the full path to a Python 3 interpreter, or `py -3` on Windows.

### Books mode (the books exist)

1. Run the books as the `books` skill says (its steps 1 and 2):

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/books.py" "<client folder>/reconciled/books/books-input.json" --profile "<client folder>/<client>.local.md"`

2. Exit 0: read `tie_out` in the printed JSON. It has one line per bank account and month end, from the month the account was opened to the last period end, with the ledger balance and the statement balance (the balance after the account's last row dated on or before that month end, or its opening balance before any row). On exit 0 every line ties: ledger equals statement.

3. Exit 3 with `Stop: B3`: the books stopped at the first month end where a ledger balance differs from the statement balance, for example `Row or input: BK1 2023-09-30: ledger 62,407.51, statement 62,407.50`. Only that first difference is shown; there is no list of all of them. Go to statement-only mode for that account to find the break.

### Statement-only mode (no books needed)

1. For one bank's folder:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/load_statement.py" --bank <moniepoint|gtb|stanbic|access> --dir "<client folder>/raw/<bank>" --out "<client folder>/reconciled/<bank>-checks.json"`

   The `--out` folder must exist first: `load_statement.py` does not make it, and ends in an error if it is missing. Make `<client folder>/reconciled/` once if the client folder has none.

2. Read the PASS and FAIL lines per account: #1 balance reconciliation (opening derived from the first row, plus credits, less debits, against the stated closing), #2 duplicates, #3 running-balance contiguity (breaks under ₦1 are reported and do not fail), #6 sign convention, #12 outliers (information only, fee lines left out), reversal netting (a `_RVSL` reversal with no clean base row fails), and #11 an independent recount where the profile has one (Moniepoint). The `--out` file holds the counts and, for a break, the first ten material breaks and the reversal orphans by row position. It holds no rows and no ledger.

3. Statement-only mode checks the statements; it does not list ledger differences.

4. `load_statement.py` does not print the bank profile's flags: a status other than COMPLETED, a negative settlement amount, a broken balance chain, a chain tie (two rows that start at the same balance) or a gap between date-chunked files. The books input bridge (`books_input.py`, the `books` skill's step 1) stops on the first four (I4) and counts the chain ties in its summary. Run the bridge to see them.

## Items the books list for you

- **Own-account transfers:** confirmed only when both rows have the same date-time, the same amount and a narration matching the register's `transfer_pattern`. Any other candidate stops the bridge (I8) on that row's id. There is no way past I8 yet (see the `books` skill).
- **Reversals:** a bank-marked reversal pair is netted to "reversed, no effect"; an unmatched reversal fails the reversal-netting check (bridge stop I6).
- **Suspense:** rows posted to suspense (no rule settles them, or a default rule such as capital or investment words sends them there) are listed as S in "Transactions needing clarification" in `books-report.md`, with any interest split not supplied (I), payments above what was held (H) and payments against an estimated opening debt (E).
- **Coverage:** the bridge prints the dates each Moniepoint account's files cover and a "Not covered" line for each part of a books period with no statement. Other banks give no stated range; check their dates yourself.

## Outputs

None of its own: the `tie_out` lines and the B3 stop from `books.py`, the PASS and FAIL lines and the `--out` checks file from `load_statement.py`, and the bridge's summary and stops.

## Stops

- B3 (books mode): a ledger balance differs from the statement balance at a month end; the first difference only.
- Any other books stop or bridge stop: see the `books` skill.
- A FAIL line in statement-only mode is not a stop of this skill, but it means the statements do not hold together: investigate it to its cause before building or trusting the books.

## Never

- Adjusts, deletes or reorders a row or a balance to make a check or a tie-out pass.
- Reports a reconciliation as complete while a check fails or the books stop.
- Writes into this plugin's folder.
