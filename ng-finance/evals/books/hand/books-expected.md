# Hand calculation: books for K95 (Step 5.5, job B0 oracle)

Calculated by hand by Claude on 2026-11-04, before any script exists for the books and before any script has run on the fixture. No script was run. Synthetic data only: an invented partnership (Kestrel Looms (synthetic)), invented codes, invented figures. Input: `evals/books/inputs/K95-books-partnership.json`.

Rules come from `docs/handover/02-build-plan.md` section 2 and Anthony's B0 rulings of 2026-11-04 (five periods, 2023 to 2027, with short plain 2025 and 2026 periods so the chain has no gap). Where the plan leaves a choice to this file (chart mapping, profile keys E1, stop wording, the kobo rule), the choice is written here and marked **set here**.

## 0. First line of every output

Every books output (markdown and JSON, every period, every report below) starts with this line, word for word:

> Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

In JSON it is the value of the first key, `"status_line"`. Each hand output in sections 9 to 14 is written as if it opens with this line; it is not repeated in every table.

## 1. Input contract

### 1.1 Rows (the categorised ingest output)

Each row has exactly these keys: `id`, `account`, `trans_date` (`YYYY-MM-DD HH:MM:SS`), `reference`, `remarks`, `beneficiary`, `source`, `debit`, `credit`, `balance`, `category`, `counterparty` (code or null), `transfer_pair` (pair id or null). `debit` and `credit` are JSON numbers in naira, read as exact values; exactly one of them is above zero. `balance` is the statement balance after the row.

### 1.2 Books profile keys (E1, set here)

The profile is a fenced JSON block under a heading "Books profile" in `<client>.local.md`. In the fixture it sits under `books_profile`. Only these keys are allowed, at every level; anything else stops B1.

| Key | Shape |
|---|---|
| `entity` | `{value, supplied_by, date}`; value `partnership`, `company` or `individual` |
| `year_end` | `{value, supplied_by, date}`; value `12-31` |
| `commencement_date` | `{value, supplied_by, date}`; `YYYY-MM-DD` |
| `periods` | list of `{start, end, supplied_by, date}` |
| `accounts` | list of `{code, ledger, name, opened, opening_balance, supplied_by, date}` |
| `partners` | list of `{code, share, from, to, supplied_by, date}`; share is a text fraction; `to` may be null (open-ended); partnership only |
| `counterparties` | list of `{code, role, drawings_partner?, supplied_by, date}`; role `customer`, `supplier`, `lender`, `family` or `gift_giver`; `drawings_partner` required for `family`, not allowed otherwise |
| `loans` | list of `{id, lender, ledger, principal, received_on, repayments, supplied_by, date}`; repayments is a list of `{row_id, interest}` |
| `assets` | list of `{id, description, cost, row_id, bought_on, supplied_by, date}` |
| `adjustments` | list of `{row_id, category, counterparty, reason, supplied_by, date}`; replaces the row's category and counterparty before posting |

`supplied_by` is non-empty text and `date` is `YYYY-MM-DD` on every item. Amounts are JSON numbers in naira. Invoices (for debtor and creditor balances) are not a key in this step; supplying one stops B1.

## 2. Chart of accounts (fixed core)

| Code | Account | Type |
|---|---|---|
| 1010, 1020, ... | One per bank or wallet account, from `accounts[].ledger` | Asset |
| 1500 | Fixed assets at cost | Asset |
| 2101, ... | One per loan, from `loans[].ledger` | Liability |
| 2200 | Funds held for others, with a sub-ledger per family counterparty (written `2200:FAM1`) | Liability |
| 2300 | Suspense (credits and debits not yet settled) | Liability |
| 2400 | Reversals clearing (bank-marked reversal pairs; nil once a pair is complete) | Liability |
| 3050 | Share capital (company, job B6) | Equity |
| 3100 | Capital introduced (reserved; no category posts here in this step) | Equity |
| 3150 | Gifts received (not revenue, not allocated to partners) | Equity |
| 32n0 | Partner current account, n = 1, 2, ... in order of first appearance of the partner code in `partners` (K95: P1 3210, P2 3220) | Equity |
| 33n0 | Partner drawings, same numbering (K95: P1 3310, P2 3320) | Equity |
| 3900 | Result for the period (cleared at every period end) | Equity |
| 4000 | Sales and customer income | Income |
| 4100 | Other income (refunds not matched, interest received) | Income |
| 5000 | Purchases and cost of sales | Expense |
| 6100 | Bank charges, including VAT and stamp duty on fees | Expense |
| 6200 | Rent | Expense |
| 6300 | Transport | Expense |
| 6400 | Utilities | Expense |
| 6500 | Wages | Expense |
| 6600 | Professional fees | Expense |
| 6800 | Interest paid | Expense |
| 6900 | Other expenses | Expense |

The company accounts (3050, director's loan account, retained result) are fixed in job B6.

## 3. Category-to-account table (set here)

Categories read from `scripts/categorize.py` on 2026-11-04: `DEFAULT_RULES` assigns `refund_unmatched`, `capital_investment_keyword`, `bank_fee`, `pos_purchase_expense`; `pos_terminal` is a helper and never assigned; `categorize()` adds `uncategorized` and `reversed_no_effect`; the register template adds `family_named_counterparty` and `personal_household_narration`; `building_project_expense` is named in the default excludes and comes from a client register. New categories (job B1): the nine in `02-build-plan.md` section 4, the expense types of the chart (`purchases`, `rent`, `transport`, `utilities`, `wages`, `professional_fees`, `other_expense`) and `fixed_asset_purchase` (**set here**: design decision 7 needs a category for an asset bought from the bank).

"Wrong side" stops B4.

| Category | Debit row (money out) | Credit row (money in) | Counterparty |
|---|---|---|---|
| `customer_income` | wrong side | 4000 | optional, role customer; null goes to the unassigned receipts list |
| `refund_unmatched` | 2300 | 4100 | optional |
| `bank_fee` | 6100 | 6100 (reduces it) | none needed |
| `purchases` | 5000 | 5000 (reduces it) | optional, role supplier; null on a debit goes to the unassigned payments list |
| `rent` | 6200 | 6200 | optional, role supplier |
| `transport` | 6300 | 6300 | optional, role supplier |
| `utilities` | 6400 | 6400 | optional, role supplier |
| `wages` | 6500 | 6500 | optional, any known code |
| `professional_fees` | 6600 | 6600 | optional, role supplier |
| `other_expense` | 6900 | 6900 | optional, role supplier |
| `pos_purchase_expense` | 6900 | 2300 | optional, role supplier |
| `fixed_asset_purchase` | 1500, at the cost in the asset entry whose `row_id` is the row | wrong side | optional, role supplier |
| `loan_received` | wrong side | the loan ledger of the loan whose `lender` is the counterparty | required, role lender |
| `loan_repayment` | the loan ledger (principal) and 6800 (interest, if the schedule lists the row) | wrong side | required, role lender |
| `drawings` | 33n0 of the partner | 33n0 of the partner (reduces it) | required, a partner code |
| `funds_held_in` | wrong side | 2200:counterparty | required, role family |
| `funds_held_out` | 2200:counterparty up to its balance; any excess to 33n0 of the counterparty's `drawings_partner` | wrong side | required, role family |
| `family_support` | 33n0 of the counterparty's `drawings_partner` | wrong side | required, role family |
| `gift_received` | wrong side | 3150 | required, role gift_giver |
| `own_account_transfer` | the pair: Dr receiving bank, Cr paying bank | the pair | none |
| `reversed_no_effect` | 2400 | 2400 | none |
| `uncategorized` | 2300 | 2300 | none |
| `capital_investment_keyword` | 2300 | 2300 | none; settled by a register rule or an adjustment |
| `family_named_counterparty` | 2300 | 2300 | none; B1 rules turn these rows into `funds_held_in`, `funds_held_out` or `family_support` |
| `personal_household_narration` | 2300 | 2300 | none; settled by a register rule or an adjustment |
| `building_project_expense` | 2300 | 2300 | none; settled by a register rule or an adjustment |

Any other category stops B4. A non-null counterparty that is not in `counterparties` and not a partner code stops B4. A counterparty with the wrong role for its category stops B4.

### 3.1 Customer and supplier ledgers (set here)

- Customer ledger: every credit row with a counterparty of role customer, grouped by code. Unassigned receipts: every `customer_income` row with no counterparty.
- Supplier ledger: every debit row with a counterparty of role supplier, in the categories `purchases`, `rent`, `transport`, `utilities`, `professional_fees`, `other_expense`, `pos_purchase_expense` and `fixed_asset_purchase`, grouped by code. Unassigned payments: every debit `purchases` row with no counterparty.
- No other row is "unassigned": a bus fare or a bank fee implies no supplier to name. No debtor or creditor balance is shown. Receipts and payments only (cash basis).

## 4. Posting rules

1. Adjustments are applied first: the row's category and counterparty are replaced by the adjustment's. The row is flagged F4.
2. Every row is one journal entry. An entry has two lines, except a loan repayment split into principal and interest and a funds-held payment above the held balance, which have three. Every entry balances.
3. An own-account transfer pair is one entry for its two rows (design decision 3).
4. Bank lines: a credit row debits the bank ledger; a debit row credits it.
5. Loan repayment: interest is the `interest` given for that row in the loan's `repayments`; principal is the rest. A repayment not listed gets no split: the whole amount is principal, and the row is flagged F1.
6. Funds held out: the held balance of `2200:<code>` just before the row is cleared first; any excess is family support, debited to the drawings of the counterparty's `drawings_partner`, flagged F2.
7. Period end, in this order: C1 closes every income and expense account to 3900; C2 shares 3900 between the partners by the shares in force for the period (section 6); C3 closes each partner's drawings to that partner's current account. Balance-sheet accounts carry forward as the next period's opening balances.
8. Entries are numbered per period in date-time order, ties broken by row id (`J23-01`, ...); closing entries are `C23-1`, `C23-2`, `C23-3`.

### 4.1 Flags (printed in the notes; not stops)

| Code | Flag |
|---|---|
| F1 | Interest split not supplied: loan `<id>`, row `<row_id>`, whole amount `<amount>` treated as principal |
| F2 | Funds held out above the held balance: row `<row_id>`, `<excess>` posted as family support to the drawings of `<partner>` |
| F3 | Suspense not nil at the period end: `<balance>`, rows `<row ids>` |
| F4 | Adjustment applied: row `<row_id>`, `<old category>` to `<new category>`, supplied by `<supplied_by>` on `<date>` |
| F5 | Gifts received of `<balance>` are held in equity and not allocated to partners: for the accountant |

## 5. Stops (final wording, set here)

Each stop prints `Stop: <code>`, `Reason: <text>` and `Row or input: <ref>`, gives no figures, writes no books output, and exits 3. The checks run in the order of the "Order" column; the first stop wins.

| Order | Code | Reason (final wording) | Ref |
|---|---|---|---|
| 1 | B1 | books profile missing, or a key the script does not know, or an item without `supplied_by` and `date` | `books_profile` or the key path, for example `books_profile.loans[1].rate` |
| 2 | B9 | entity type is not partnership, company or individual | `books_profile.entity` |
| 3 | B10 | an amount is negative or not a whole number of kobo, a row has both or neither of debit and credit, or a row id is used twice | the row id and field, or the profile path |
| 4 | B2 | a row's account is not listed in the books profile | the row id |
| 5 | B6 | accounting periods: the year end is not 12-31, the first period does not start on the commencement date, a period does not end on the year end, a period is longer than 12 months, two periods leave a gap or overlap, or a row falls outside every period | the period index or the row id |
| 6 | B8 | partner shares in force do not sum to 1 on some day of a period, one partner has overlapping dates, the dates leave a gap, or a share changes on a day that is not a period start | `books_profile.partners` and the first date that fails |
| 7 | B4 | a row cannot be mapped: its category has no account for its side, its counterparty is unknown or has the wrong role, a required counterparty is missing, a fixed-asset row has no asset entry or its amount differs from the cost, or an adjustment names a row that does not exist | the row id |
| 8 | B7 | a loan row has no loan for its lender in the schedule, a loan received differs from the schedule principal, a repayment's interest is above the repayment, or principal repaid is above the balance owed | the row id |
| 9 | B5 | an own-account transfer row has no pair id, or its pair is not exactly two rows on two different accounts, on opposite sides, with the same amount and the same date-time | the row id |
| 10 | B3 | a bank ledger balance differs from the statement balance at a month end | `<account> <YYYY-MM-DD>: ledger <x>, statement <y>` |
| 11 | B11 | the trial balance or the statement of financial position does not balance | the period |

Statement-of-accounts stops (job B5 script; the books script still runs and reports while suspense is not nil). Any books stop comes first.

| Order | Code | Reason (final wording) | Ref |
|---|---|---|---|
| 12 | A2 | company year where professional_services is true: audited financial statements are needed, not a statement of accounts | the year |
| 13 | A3 | company year where the small-company test fails on turnover or fixed assets | the year and the failing test |
| 14 | A1 | statement of accounts requested while suspense or reversals clearing is not nil | the period and the rows in the account |
| 15 | A4 | attestation names missing for the statement | the missing signer (taxpayer, each partner, or a principal officer) |

Month-end statement balance (for B3): the `balance` of the account's last row dated on or before the month end; if the account has no row yet, its `opening_balance`. Ledger balance: `opening_balance` plus every posting to that ledger up to the month end. Checked for every month from the account's `opened` month to the last period end.

## 6. Partner shares and the kobo rule (set here)

- The shares in force on the period's first day apply to the whole period. A change inside a period stops B8, so no time apportionment is ever needed.
- Exact values (fractions) are posted and carried in every ledger. Nothing is rounded before printing.
- Each printed figure is rounded on its own, half away from zero, to the kobo with `money.round_kobo` and printed with `money.naira` (design decision 11). A total is printed from its own exact value, never as the sum of printed parts.
- **The one-kobo rule:** where the printed parts of a total do not add up to the printed total, the output prints one more line under the parts, `Rounding difference (display only, not posted): <printed total minus sum of printed parts>`. The ledger is never adjusted, and no kobo is moved to any partner.
- K95 has one such profit, 2027 (section 12): 24,950.05 at 3/10 and 7/10 gives 7,485.015 and 17,465.035, printed 7,485.02 and 17,465.04, sum 24,950.06 against 24,950.05: rounding difference -0.01. The same half kobo then shows in the 2027 current accounts (section 13).

## 7. Periods (B6)

| Period | Start | End | Months | Shares in force |
|---|---|---|---|---|
| 2023 | 2023-05-31 | 2023-12-31 | 7 and 1 day (215 days) | P1 1/2, P2 1/2 |
| 2024 | 2024-01-01 | 2024-12-31 | 12 | P1 1/2, P2 1/2 |
| 2025 | 2025-01-01 | 2025-12-31 | 12 | P1 1/2, P2 1/2 |
| 2026 | 2026-01-01 | 2026-12-31 | 12 | P1 1/2, P2 1/2 |
| 2027 | 2027-01-01 | 2027-12-31 | 12 | P1 3/10, P2 7/10 |

No gap, no overlap, first start equals the commencement date, every end is 12-31. The share change on 2027-01-01 is a period start. Shares sum to 1 on every day.

## 8. Expected stops and flags for K95 as supplied

No stop fires. Flags:

| Period | Flags |
|---|---|
| 2023 | none |
| 2024 | F4 K95-107, `uncategorized` to `gift_received`, supplied by synthetic on 2026-11-04; F1 L1, K95-106, 50,000.00 treated as principal; F2 K95-110, 12,000.00 posted as family support to the drawings of P1; F5 25,000.00 |
| 2025 | F5 25,000.00 |
| 2026 | F5 25,000.00 |
| 2027 | F3 18,000.00, rows K95-403; F5 25,000.00 |

## 9. Cash book

### 9.1 Period 2023

BK1 (ledger 1010), opening 0.00:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-001 | 2023-05-31 | 2101 | 250,000.00 | | 250,000.00 |
| K95-002 | 2023-06-05 | 1500 | | 180,000.00 | 70,000.00 |
| K95-003 | 2023-06-12 | 4000 | 85,000.00 | | 155,000.00 |
| K95-004 | 2023-06-12 | 6100 | | 50.00 | 154,950.00 |
| K95-005 | 2023-06-20 | 5000 | | 40,000.00 | 114,950.00 |
| K95-006 | 2023-06-30 | 6100 | | 40.00 | 114,910.00 |
| K95-007 | 2023-06-30 | 6100 | | 3.00 | 114,907.00 |
| K95-008 | 2023-07-01 | 6200 | | 30,000.00 | 84,907.00 |
| K95-009 | 2023-07-10 | 1020 | | 20,000.00 | 64,907.00 |
| K95-010 | 2023-08-03 | 2200:FAM1 | 60,000.00 | | 124,907.00 |
| K95-011 | 2023-08-18 | 2101, 6800 | | 45,000.00 | 79,907.00 |
| K95-012 | 2023-09-04 | 4000 | 42,500.51 | | 122,407.51 |
| K95-013 | 2023-09-15 | 2200:FAM1 | | 60,000.00 | 62,407.51 |
| K95-014 | 2023-10-02 | 6500 | | 15,000.00 | 47,407.51 |
| K95-015 | 2023-10-20 | 6600 | | 12,000.00 | 35,407.51 |
| K95-016 | 2023-11-07 | 3310 | | 10,000.00 | 25,407.51 |
| K95-017 | 2023-11-07 | 3320 | | 10,000.00 | 15,407.51 |
| K95-018 | 2023-12-05 | 2400 | | 8,000.00 | 7,407.51 |
| K95-019 | 2023-12-05 | 2400 | 8,000.00 | | 15,407.51 |
| K95-020 | 2023-12-14 | 4100 | 3,200.00 | | 18,607.51 |
| Total | | | 448,700.51 | 430,093.00 | 18,607.51 |

BK2 (ledger 1020), opening 0.00:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-051 | 2023-07-10 | 1010 | 20,000.00 | | 20,000.00 |
| K95-052 | 2023-07-15 | 6300 | | 2,500.00 | 17,500.00 |
| K95-053 | 2023-08-25 | 6400 | | 4,750.25 | 12,749.75 |
| K95-054 | 2023-10-28 | 6900 | | 6,300.00 | 6,449.75 |
| K95-055 | 2023-11-30 | 6900 | | 1,200.00 | 5,249.75 |
| Total | | | 20,000.00 | 14,750.25 | 5,249.75 |

### 9.2 Period 2024

BK1, opening 18,607.51:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-101 | 2024-01-15 | 4000 | 150,000.00 | | 168,607.51 |
| K95-102 | 2024-01-15 | 6100 | | 50.00 | 168,557.51 |
| K95-103 | 2024-02-10 | 4000 | 30,000.00 | | 198,557.51 |
| K95-104 | 2024-02-20 | 5000 | | 55,000.00 | 143,557.51 |
| K95-105 | 2024-03-01 | 5000 | | 9,999.98 | 133,557.53 |
| K95-106 | 2024-03-18 | 2101 | | 50,000.00 | 83,557.53 |
| K95-107 | 2024-04-02 | 3150 | 25,000.00 | | 108,557.53 |
| K95-108 | 2024-05-06 | 3320 | | 7,000.00 | 101,557.53 |
| K95-109 | 2024-06-03 | 2200:FAM1 | 40,000.00 | | 141,557.53 |
| K95-110 | 2024-07-08 | 2200:FAM1, 3310 | | 52,000.00 | 89,557.53 |
| K95-111 | 2024-08-12 | 6200 | | 30,000.00 | 59,557.53 |
| K95-112 | 2024-09-09 | 1020 | | 20,000.00 | 39,557.53 |
| K95-113 | 2024-10-14 | 4000 | 64,000.00 | | 103,557.53 |
| K95-114 | 2024-11-11 | 3310 | | 15,000.00 | 88,557.53 |
| K95-115 | 2024-11-11 | 3320 | | 15,000.00 | 73,557.53 |
| K95-116 | 2024-12-31 | 6100 | | 40.00 | 73,517.53 |
| K95-117 | 2024-12-31 | 6100 | | 3.00 | 73,514.53 |
| Total | | | 309,000.00 | 254,092.98 | 73,514.53 |

BK2, opening 5,249.75:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-151 | 2024-09-09 | 1010 | 20,000.00 | | 25,249.75 |
| K95-152 | 2024-09-20 | 6300 | | 3,000.00 | 22,249.75 |
| K95-153 | 2024-10-30 | 6400 | | 5,100.00 | 17,149.75 |
| K95-154 | 2024-12-02 | 6900 | | 4,000.00 | 13,149.75 |
| Total | | | 20,000.00 | 12,100.00 | 13,149.75 |

### 9.3 Period 2025

BK1, opening 73,514.53:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-201 | 2025-03-10 | 4000 | 90,000.00 | | 163,514.53 |
| K95-202 | 2025-03-10 | 6100 | | 50.00 | 163,464.53 |
| K95-203 | 2025-06-16 | 5000 | | 35,000.00 | 128,464.53 |
| K95-204 | 2025-09-01 | 6200 | | 30,000.00 | 98,464.53 |
| Total | | | 90,000.00 | 65,050.00 | 98,464.53 |

BK2, opening 13,149.75: no rows; closing 13,149.75.

### 9.4 Period 2026

BK1, opening 98,464.53:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-301 | 2026-02-09 | 4000 | 120,000.00 | | 218,464.53 |
| K95-302 | 2026-02-09 | 6100 | | 50.00 | 218,414.53 |
| K95-303 | 2026-05-11 | 3310 | | 20,000.00 | 198,414.53 |
| K95-304 | 2026-05-11 | 3320 | | 20,000.00 | 178,414.53 |
| Total | | | 120,000.00 | 40,050.00 | 178,414.53 |

BK2, opening 13,149.75:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-351 | 2026-08-14 | 6300 | | 2,000.00 | 11,149.75 |
| Total | | | 0.00 | 2,000.00 | 11,149.75 |

### 9.5 Period 2027

BK1, opening 178,414.53:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K95-401 | 2027-01-20 | 4000 | 50,000.05 | | 228,414.58 |
| K95-402 | 2027-01-20 | 6100 | | 50.00 | 228,364.58 |
| K95-403 | 2027-03-15 | 2300 | 18,000.00 | | 246,364.58 |
| K95-404 | 2027-04-12 | 5000 | | 25,000.00 | 221,364.58 |
| Total | | | 68,000.05 | 25,050.00 | 221,364.58 |

BK2, opening 11,149.75: no rows; closing 11,149.75.

## 10. Journal

### 10.1 Period 2023

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J23-01 | K95-001 | 1010 | 2101 | 250,000.00 |
| J23-02 | K95-002 | 1500 | 1010 | 180,000.00 |
| J23-03 | K95-003 | 1010 | 4000 | 85,000.00 |
| J23-04 | K95-004 | 6100 | 1010 | 50.00 |
| J23-05 | K95-005 | 5000 | 1010 | 40,000.00 |
| J23-06 | K95-006 | 6100 | 1010 | 40.00 |
| J23-07 | K95-007 | 6100 | 1010 | 3.00 |
| J23-08 | K95-008 | 6200 | 1010 | 30,000.00 |
| J23-09 | K95-009, K95-051 | 1020 | 1010 | 20,000.00 |
| J23-10 | K95-052 | 6300 | 1020 | 2,500.00 |
| J23-11 | K95-010 | 1010 | 2200:FAM1 | 60,000.00 |
| J23-12 | K95-011 | 2101 40,000.00; 6800 5,000.00 | 1010 | 45,000.00 |
| J23-13 | K95-053 | 6400 | 1020 | 4,750.25 |
| J23-14 | K95-012 | 1010 | 4000 | 42,500.51 |
| J23-15 | K95-013 | 2200:FAM1 | 1010 | 60,000.00 |
| J23-16 | K95-014 | 6500 | 1010 | 15,000.00 |
| J23-17 | K95-015 | 6600 | 1010 | 12,000.00 |
| J23-18 | K95-054 | 6900 | 1020 | 6,300.00 |
| J23-19 | K95-016 | 3310 | 1010 | 10,000.00 |
| J23-20 | K95-017 | 3320 | 1010 | 10,000.00 |
| J23-21 | K95-055 | 6900 | 1020 | 1,200.00 |
| J23-22 | K95-018 | 2400 | 1010 | 8,000.00 |
| J23-23 | K95-019 | 1010 | 2400 | 8,000.00 |
| J23-24 | K95-020 | 1010 | 4100 | 3,200.00 |
| C23-1 | close | 4000 127,500.51; 4100 3,200.00 | 5000 40,000.00; 6100 93.00; 6200 30,000.00; 6300 2,500.00; 6400 4,750.25; 6500 15,000.00; 6600 12,000.00; 6800 5,000.00; 6900 7,500.00; 3900 13,857.26 | 130,700.51 |
| C23-2 | share | 3900 13,857.26 | 3210 6,928.63; 3220 6,928.63 | 13,857.26 |
| C23-3 | drawings | 3210 10,000.00; 3220 10,000.00 | 3310 10,000.00; 3320 10,000.00 | 20,000.00 |

24 row entries for 25 rows (one transfer pair).

### 10.2 Period 2024

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J24-01 | K95-101 | 1010 | 4000 | 150,000.00 |
| J24-02 | K95-102 | 6100 | 1010 | 50.00 |
| J24-03 | K95-103 | 1010 | 4000 | 30,000.00 |
| J24-04 | K95-104 | 5000 | 1010 | 55,000.00 |
| J24-05 | K95-105 | 5000 | 1010 | 9,999.98 |
| J24-06 | K95-106 | 2101 | 1010 | 50,000.00 |
| J24-07 | K95-107 | 1010 | 3150 | 25,000.00 |
| J24-08 | K95-108 | 3320 | 1010 | 7,000.00 |
| J24-09 | K95-109 | 1010 | 2200:FAM1 | 40,000.00 |
| J24-10 | K95-110 | 2200:FAM1 40,000.00; 3310 12,000.00 | 1010 | 52,000.00 |
| J24-11 | K95-111 | 6200 | 1010 | 30,000.00 |
| J24-12 | K95-112, K95-151 | 1020 | 1010 | 20,000.00 |
| J24-13 | K95-152 | 6300 | 1020 | 3,000.00 |
| J24-14 | K95-113 | 1010 | 4000 | 64,000.00 |
| J24-15 | K95-153 | 6400 | 1020 | 5,100.00 |
| J24-16 | K95-114 | 3310 | 1010 | 15,000.00 |
| J24-17 | K95-115 | 3320 | 1010 | 15,000.00 |
| J24-18 | K95-154 | 6900 | 1020 | 4,000.00 |
| J24-19 | K95-116 | 6100 | 1010 | 40.00 |
| J24-20 | K95-117 | 6100 | 1010 | 3.00 |
| C24-1 | close | 4000 244,000.00 | 5000 64,999.98; 6100 93.00; 6200 30,000.00; 6300 3,000.00; 6400 5,100.00; 6900 4,000.00; 3900 136,807.02 | 244,000.00 |
| C24-2 | share | 3900 136,807.02 | 3210 68,403.51; 3220 68,403.51 | 136,807.02 |
| C24-3 | drawings | 3210 27,000.00; 3220 22,000.00 | 3310 27,000.00; 3320 22,000.00 | 49,000.00 |

### 10.3 Period 2025

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J25-01 | K95-201 | 1010 | 4000 | 90,000.00 |
| J25-02 | K95-202 | 6100 | 1010 | 50.00 |
| J25-03 | K95-203 | 5000 | 1010 | 35,000.00 |
| J25-04 | K95-204 | 6200 | 1010 | 30,000.00 |
| C25-1 | close | 4000 90,000.00 | 5000 35,000.00; 6100 50.00; 6200 30,000.00; 3900 24,950.00 | 90,000.00 |
| C25-2 | share | 3900 24,950.00 | 3210 12,475.00; 3220 12,475.00 | 24,950.00 |
| C25-3 | drawings | none (no drawings) | | 0.00 |

### 10.4 Period 2026

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J26-01 | K95-301 | 1010 | 4000 | 120,000.00 |
| J26-02 | K95-302 | 6100 | 1010 | 50.00 |
| J26-03 | K95-303 | 3310 | 1010 | 20,000.00 |
| J26-04 | K95-304 | 3320 | 1010 | 20,000.00 |
| J26-05 | K95-351 | 6300 | 1020 | 2,000.00 |
| C26-1 | close | 4000 120,000.00 | 6100 50.00; 6300 2,000.00; 3900 117,950.00 | 120,000.00 |
| C26-2 | share | 3900 117,950.00 | 3210 58,975.00; 3220 58,975.00 | 117,950.00 |
| C26-3 | drawings | 3210 20,000.00; 3220 20,000.00 | 3310 20,000.00; 3320 20,000.00 | 40,000.00 |

### 10.5 Period 2027

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J27-01 | K95-401 | 1010 | 4000 | 50,000.05 |
| J27-02 | K95-402 | 6100 | 1010 | 50.00 |
| J27-03 | K95-403 | 1010 | 2300 | 18,000.00 |
| J27-04 | K95-404 | 5000 | 1010 | 25,000.00 |
| C27-1 | close | 4000 50,000.05 | 5000 25,000.00; 6100 50.00; 3900 24,950.05 | 50,000.05 |
| C27-2 | share | 3900 24,950.05 | 3210 7,485.015 (exact 1,497,003/200; printed 7,485.02); 3220 17,465.035 (exact 3,493,007/200; printed 17,465.04) | 24,950.05 |
| C27-3 | drawings | none (no drawings) | | 0.00 |

## 11. Ledgers

Bank ledgers 1010 and 1020 have exactly the cash book lines of section 9 (receipt = debit, payment = credit) and the same balances. Balances below are Dr (debit) or Cr (credit); "0.00" is nil.

### 11.1 Balance-sheet accounts (all periods)

| Account | Period | Opening | Postings | Closing |
|---|---|---|---|---|
| 1500 Fixed assets at cost (FA1) | 2023 | 0.00 | J23-02 Dr 180,000.00 | Dr 180,000.00 |
| | 2024 to 2027 | Dr 180,000.00 | none | Dr 180,000.00 |
| 2101 Loan L1 (LND1) | 2023 | 0.00 | J23-01 Cr 250,000.00; J23-12 Dr 40,000.00 | Cr 210,000.00 |
| | 2024 | Cr 210,000.00 | J24-06 Dr 50,000.00 | Cr 160,000.00 |
| | 2025 to 2027 | Cr 160,000.00 | none | Cr 160,000.00 |
| 2200:FAM1 Funds held | 2023 | 0.00 | J23-11 Cr 60,000.00; J23-15 Dr 60,000.00 | 0.00 |
| | 2024 | 0.00 | J24-09 Cr 40,000.00; J24-10 Dr 40,000.00 | 0.00 |
| | 2025 to 2027 | 0.00 | none | 0.00 |
| 2300 Suspense | 2023 to 2026 | 0.00 | none | 0.00 |
| | 2027 | 0.00 | J27-03 Cr 18,000.00 | Cr 18,000.00 |
| 2400 Reversals clearing | 2023 | 0.00 | J23-22 Dr 8,000.00; J23-23 Cr 8,000.00 | 0.00 |
| | 2024 to 2027 | 0.00 | none | 0.00 |
| 3150 Gifts received | 2023 | 0.00 | none | 0.00 |
| | 2024 | 0.00 | J24-07 Cr 25,000.00 | Cr 25,000.00 |
| | 2025 to 2027 | Cr 25,000.00 | none | Cr 25,000.00 |
| 3210 P1 current | 2023 | 0.00 | C23-2 Cr 6,928.63; C23-3 Dr 10,000.00 | Dr 3,071.37 |
| | 2024 | Dr 3,071.37 | C24-2 Cr 68,403.51; C24-3 Dr 27,000.00 | Cr 38,332.14 |
| | 2025 | Cr 38,332.14 | C25-2 Cr 12,475.00 | Cr 50,807.14 |
| | 2026 | Cr 50,807.14 | C26-2 Cr 58,975.00; C26-3 Dr 20,000.00 | Cr 89,782.14 |
| | 2027 | Cr 89,782.14 | C27-2 Cr 7,485.015 | Cr 97,267.155 (printed 97,267.16) |
| 3220 P2 current | 2023 | 0.00 | C23-2 Cr 6,928.63; C23-3 Dr 10,000.00 | Dr 3,071.37 |
| | 2024 | Dr 3,071.37 | C24-2 Cr 68,403.51; C24-3 Dr 22,000.00 | Cr 43,332.14 |
| | 2025 | Cr 43,332.14 | C25-2 Cr 12,475.00 | Cr 55,807.14 |
| | 2026 | Cr 55,807.14 | C26-2 Cr 58,975.00; C26-3 Dr 20,000.00 | Cr 94,782.14 |
| | 2027 | Cr 94,782.14 | C27-2 Cr 17,465.035 | Cr 112,247.175 (printed 112,247.18) |
| 3310 P1 drawings | 2023 | 0.00 | J23-19 Dr 10,000.00; C23-3 Cr 10,000.00 | 0.00 |
| | 2024 | 0.00 | J24-10 Dr 12,000.00; J24-16 Dr 15,000.00; C24-3 Cr 27,000.00 | 0.00 |
| | 2025 | 0.00 | none | 0.00 |
| | 2026 | 0.00 | J26-03 Dr 20,000.00; C26-3 Cr 20,000.00 | 0.00 |
| | 2027 | 0.00 | none | 0.00 |
| 3320 P2 drawings | 2023 | 0.00 | J23-20 Dr 10,000.00; C23-3 Cr 10,000.00 | 0.00 |
| | 2024 | 0.00 | J24-08 Dr 7,000.00; J24-17 Dr 15,000.00; C24-3 Cr 22,000.00 | 0.00 |
| | 2025 | 0.00 | none | 0.00 |
| | 2026 | 0.00 | J26-04 Dr 20,000.00; C26-3 Cr 20,000.00 | 0.00 |
| | 2027 | 0.00 | none | 0.00 |
| 3900 Result for the period | every period | 0.00 | Cn-1 Cr result; Cn-2 Dr result | 0.00 |

### 11.2 Income and expense accounts (balance before closing; every one closes to nil by Cx-1)

| Account | 2023 | 2024 | 2025 | 2026 | 2027 |
|---|---|---|---|---|---|
| 4000 Sales | Cr 127,500.51 (J23-03, J23-14) | Cr 244,000.00 (J24-01, J24-03, J24-14) | Cr 90,000.00 (J25-01) | Cr 120,000.00 (J26-01) | Cr 50,000.05 (J27-01) |
| 4100 Other income | Cr 3,200.00 (J23-24) | 0.00 | 0.00 | 0.00 | 0.00 |
| 5000 Purchases | Dr 40,000.00 (J23-05) | Dr 64,999.98 (J24-04, J24-05) | Dr 35,000.00 (J25-03) | 0.00 | Dr 25,000.00 (J27-04) |
| 6100 Bank charges | Dr 93.00 (J23-04, J23-06, J23-07) | Dr 93.00 (J24-02, J24-19, J24-20) | Dr 50.00 (J25-02) | Dr 50.00 (J26-02) | Dr 50.00 (J27-02) |
| 6200 Rent | Dr 30,000.00 (J23-08) | Dr 30,000.00 (J24-11) | Dr 30,000.00 (J25-04) | 0.00 | 0.00 |
| 6300 Transport | Dr 2,500.00 (J23-10) | Dr 3,000.00 (J24-13) | 0.00 | Dr 2,000.00 (J26-05) | 0.00 |
| 6400 Utilities | Dr 4,750.25 (J23-13) | Dr 5,100.00 (J24-15) | 0.00 | 0.00 | 0.00 |
| 6500 Wages | Dr 15,000.00 (J23-16) | 0.00 | 0.00 | 0.00 | 0.00 |
| 6600 Professional fees | Dr 12,000.00 (J23-17) | 0.00 | 0.00 | 0.00 | 0.00 |
| 6800 Interest paid | Dr 5,000.00 (J23-12) | 0.00 | 0.00 | 0.00 | 0.00 |
| 6900 Other expenses | Dr 7,500.00 (J23-18 6,300.00; J23-21 1,200.00) | Dr 4,000.00 (J24-18) | 0.00 | 0.00 | 0.00 |

## 12. Customer and supplier ledgers

| Period | Customer ledger | Unassigned receipts | Supplier ledger | Unassigned payments |
|---|---|---|---|---|
| 2023 | CUS1: K95-003 85,000.00 (total 85,000.00). CUS2: K95-012 42,500.51 (total 42,500.51) | none | SUP1: K95-002 180,000.00 (fixed asset), K95-005 40,000.00 (total 220,000.00). SUP2: K95-008 30,000.00 (rent), K95-054 6,300.00 (card purchase) (total 36,300.00) | none |
| 2024 | CUS1: K95-101 150,000.00. CUS2: K95-113 64,000.00 | K95-103 30,000.00 | SUP1: K95-104 55,000.00. SUP2: K95-111 30,000.00, K95-154 4,000.00 (total 34,000.00) | K95-105 9,999.98 |
| 2025 | CUS1: K95-201 90,000.00 | none | SUP1: K95-203 35,000.00. SUP2: K95-204 30,000.00 | none |
| 2026 | CUS2: K95-301 120,000.00 | none | none | none |
| 2027 | CUS1: K95-401 50,000.05 | none | SUP1: K95-404 25,000.00 | none |

Check: customer ledger plus unassigned receipts equals 4000 Sales in every period (2023 127,500.51; 2024 244,000.00; 2025 90,000.00; 2026 120,000.00; 2027 50,000.05). K95-403 is in suspense (F3), not in the customer ledger. K95-018 and K95-019 (reversed) carry no counterparty and are in no ledger list.

## 13. Trial balance (before closing entries)

| Account | 2023 Dr | 2023 Cr | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr | 2026 Dr | 2026 Cr | 2027 Dr | 2027 Cr |
|---|---|---|---|---|---|---|---|---|---|---|
| 1010 BK1 | 18,607.51 | | 73,514.53 | | 98,464.53 | | 178,414.53 | | 221,364.58 | |
| 1020 BK2 | 5,249.75 | | 13,149.75 | | 13,149.75 | | 11,149.75 | | 11,149.75 | |
| 1500 Fixed assets | 180,000.00 | | 180,000.00 | | 180,000.00 | | 180,000.00 | | 180,000.00 | |
| 2101 Loan L1 | | 210,000.00 | | 160,000.00 | | 160,000.00 | | 160,000.00 | | 160,000.00 |
| 2200 Funds held | | 0.00 | | 0.00 | | 0.00 | | 0.00 | | 0.00 |
| 2300 Suspense | | 0.00 | | 0.00 | | 0.00 | | 0.00 | | 18,000.00 |
| 2400 Reversals clearing | | 0.00 | | 0.00 | | 0.00 | | 0.00 | | 0.00 |
| 3150 Gifts received | | 0.00 | | 25,000.00 | | 25,000.00 | | 25,000.00 | | 25,000.00 |
| 3210 P1 current (opening) | 0.00 | | 3,071.37 | | | 38,332.14 | | 50,807.14 | | 89,782.14 |
| 3220 P2 current (opening) | 0.00 | | 3,071.37 | | | 43,332.14 | | 55,807.14 | | 94,782.14 |
| 3310 P1 drawings | 10,000.00 | | 27,000.00 | | | | 20,000.00 | | | |
| 3320 P2 drawings | 10,000.00 | | 22,000.00 | | | | 20,000.00 | | | |
| 4000 Sales | | 127,500.51 | | 244,000.00 | | 90,000.00 | | 120,000.00 | | 50,000.05 |
| 4100 Other income | | 3,200.00 | | | | | | | | |
| 5000 Purchases | 40,000.00 | | 64,999.98 | | 35,000.00 | | | | 25,000.00 | |
| 6100 Bank charges | 93.00 | | 93.00 | | 50.00 | | 50.00 | | 50.00 | |
| 6200 Rent | 30,000.00 | | 30,000.00 | | 30,000.00 | | | | | |
| 6300 Transport | 2,500.00 | | 3,000.00 | | | | 2,000.00 | | | |
| 6400 Utilities | 4,750.25 | | 5,100.00 | | | | | | | |
| 6500 Wages | 15,000.00 | | | | | | | | | |
| 6600 Professional fees | 12,000.00 | | | | | | | | | |
| 6800 Interest paid | 5,000.00 | | | | | | | | | |
| 6900 Other expenses | 7,500.00 | | 4,000.00 | | | | | | | |
| **Total** | **340,700.51** | **340,700.51** | **429,000.00** | **429,000.00** | **356,664.28** | **356,664.28** | **411,614.28** | **411,614.28** | **437,564.33** | **437,564.33** |

Additions by hand: 2023 Dr 18,607.51 + 5,249.75 + 180,000 + 20,000 + 116,843.25 = 340,700.51; Cr 210,000 + 127,500.51 + 3,200 = 340,700.51. 2024 Dr 86,664.28 + 180,000 + 6,142.74 + 49,000 + 107,192.98 = 429,000.00; Cr 160,000 + 25,000 + 244,000 = 429,000.00. 2025 Dr 291,614.28 + 65,050 = 356,664.28; Cr 160,000 + 25,000 + 81,664.28 + 90,000 = 356,664.28. 2026 Dr 369,564.28 + 40,000 + 2,050 = 411,614.28; Cr 160,000 + 25,000 + 106,614.28 + 120,000 = 411,614.28. 2027 Dr 412,514.33 + 25,050 = 437,564.33; Cr 160,000 + 18,000 + 25,000 + 184,564.28 + 50,000.05 = 437,564.33.

## 14. Profit and loss account (cash basis)

| Line | 2023 | 2024 | 2025 | 2026 | 2027 |
|---|---|---|---|---|---|
| Sales and customer income | 127,500.51 | 244,000.00 | 90,000.00 | 120,000.00 | 50,000.05 |
| Other income | 3,200.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total income** | **130,700.51** | **244,000.00** | **90,000.00** | **120,000.00** | **50,000.05** |
| Purchases and cost of sales | 40,000.00 | 64,999.98 | 35,000.00 | 0.00 | 25,000.00 |
| Bank charges | 93.00 | 93.00 | 50.00 | 50.00 | 50.00 |
| Rent | 30,000.00 | 30,000.00 | 30,000.00 | 0.00 | 0.00 |
| Transport | 2,500.00 | 3,000.00 | 0.00 | 2,000.00 | 0.00 |
| Utilities | 4,750.25 | 5,100.00 | 0.00 | 0.00 | 0.00 |
| Wages | 15,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Professional fees | 12,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Interest paid | 5,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Other expenses | 7,500.00 | 4,000.00 | 0.00 | 0.00 | 0.00 |
| **Total expenses** | **116,843.25** | **107,192.98** | **65,050.00** | **2,050.00** | **25,050.00** |
| **Cash-basis profit for the period** | **13,857.26** | **136,807.02** | **24,950.00** | **117,950.00** | **24,950.05** |

Not in the profit and loss account, by design: the loan received and principal repaid, the fixed asset, funds held in and out, drawings and family support, the gift, the own-account transfers, the reversed pair, and the suspense credit.

## 15. Statement of financial position (at each period end, after closing entries)

| Line | 2023-12-31 | 2024-12-31 | 2025-12-31 | 2026-12-31 | 2027-12-31 |
|---|---|---|---|---|---|
| Fixed assets at cost | 180,000.00 | 180,000.00 | 180,000.00 | 180,000.00 | 180,000.00 |
| BK1 | 18,607.51 | 73,514.53 | 98,464.53 | 178,414.53 | 221,364.58 |
| BK2 | 5,249.75 | 13,149.75 | 13,149.75 | 11,149.75 | 11,149.75 |
| **Total assets** | **203,857.26** | **266,664.28** | **291,614.28** | **369,564.28** | **412,514.33** |
| Loan L1 (LND1) | 210,000.00 | 160,000.00 | 160,000.00 | 160,000.00 | 160,000.00 |
| Funds held for others | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Suspense | 0.00 | 0.00 | 0.00 | 0.00 | 18,000.00 |
| Reversals clearing | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| **Total liabilities** | **210,000.00** | **160,000.00** | **160,000.00** | **160,000.00** | **178,000.00** |
| **Net assets** | **-6,142.74** | **106,664.28** | **131,614.28** | **209,564.28** | **234,514.33** |
| Gifts received | 0.00 | 25,000.00 | 25,000.00 | 25,000.00 | 25,000.00 |
| P1 current account | -3,071.37 | 38,332.14 | 50,807.14 | 89,782.14 | 97,267.16 |
| P2 current account | -3,071.37 | 43,332.14 | 55,807.14 | 94,782.14 | 112,247.18 |
| Rounding difference (display only, not posted) | | | | | -0.01 |
| **Total equity** | **-6,142.74** | **106,664.28** | **131,614.28** | **209,564.28** | **234,514.33** |

A negative current account is printed with a leading minus (money.naira). 2027: the exact current accounts are 97,267.155 and 112,247.175; their exact sum with the gifts is 234,514.33, the printed parts add to 234,514.34, so the rounding line is 234,514.33 - 234,514.34 = -0.01 (section 6). Every total assets figure equals total liabilities plus total equity exactly.

## 16. Partner shares and current accounts

| Period | Profit | Shares | P1 share (exact; printed) | P2 share (exact; printed) | Printed parts sum | Rounding difference |
|---|---|---|---|---|---|---|
| 2023 | 13,857.26 | 1/2, 1/2 | 6,928.63 | 6,928.63 | 13,857.26 | none |
| 2024 | 136,807.02 | 1/2, 1/2 | 68,403.51 | 68,403.51 | 136,807.02 | none |
| 2025 | 24,950.00 | 1/2, 1/2 | 12,475.00 | 12,475.00 | 24,950.00 | none |
| 2026 | 117,950.00 | 1/2, 1/2 | 58,975.00 | 58,975.00 | 117,950.00 | none |
| 2027 | 24,950.05 | 3/10, 7/10 | 7,485.015; 7,485.02 | 17,465.035; 17,465.04 | 24,950.06 | **-0.01** |

2027 working: 24,950.05 x 3/10 = 74,850.15 / 10 = 7,485.015, exactly half a kobo above 7,485.01, rounded half away from zero to 7,485.02. 24,950.05 x 7/10 = 174,650.35 / 10 = 17,465.035, rounded to 17,465.04. A rule that rounds halves down would print 7,485.01 and 17,465.03 (sum 24,950.04, difference +0.01); truncation the same.

Current account roll-forward (opening + share - drawings = closing):

| Partner | Period | Opening | Share | Drawings (of which family support) | Closing |
|---|---|---|---|---|---|
| P1 | 2023 | 0.00 | 6,928.63 | 10,000.00 | -3,071.37 |
| P1 | 2024 | -3,071.37 | 68,403.51 | 27,000.00 (12,000.00, K95-110) | 38,332.14 |
| P1 | 2025 | 38,332.14 | 12,475.00 | 0.00 | 50,807.14 |
| P1 | 2026 | 50,807.14 | 58,975.00 | 20,000.00 | 89,782.14 |
| P1 | 2027 | 89,782.14 | 7,485.015 | 0.00 | 97,267.155 (printed 97,267.16) |
| P2 | 2023 | 0.00 | 6,928.63 | 10,000.00 | -3,071.37 |
| P2 | 2024 | -3,071.37 | 68,403.51 | 22,000.00 (7,000.00, K95-108) | 43,332.14 |
| P2 | 2025 | 43,332.14 | 12,475.00 | 0.00 | 55,807.14 |
| P2 | 2026 | 55,807.14 | 58,975.00 | 20,000.00 | 94,782.14 |
| P2 | 2027 | 94,782.14 | 17,465.035 | 0.00 | 112,247.175 (printed 112,247.18) |

## 17. Month-end tie-out (B3)

Ledger balance equals statement balance at every month end, for both accounts, 2023-05 to 2027-12 (56 months each). Months not listed carry the balance of the month before.

| Account | Month ends with a change | Balance (ledger = statement) |
|---|---|---|
| BK1 | 2023-05 | 250,000.00 |
| | 2023-06 | 114,907.00 |
| | 2023-07 | 64,907.00 |
| | 2023-08 | 79,907.00 |
| | 2023-09 | 62,407.51 |
| | 2023-10 | 35,407.51 |
| | 2023-11 | 15,407.51 |
| | 2023-12 | 18,607.51 |
| | 2024-01 | 168,557.51 |
| | 2024-02 | 143,557.51 |
| | 2024-03 | 83,557.53 |
| | 2024-04 | 108,557.53 |
| | 2024-05 | 101,557.53 |
| | 2024-06 | 141,557.53 |
| | 2024-07 | 89,557.53 |
| | 2024-08 | 59,557.53 |
| | 2024-09 | 39,557.53 |
| | 2024-10 | 103,557.53 |
| | 2024-11 | 73,557.53 |
| | 2024-12 | 73,514.53 |
| | 2025-03 | 163,464.53 |
| | 2025-06 | 128,464.53 |
| | 2025-09 to 2026-01 | 98,464.53 |
| | 2026-02 | 218,414.53 |
| | 2026-05 | 178,414.53 |
| | 2027-01 | 228,364.58 |
| | 2027-03 | 246,364.58 |
| | 2027-04 to 2027-12 | 221,364.58 |
| BK2 | 2023-05, 2023-06 | 0.00 (opening balance; no row yet) |
| | 2023-07 | 17,500.00 |
| | 2023-08, 2023-09 | 12,749.75 |
| | 2023-10 | 6,449.75 |
| | 2023-11 to 2024-08 | 5,249.75 |
| | 2024-09 | 22,249.75 |
| | 2024-10, 2024-11 | 17,149.75 |
| | 2024-12 to 2026-07 | 13,149.75 |
| | 2026-08 to 2027-12 | 11,149.75 |

Mutation example for B2: K95-013 `balance` 62,407.50 stops B3 with ref `BK1 2023-09-30: ledger 62,407.51, statement 62,407.50`.

## 18. Monthly cash flow (lender view)

Columns: Sales = `customer_income`; Other = 4100; Held in / Held out = funds held for others (pass-through, shown apart from sales); Gifts; Loans in; Unsettled in = suspense credits; Operating = payments to 5000, 6100 to 6600 and 6900; Interest = 6800; Assets = 1500; Principal = loan principal repaid; Drawings = drawings and family support. Own-account transfers (net nil across BK1 and BK2) and the reversed pair (net nil) are left out. Cash = BK1 + BK2. Months not listed have no movement. "-" is nil.

| Month | Sales | Other | Held in | Gifts | Loans in | Unsettled in | Operating | Interest | Assets | Principal | Held out | Drawings | Net | Closing cash |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023-05 | - | - | - | - | 250,000.00 | - | - | - | - | - | - | - | 250,000.00 | 250,000.00 |
| 2023-06 | 85,000.00 | - | - | - | - | - | 40,093.00 | - | 180,000.00 | - | - | - | -135,093.00 | 114,907.00 |
| 2023-07 | - | - | - | - | - | - | 32,500.00 | - | - | - | - | - | -32,500.00 | 82,407.00 |
| 2023-08 | - | - | 60,000.00 | - | - | - | 4,750.25 | 5,000.00 | - | 40,000.00 | - | - | 10,249.75 | 92,656.75 |
| 2023-09 | 42,500.51 | - | - | - | - | - | - | - | - | - | 60,000.00 | - | -17,499.49 | 75,157.26 |
| 2023-10 | - | - | - | - | - | - | 33,300.00 | - | - | - | - | - | -33,300.00 | 41,857.26 |
| 2023-11 | - | - | - | - | - | - | 1,200.00 | - | - | - | - | 20,000.00 | -21,200.00 | 20,657.26 |
| 2023-12 | - | 3,200.00 | - | - | - | - | - | - | - | - | - | - | 3,200.00 | 23,857.26 |
| **2023** | **127,500.51** | **3,200.00** | **60,000.00** | **-** | **250,000.00** | **-** | **111,843.25** | **5,000.00** | **180,000.00** | **40,000.00** | **60,000.00** | **20,000.00** | **23,857.26** | **23,857.26** |
| 2024-01 | 150,000.00 | - | - | - | - | - | 50.00 | - | - | - | - | - | 149,950.00 | 173,807.26 |
| 2024-02 | 30,000.00 | - | - | - | - | - | 55,000.00 | - | - | - | - | - | -25,000.00 | 148,807.26 |
| 2024-03 | - | - | - | - | - | - | 9,999.98 | - | - | 50,000.00 | - | - | -59,999.98 | 88,807.28 |
| 2024-04 | - | - | - | 25,000.00 | - | - | - | - | - | - | - | - | 25,000.00 | 113,807.28 |
| 2024-05 | - | - | - | - | - | - | - | - | - | - | - | 7,000.00 | -7,000.00 | 106,807.28 |
| 2024-06 | - | - | 40,000.00 | - | - | - | - | - | - | - | - | - | 40,000.00 | 146,807.28 |
| 2024-07 | - | - | - | - | - | - | - | - | - | - | 40,000.00 | 12,000.00 | -52,000.00 | 94,807.28 |
| 2024-08 | - | - | - | - | - | - | 30,000.00 | - | - | - | - | - | -30,000.00 | 64,807.28 |
| 2024-09 | - | - | - | - | - | - | 3,000.00 | - | - | - | - | - | -3,000.00 | 61,807.28 |
| 2024-10 | 64,000.00 | - | - | - | - | - | 5,100.00 | - | - | - | - | - | 58,900.00 | 120,707.28 |
| 2024-11 | - | - | - | - | - | - | - | - | - | - | - | 30,000.00 | -30,000.00 | 90,707.28 |
| 2024-12 | - | - | - | - | - | - | 4,043.00 | - | - | - | - | - | -4,043.00 | 86,664.28 |
| **2024** | **244,000.00** | **-** | **40,000.00** | **25,000.00** | **-** | **-** | **107,192.98** | **-** | **-** | **50,000.00** | **40,000.00** | **49,000.00** | **62,807.02** | **86,664.28** |
| 2025-03 | 90,000.00 | - | - | - | - | - | 50.00 | - | - | - | - | - | 89,950.00 | 176,614.28 |
| 2025-06 | - | - | - | - | - | - | 35,000.00 | - | - | - | - | - | -35,000.00 | 141,614.28 |
| 2025-09 | - | - | - | - | - | - | 30,000.00 | - | - | - | - | - | -30,000.00 | 111,614.28 |
| **2025** | **90,000.00** | **-** | **-** | **-** | **-** | **-** | **65,050.00** | **-** | **-** | **-** | **-** | **-** | **24,950.00** | **111,614.28** |
| 2026-02 | 120,000.00 | - | - | - | - | - | 50.00 | - | - | - | - | - | 119,950.00 | 231,564.28 |
| 2026-05 | - | - | - | - | - | - | - | - | - | - | - | 40,000.00 | -40,000.00 | 191,564.28 |
| 2026-08 | - | - | - | - | - | - | 2,000.00 | - | - | - | - | - | -2,000.00 | 189,564.28 |
| **2026** | **120,000.00** | **-** | **-** | **-** | **-** | **-** | **2,050.00** | **-** | **-** | **-** | **-** | **40,000.00** | **77,950.00** | **189,564.28** |
| 2027-01 | 50,000.05 | - | - | - | - | - | 50.00 | - | - | - | - | - | 49,950.05 | 239,514.33 |
| 2027-03 | - | - | - | - | - | 18,000.00 | - | - | - | - | - | - | 18,000.00 | 257,514.33 |
| 2027-04 | - | - | - | - | - | - | 25,000.00 | - | - | - | - | - | -25,000.00 | 232,514.33 |
| **2027** | **50,000.05** | **-** | **-** | **-** | **-** | **18,000.00** | **25,050.00** | **-** | **-** | **-** | **-** | **-** | **42,950.05** | **232,514.33** |

Operating detail: 2023-06 = 50 + 40,000 + 40 + 3; 2023-07 = 30,000 rent + 2,500 transport; 2023-10 = 15,000 + 12,000 + 6,300; 2024-12 = 4,000 + 40 + 3. Period checks: opening cash plus net equals closing cash (0 + 23,857.26; 23,857.26 + 62,807.02 = 86,664.28; + 24,950.00 = 111,614.28; + 77,950.00 = 189,564.28; + 42,950.05 = 232,514.33), and each closing cash equals BK1 + BK2 in section 15. Operating plus interest equals total expenses in section 14 every period.

## 19. Hand-off to the accountant (per period, per partner)

The cash-basis profit the accountant adjusts for tax and supplies to `income-computation` as `adjusted_profit`, with provenance. The plugin makes no tax adjustment.

| Period | Cash-basis profit | P1 | P2 | Rounding difference |
|---|---|---|---|---|
| 2023-05-31 to 2023-12-31 | 13,857.26 | 6,928.63 | 6,928.63 | none |
| 2024-01-01 to 2024-12-31 | 136,807.02 | 68,403.51 | 68,403.51 | none |
| 2025-01-01 to 2025-12-31 | 24,950.00 | 12,475.00 | 12,475.00 | none |
| 2026-01-01 to 2026-12-31 | 117,950.00 | 58,975.00 | 58,975.00 | none |
| 2027-01-01 to 2027-12-31 | 24,950.05 | 7,485.02 | 17,465.04 | -0.01 |

2027 also carries F3 (suspense 18,000.00 not nil), so a statement of accounts for 2027 stops A1 until K95-403 is settled; 2023 to 2026 have nil suspense and nil reversals clearing.

## 20. Coverage of the B0 row and the owner's additions

| Required | Rows |
|---|---|
| Customer income; receipts from two customers by code | K95-003, K95-012, K95-101, K95-113, K95-201, K95-301, K95-401 (CUS1, CUS2) |
| Each expense type | purchases K95-005; bank charges K95-004; rent K95-008; transport K95-052; utilities K95-053; wages K95-014; professional fees K95-015; interest K95-011; other K95-055 |
| Bank fee with VAT and stamp duty | K95-006 SMS alert 40.00, K95-007 VAT 3.00 (7.5% of 40.00); stamp duty K95-004 |
| Card purchase | K95-054 (POS purchase, SUP2) |
| Matched own-account transfer | T1 (K95-009, K95-051); T2 (K95-112, K95-151) |
| Loan received; repaid with and without an interest split | K95-001; K95-011 (interest 5,000.00); K95-106 (F1) |
| Drawings by both partners | K95-016, K95-017, K95-114, K95-115, K95-303, K95-304 |
| Funds held in and out | K95-010, K95-013; K95-109, K95-110 (with the F2 excess) |
| Family support | K95-108 (FAM2, P2 drawings) |
| Gift received | K95-107 (by adjustment, F4) |
| Refund | K95-020 |
| Reversal netted | K95-018, K95-019 |
| Fixed asset | K95-002 (FA1) |
| Unsettled credit | K95-403 (F3) |
| Payments to two suppliers by code | SUP1, SUP2 (section 12) |
| Receipt and payment with no known counterparty | K95-103, K95-105 |
| Ratio change on 2027-01-01 | period 2027 at 3/10 and 7/10 |
| Profit that splits at the kobo | 2027, section 16 |
| Five periods, 2025 and 2026 kept to a few plain rows | 2025 and 2026 are full calendar years (so the chain has no gap) with 4 and 5 rows; every category in them is already used in 2023 or 2024 |
