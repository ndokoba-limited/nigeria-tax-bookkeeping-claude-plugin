---
name: books
description: Use when turning a client's bank or wallet statements into bookkeeping records for an accountant or a lender. Builds the books input from the raw statements (ingest checks, reversal netting, own-account transfer matching and categorisation from the client's register and four default rules), then the cash-basis books for every period in the client's books profile, a partnership, a company or an individual: cash book, journal, ledgers, customer and supplier ledgers with the unassigned lists, trial balance, profit and loss, statement of financial position, monthly cash flow for a lender, the list of transactions needing clarification, the hand-off to the accountant and, for a partnership, each partner's share and current account. Use when asked to keep or update a client's books, show a lender that records are kept, prepare books for an accountant, or see how a business is doing from its bank statements.
argument-hint: "<client>"
---

# books

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 5.5, jobs B0 to B9). Cash basis only: the books are reconstructed from bank and wallet statements. Customers' unpaid invoices, stock and accruals are not captured. Every output's first line says it is a bookkeeping record for the accountant, not audited accounts, not an attestation and not tax advice.

## Data rule

Statements and the client file are client data. Run every command locally on the client's own folder. Never copy statements, rows or outputs into this plugin, and never send them to a worker. The scripts print counts, codes and row ids, never a narration, a name or an account number.

## What you need

- The client's raw statements, one sub-folder per bank under `<client folder>/raw/`, named by the bank profile: `moniepoint`, `gtb`, `stanbic` or `access` (as the `ingest` skill says).
- The client file `<client folder>/<client>.local.md` with two blocks: the "Categorise register" and the "Books profile" (see `clients/_template.local.md` in this plugin). In the register, each `own_accounts` item needs `number`, `name_fragment` and `code`, the books profile account code of that statement.
- The client code and name, for the reports.

## Steps

`${CLAUDE_PLUGIN_ROOT}` stands for this plugin's folder; Claude Code fills it in when it loads the skill. If `python` does not start Python 3, use the full path to a Python 3 interpreter, or `py -3` on Windows.

1. Build the books input from the statements:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/books_input.py" --client "<client folder>/<client>.local.md" --raw "<client folder>/raw" --code <client code> --name "<client name>" --out "<client folder>/reconciled/books/books-input.json"`

   It loads every bank folder through its bank profile, maps each statement to a books profile account, runs the ingest checks, nets bank-marked reversals, confirms own-account transfers, gives each row its category (from the register's rules and four default rules: bank charges, card purchases, capital or investment words, refunds), its counterparty and its transfer pair, and writes the books input. It never edits a row; adjustments in the books profile are applied by the books scripts. Read its summary: rows and checks per account, the date coverage, reversal and transfer pairs, the count per category and the unsettled rows.

2. Run the books for every period of the profile:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/books.py" "<client folder>/reconciled/books/books-input.json" --profile "<client folder>/<client>.local.md"`

   It prints the books as JSON (journal, trial balance, ledgers and flags per period, and the month-end tie-out) and writes no file.

3. Write the reports:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/books_report.py" "<client folder>/reconciled/books/books-input.json" --profile "<client folder>/<client>.local.md" --out "<client folder>/reconciled/books"`

4. For a partnership, write the partner report:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/books_partners.py" "<client folder>/reconciled/books/books-input.json" --profile "<client folder>/<client>.local.md" --out "<client folder>/reconciled/books"`

   It refuses a company or an individual (input error).

Each command exits 0 on success, 3 on a stop (the stop block on stdout) and 1 on an input or usage error (one line on stderr). Stop at the first command that does not exit 0.

## The bridge's rules (step 1)

- **`--out`:** must end in `.json`; must not be the client file, be inside the raw folder, be inside this plugin or be a folder; if the file already exists it must be a books input for the same client code (it is then replaced). Otherwise input error, nothing written.
- **Files in raw:** a file directly in the raw folder, a sub-folder inside a bank folder, or a file in a bank folder that the bank's pattern does not match (`*.xlsx` for Moniepoint and Stanbic, `*.pdf` for GTBank and Access) stops the run (I2). `desktop.ini`, `Thumbs.db` and names that start with a dot are ignored.
- **A stop writes nothing and deletes nothing.** When the `--out` file already exists, the stop block ends with `Output: nothing written; the file at --out is from an earlier run`: that file is not the result of this run.
- **Date coverage:** only Moniepoint gives a stated date range. For each Moniepoint account the bridge prints the dates its files cover and one `Not covered:` line for each part of a books period with no statement, a gap between two files included. For a GTBank, Stanbic or Access account it prints `range not read` with the first and last row dates and no `Not covered:` line: check those accounts' statement dates yourself. Missing dates do not stop the run.
- **Own-account transfers:** a pair is confirmed only when both rows have the same date and time to the second, the same amount, and a narration that matches the register's `transfer_pattern`. Any other candidate stops I8. There is no way past an I8 stop yet: a transfer between a bank that gives times and one that gives dates only (Stanbic), or a same-bank pair whose times differ, cannot be booked today. That form is to be decided before the first real run that has one.
- **An account with no rows:** accepted when its files state zero totals and opening and closing balances equal to the profile's `opening_balance`; it is printed as 0 rows with no row checks run. Stanbic and Access state no totals, so a dormant Stanbic or Access account stops I6 and blocks the whole run.
- **Banks tried:** the bridge has been run on invented Moniepoint and Stanbic files only. GTBank and Access exports have not been tried through it; check one real export locally before relying on it.
- **Currency:** naira only. An account in another currency stops I5.

## Outputs

In the `--out` folder of steps 3 and 4, one report per run covering every period:
- `books-report.md` and `books-report.json`: per period the cash book, the customer and supplier ledgers (receipts per customer and payments per supplier by register code, with the receipts and payments that have no known counterparty listed as unassigned, never guessed), the profit and loss account (cash basis), the statement of financial position, the monthly cash flow for a lender (pass-through money shown apart from sales) and the flags; then the hand-off to the accountant (the cash-basis profit per period, and per partner for a partnership) and "Transactions needing clarification" (S in suspense, I interest split not supplied, H paid out more than was held, E paid against an estimated opening debt).
- `partners-report.md` and `partners-report.json` (partnership): each partner's share of profit under the ratio in force, current accounts, and the display-only rounding lines.

The journal, the ledgers, the trial balance and the month-end tie-out are in the JSON that `books.py` prints, not in `books-report.md`. No debtor or creditor balance is shown from invoices: invoices are not a books profile key in this step.

## How the books treat money

- Unknown credits and debits go to suspense (2300) and are never sales.
- The four default rules: bank charges are an expense (6100); a card purchase is an other expense (6900) and a card-terminal credit goes to suspense; a refund received is other income (4100), not sales, and a refund-worded payment goes to suspense; a row with capital or investment words goes to suspense.
- Funds held for others (family or third parties named in the profile) are a liability; a family debit with nothing held is family support, recorded as drawings.
- Gifts received are held in equity, not revenue and not shared.
- A loan received is a liability; a repayment reduces it, split into interest only where the loan schedule gives the interest.
- Drawings are not expenses. Fixed assets are at cost, with no depreciation.
- Own-account transfers and netted reversals are neither income nor expense.
- A company has share capital, directors' loan accounts and a retained result; an individual has income by source, with own-account transfers excluded.

## Stops

The bridge (step 1), in the order checked; the profile stops B1, B9 and B10 come first, as the books scripts raise them:

| Code | Stops when |
|---|---|
| I1 | the client file has no Categorise register, the register has no `own_accounts` or `transfer_pattern`, an `own_accounts` item lacks `number`, `name_fragment` or `code`, or two items share a number or a code |
| I2 | a raw sub-folder is not a known bank profile or holds no file of that bank's type, or the raw folder or a bank folder holds a file or folder the bridge does not read |
| I3 | a statement's account is not in `own_accounts`, an `own_accounts` code is not a books profile account, a books profile account has no statement, or two statements map to one account |
| I4 | the bank profile flagged a row or a file: a status other than COMPLETED, a negative amount, a broken balance chain, or a gap between date-chunked files |
| I5 | a currency other than NGN, an amount that is not a whole number of kobo, or a date-time that does not read |
| I6 | an ingest check failed, or an account with no rows does not meet the rule above |
| I7 | the first statement's opening balance differs from the account's `opening_balance` in the books profile |
| I8 | an own-account transfer candidate is not confirmed, or one row is in two pairs |
| I9 | the register's rules cannot be applied: a rule that is not an object, has no name, a name used twice, no field, no valid pattern, a `base` that names no rule, a wrong type, a `category_priority` name with no rule, a rule with `assign` that is not in `category_priority`, an unknown category, a family rule with no counterparty, a bad `side` |

The books (steps 2 to 4); the Reason line prints the full wording:

| Code | Stops when |
|---|---|
| B1 | the books profile is missing, or has a key the script does not know or an item without `supplied_by` and `date` |
| B2 | a row's account is not listed in the books profile |
| B3 | a bank ledger balance differs from the statement balance at a month end (the first difference only) |
| B4 | a row cannot be mapped to an account (category, side, counterparty or role), or an asset, adjustment or opening debt names a row or counterparty that does not fit |
| B5 | an own-account transfer pair is not exactly two rows on two accounts, opposite sides, same amount and date-time |
| B6 | the accounting periods do not fit the year end and commencement date, leave a gap or overlap, or a row falls outside every period |
| B7 | a loan row does not fit the loan schedule |
| B8 | partner shares do not sum to 1, overlap, leave a gap, or change inside a period |
| B9 | the entity is not partnership, company or individual |
| B10 | an amount is negative or not a whole number of kobo, a row has both or neither of debit and credit, or a row id is used twice |
| B11 | the trial balance or the statement of financial position does not balance |

A row id is `<account code>-<YYYYMMDD>-<nn>-<h>`, with `h` taken from the row's own date-time, amounts, balance, reference and narration. An adjustment or a loan repayment in the profile names a row by this id; if a later statement moves or changes that row, its id changes and the books stop B4 or B7 on the old id instead of posting to the wrong row.

Anything else that cannot be read ends as one stderr line, `input error: the inputs could not be read (<error type>)`, exit 1.

## Never

- Counts pass-through money, an unmatched credit or a gift as revenue.
- Edits, deletes or reorders a client's row to make a check pass.
- Makes the tax adjustment of profit, presents the figures as anything but a cash-basis bookkeeping record (not accrual, not audited), signs, attests, files or sends anything.
- Writes into this plugin's folder.
