---
name: close-management
description: Use at month end for a small client, when asked to close the month, update the books, or show what is still left to categorise. A checklist with no script of its own: check the month's statements, build the books input, run the cash-basis books and their reconciliation for the period that holds the month, then list the rows still unsettled (in suspense) and other items needing clarification, and read the month's line of the monthly cash-flow view for a lender. Stops at the first failing check or stop and never closes a month with one.
argument-hint: "<client> <month>"
---

# close-management

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: documentation only (Step 5.5, job B9). It runs the commands of the `ingest`, `books` and `reconciliation` skills in order and has no script of its own. The books have no month argument: they run for every period in the client's books profile, and the month is read from the outputs of the period that holds it.

## Data rule

Everything runs locally on the client's own folder. Never copy statements, rows or outputs into this plugin, never send them to a worker, and never delete or edit a client's rows.

## Checklist

Do the steps in order. Stop at the first step that fails, tell the user why, and do not go on: a month with a failing check or a stop is not closed.

1. **Statements in place.** The month's exports are in the client's bank folders under `<client folder>/raw/<bank>/` (`ingest` skill, step 1), with nothing else in those folders: a stray file or sub-folder stops the books input (I2).
2. **Statement checks.** For each bank folder run the `ingest` command (`load_statement.py`, see the `reconciliation` skill's statement-only mode). Every line must be PASS (#12 outliers is information only).
3. **Books input.** Run the `books` skill's step 1 (`books_input.py`). It must exit 0. Read its summary:
   - rows per account and the checks passed;
   - the `Not covered:` lines: a part of the month in such a line means a Moniepoint statement for those days is missing; for a bank with `range not read`, check that the statement reaches the end of the month;
   - the count of unsettled rows (`uncategorized`).
   If it stops, the stop block names the cause (for example I8, an own-account transfer that cannot be paired, which has no way past yet). An older `--out` file left after a stop is from an earlier run.
4. **Books.** Run the `books` skill's steps 2 and 3 (`books.py`, `books_report.py`), and step 4 (`books_partners.py`) for a partnership. Each must exit 0.
5. **Reconciliation.** In the `books.py` JSON, every `tie_out` line for the month end must show the ledger equal to the statement (`reconciliation` skill, books mode). A B3 stop names the first month end that does not tie.
6. **What is left.** From `books-report.md`, for the period that holds the month:
   - "Transactions needing clarification": the rows in suspense (S), interest split not supplied (I), paid out more than was held (H), paid against an estimated opening debt (E);
   - the flags of the period;
   - the monthly cash flow (lender view), the line for the month.
   A loan repayment with no loan in the schedule is not listed: it stops the books (B7) at step 4.
7. **Report to the user:** the month, the accounts covered and any days not covered, the counts of unsettled rows by list, and the month's cash-flow line. Rows in suspense are settled by adding register rules or profile adjustments, then the checklist is run again from step 3.

## Outputs

None of its own: the outputs of the `ingest`, `books` and `reconciliation` steps, in the client's folder.

## Stops

The stops of the steps it runs: the ingest FAIL lines, the bridge stops I1 to I9, the books stops B1 to B11 (see the `books` skill).

## Never

- Closes a month with a failing check, a stop, or a tie-out line that does not tie.
- Deletes, edits or reorders a client's rows, or changes a balance to make a check pass.
- Counts a suspense row, funds held for others or a gift as revenue.
- Writes into this plugin's folder, or signs, files or sends anything.
