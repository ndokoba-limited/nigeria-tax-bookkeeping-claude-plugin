---
name: categorize
description: Use when categorising a client's ingested bank or wallet statement rows, or when writing or fixing the client's Categorise register. Covers the Nigerian narration rules (bank charges, card-terminal purchases, capital or investment words, refunds), the client's counterparty rules for customers, suppliers, lenders, partners, family, gifts, capital introduced, partnership drawings, dividends and share capital, the "side" key for a counterparty who both pays and is paid, transfers between the client's own accounts (check #5), reversals, and the exception queue of rows no rule settles. Use when the books show rows in suspense, when a new customer, supplier or family member appears in the statements, or when asked which rows are revenue and which are not.
argument-hint: "<client> [period]"
---

# categorize

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 4 part 1, rules engine; Step 5.5 jobs B1 and B9, the books layer). `scripts/categorize.py` has no command of its own: for the books, the `books` skill's step 1 (`scripts/books_input.py`) runs it on all of a client's accounts together. Exception-queue sends to a worker follow Step 4 part 2 (pseudonymisation).

## Data rule

Runs locally on rows from `ingest`. The client's counterparty rules live in their own `<client>.local.md`, outside this plugin. Rows no rule settles are the exception queue; only pseudonymised exception rows may go to a worker, after the leak check reports 0 hits and the client's go-ahead is logged.

## How it works

- `scripts/categorize.py` assigns exactly one category per row (check #8). Unsettled rows stay `uncategorized`.
- **Nigerian narration rules** (`DEFAULT_RULES`): card-terminal purchases (`POS purchase`, `POS transfer at`, `ATM transfer at`), capital or investment keywords, refunds, bank fees (VAT, stamp duty, SMS alert and ATM charges). Terminal narrations are matched first so a vendor's name cannot read as a capital keyword.
- **Client register**: the first ```json block under a "Categorise register" heading in `<client>.local.md` (read by `scripts/client_register.py`). It adds or overrides rules by name (family counterparties, project beneficiaries, household items), sets `category_priority`, and lists the client's own accounts for internal-transfer matching.
- Rules are data: field + regex (or a base rule), minus excluded rules. Later categories in the priority list override earlier ones; reversal-netted rows become `reversed_no_effect` last.
- **Check #5** (`find_internal_transfers`): transfers between the client's own accounts are confirmed only when the counterpart row has the same time and amount and a narration matches the register's transfer pattern; anything else is listed as ambiguous, not netted.
- `breakdown(df, cat)` gives rows, debit and credit per category for the working papers.

## The books layer

`books_categorize` gives each row a category, a counterparty code and a transfer pair id for the books, on a frame of all the client's accounts. The books input bridge calls it after the ingest checks, reversal netting and check #5.

- **Categories come from the register and four default rules.** The default narration rules above still apply in the books layer and give `bank_fee` (bank charges), `pos_purchase_expense` (card purchases), `capital_investment_keyword` (capital or investment words) and `refund_unmatched` (refunds); the books post them to bank charges, other expenses, suspense and other income. Every other books category comes only from a register rule: its `assign` names the category (customers, suppliers, expense types, loans, drawings, family, gifts received, fixed assets) and `counterparty` gives the row a code from the books profile.
- **Family:** `"assign": "family"` makes a credit `funds_held_in`; a debit is `funds_held_out` while anything is held for that counterparty, otherwise `family_support`. A family rule needs a counterparty.
- **Individual and company categories:** a rule may give `capital_introduced`, `partnership_drawing`, `dividend_received` or `gift_given` (an individual) or `share_capital` (a company). No default rule gives them, and a narration word such as "dividend" or "gift" never does: match the counterparty's account number or registered name. A row no rule matches stays unsettled. The books stop (B4) if a category does not fit the entity.
- **`side`:** `"side": "credit"` or `"side": "debit"` makes a rule match rows on that side only. A counterparty who both pays and is paid then does not give a credit-only category to a debit (which the books would stop on); the other side stays unsettled, or keeps what an earlier rule gave it. Any other value is an error.
- **Which field:** read `source` or `beneficiary` where the bank has them (Moniepoint). Read `remarks` only for a bank without them (GTBank, Stanbic IBTC, Access), with the counterparty's registered identity as the pattern.
- **Own-account transfers** come only from check #5 and reversals only from reversal netting; no rule can assign `own_account_transfer` or `reversed_no_effect`. A reversed row has no counterparty and no transfer pair.
- The bridge stops (I9) on a register mistake: a rule with no name, field or valid pattern, a name used twice, a `base` that names no rule, a `category_priority` name with no rule, or a rule with `assign` that is not in `category_priority`.

## Never revenue

These categories are never counted as turnover or income without the accountant's review: capital and investment keywords, family (funds held in and out, family support), building projects, gifts received and given, capital introduced, partnership drawings (cash drawn from a partnership, not its profit), own-account transfers, reversals, and every row left `uncategorized` (suspense in the books). Dividends received are income by source for an individual, never business sales.
