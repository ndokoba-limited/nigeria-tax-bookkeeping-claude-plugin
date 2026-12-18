# Glossary

Plain-language definitions of the terms used in this repository, and the reason client data is pseudonymised before any model sees it. For the full rules, see [docs/pseudonymisation-spec.md](docs/pseudonymisation-spec.md). Not tax advice and not legal advice.

## Why pseudonymised data is used

Most rows in a bank statement are settled by local rules and scripts. A few are not: a payment with an unclear narration, or a name no rule knows. Model help can suggest a category for those rows. That help may come from an AI model running outside the user's machine, called a **worker**. A worker must never see a client's real names, account numbers, phone numbers, emails or BVNs.

So the process is:

1. Local scripts pick out only the rows no rule could settle. Settled rows are never sent.
2. Names, account numbers, phones, emails, BVNs and references in those rows are replaced with stable codes (for example `K01-P007`). Running balances and unused columns are dropped.
3. A leak check runs on the exact file to be sent. If it still finds a 10 or 11 digit number, a longer digit run, a phone, an email or a name from the client's register, nothing is sent.
4. The worker returns one suggested category per row ID. A local check rejects the whole reply if a row is missing, duplicated or extra, if a category is not on the fixed list, or if the totals no longer match to the kobo.
5. The file that maps codes back to real values stays on the user's machine and is never in this repository.

Totals, ledgers and tax figures are always computed locally from the original data. A worker's output is a suggestion only. Claude reviews every row, the owner reviews the uncertain ones, and an accountant signs off before anything is filed.

### What this does not protect

- **Pseudonymised is not anonymised.** Amounts and dates are kept so a worker can judge a row. Someone holding the bank's own records could in theory match rows back to real transactions.
- **A name that appears only in free text and is not in the client's register can pass through.** The same goes for a masked number such as `0803*****67`. Every run writes a word audit so the owner can add new names before the next send.
- **The model provider may keep what it receives** under its own terms. The client's go-ahead is recorded before the first send.

## Terms

### Data privacy

| Term | Meaning |
|---|---|
| Pseudonymised | Identifying values replaced with codes, with the key kept separately. Reversible by whoever holds the key. |
| Anonymised | Identifying values removed so that no one can trace the data back. This plugin does not claim it. |
| Exception row | A statement row that no local rule could settle. The only kind of row that may go to a worker. |
| Worker | A separate AI session on a model that runs outside the user's machine. It sees only pseudonymised exception rows. |
| Leak check | A test on the file about to be sent. Any hit blocks the send. |
| Mapping file | The local record that links each code to its real value. Never stored in this repository. |
| Register | The client's own list of counterparties and rules, kept in the client's folder. |
| Row ID | A reference for one statement row. In the books it includes a hash of the row's own content, so a changed row cannot be mistaken for the old one. |

### Bookkeeping

| Term | Meaning |
|---|---|
| Bank profile | A script module that reads one bank's export format: Moniepoint, GTBank, Stanbic IBTC or Access Bank. |
| Cash basis | Money is recorded when it moves. Unpaid invoices, stock and accruals are not captured. |
| Own-account transfer | Money moved between the client's own accounts. Neither income nor expense. Confirmed only when both rows have the same date and time, the same amount and a matching narration. |
| Reversal netting | Pairing a payment with the bank's reversal of it (marked `_RVSL`) so neither counts. |
| Suspense | The holding account for rows no rule settles. Never counted as sales. |
| Tie-out | The check that the ledger balance equals the statement balance at every month end. |
| Kobo | One hundredth of a naira. Figures are kept exact and rounded half up to the kobo only when printed. |

### Tax

| Term | Meaning |
|---|---|
| NTA 2025 | Nigeria Tax Act 2025 (Act No. 7). Applies to years of assessment 2026 onward. |
| NTAA 2025 | Nigeria Tax Administration Act 2025 (Act No. 5). |
| Old law | The earlier laws, including the Personal Income Tax Act (PITA) and the Companies Income Tax Act (CITA), that the reference files apply to years of assessment 2023 to 2025. |
| Year of assessment (YA) | The tax year for which tax is assessed. Under the old law it is based on the income of the preceding year. Under the 2026 law the tax year runs from 1 January to 31 December. |
| TCC | Tax Clearance Certificate. This plugin does not issue or apply for one. It builds a draft working table of tax payable, tax paid and tax outstanding for an accountant. |
| TIN | Tax Identification Number. |
| Reference row | One row of the law tables in `references/tax/`, with its section, page, date verified and status (VERIFIED or OPEN). Scripts read thresholds from these rows and never hard-code them. |
| Stop code | The code a script prints when it cannot go on, for example `B3` for a month-end balance that does not tie. A stop prints no figures. |
