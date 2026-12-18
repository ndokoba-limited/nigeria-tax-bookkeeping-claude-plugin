# ng-finance

## Installation

Add this repository as a marketplace, then install the plugin:

`claude plugin marketplace add ndokoba-limited/nigeria-tax-bookkeeping-claude-plugin` then `claude plugin install ng-finance@ng-finance`

To try it from a local copy instead, use the folder that holds `.claude-plugin\marketplace.json` as the marketplace source, or for a one-session test: `claude --plugin-dir "<path to this folder>"`

## Commands

| Command | What it does | Status |
|---|---|---|
| `/ng-finance:ingest` | Load bank/wallet statements, rebuild running-balance order, net reversals, run integrity checks | Ready |
| `/ng-finance:categorize` | Categorise statement rows with Nigerian narration rules and the counterparty register; the books layer gives each row its books category, counterparty and transfer pair | Ready |
| `/ng-finance:books` | Books input from the raw statements, then cash-basis books for every period: cash book, journal, ledgers, customer and supplier ledgers, trial balance, profit and loss, financial position, monthly cash flow, clarification list, partner shares | Ready |
| `/ng-finance:reconciliation` | Books mode reads the books' month-end tie-out; statement-only mode runs the ingest checks; no timing items, no difference list, no report file of its own | Ready, built on the ingest and books scripts |
| `/ng-finance:financial-statements` | Draft seven-part statement of accounts for one period from the books, attestation block unsigned | Ready |
| `/ng-finance:close-management` | Month-end checklist over ingest, books and reconciliation | Checklist only, no script of its own |
| `/ng-finance:tax-status` | Summarise tax position per year and regime via tax-tagging, tax-tests and income-computation | Guide only, computes nothing |
| `/ng-finance:tcc-pack` | Build the TCC table per year and an evidence index | Ready |

## Skills

| Skill | Purpose | User-invocable | Status |
|---|---|---|---|
| `ingest` | Load bank/wallet statements via bank profiles, rebuild running-balance order, net reversals, run integrity checks | yes | Ready |
| `categorize` | Categorise rows with Nigerian narration rules and the client counterparty register; books layer with `assign`, `counterparty` and `side` | yes | Ready |
| `books` | Books input bridge (`books_input.py`) and cash-basis books, reports and partner shares (`books.py`, `books_report.py`, `books_partners.py`) | yes | Ready |
| `reconciliation` | Ledger against statement at every month end (books mode) and the ingest checks (statement-only mode) | yes | Ready, built on the ingest and books scripts |
| `tax-status` | Entry point summarising tax status per year and regime | yes | Guide only, computes nothing |
| `tcc-pack` | TCC table per year (profits or chargeable income, tax payable, paid, outstanding) and an evidence index | yes | Ready |
| `tax-tagging` | Tag transactions for VAT, withholding tax and stamp duty by date and regime | no | Stub, not built yet |
| `tax-tests` | Threshold tests read from references, never hard-coded | no | Ready |
| `income-computation` | Partnership share, personal income tax, company income tax, preceding-year basis | no | Ready |
| `close-management` | Small-client month-end checklist over ingest, books and reconciliation | yes | Checklist only, no script of its own |
| `financial-statements` | Draft statement of accounts per period for the taxpayer to attest, `statement_of_accounts.py` | yes | Ready |

## Example workflows

1. ingest -> categorize -> reconciliation -> tax-status -> tcc-pack
2. ingest -> books (the bridge runs categorize) -> reconciliation -> financial-statements

## MCP integration

None. .mcp.json is empty on purpose: the plugin works on local files only, and client statements are never copied into the plugin or sent to a worker.

## Configuration

Each client has `clients/<client>.local.md` built from `clients/_template.local.md`. Real profiles live in the user's own project, never in this plugin.

## Licence

Layout and conventions adapted from Anthropic's finance plugin (knowledge-work-plugins, v1.3.0), Apache License 2.0. See LICENSE and LICENSE-NOTES.md.

## Disclaimer

This plugin assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.
