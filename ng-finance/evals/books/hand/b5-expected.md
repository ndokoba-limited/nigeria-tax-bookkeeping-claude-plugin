# Hand calculation: statement of accounts for K95 (Step 5.5, job B5 oracle)

Written by hand by Claude on 2026-11-26, before any B5 code exists. No script was run to produce any expected value in this file. Every figure is copied from the hand files `books-expected.md` (2f76becf; sections 4.1, 5, 8, 11, 12, 14 to 19), `b3-expected.md` (7d1f121a; section 2) and `b4-expected.md` (6b5ec4a5; section 4), or worked here by hand from the K95 fixture rows (55c298ff). Synthetic data only.

Sources for the layout: `02-build-plan.md` job B5 and section 4 (stops A1 to A4); `03-skill-briefs.md` section 2 (seven parts); `books-expected.md` section 5 (A-stop wording and order). Choices made here are marked **set here** and listed in section 10 for Anthony's ruling.

## 1. Output contract (set here)

1. **Script.** A new script, `scripts/statement_of_accounts.py`:

       python statement_of_accounts.py INPUT.json --period LABEL [--attestation SIGNERS.json] [--profile CLIENT.local.md] --out DIR

   One statement per run, for one books period. LABEL is the period label of the books (the year of its end, for example `2024`).
2. **What it runs.** The books as `books_report.py` does (same input, profile and stop rules), then the B3 report and the B4 partner report for the same input. The statement is built from those two reports; it adds no figure of its own except the loan schedule, the family and gifts notes, the cash at the start of the period and the evidence index (sections 3 to 6). `books.py`, `books_report.py`, `books_partners.py` and their outputs are not changed.
3. **Exit codes.** 0 written; 3 stopped (any books stop, then A1, then A4; first stop wins); 1 input or usage error. A stop prints the five stop lines (section 7) to stdout, writes nothing and does not create `--out`.
4. **Files on success:** `DIR/statement-of-accounts.md` and `DIR/statement-of-accounts.json`, UTF-8, LF line ends, no time stamps or paths in either. Two runs on the same input give byte-identical files.
5. **Stdout on success**, UTF-8 with LF line ends whatever the console encoding (as `books.py`; `b3-expected-addendum-2.md` B1), four lines:
   - the status line of `books-expected.md` section 0;
   - `Wrote <path to statement-of-accounts.md>`;
   - `Wrote <path to statement-of-accounts.json>`;
   - `Statement of accounts: <client_code>, period <label> (<start> to <end>). Draft for review, unsigned.`
6. **Entity.** Partnership only in B5. A company or individual input is the books input error of `books.check_supported` (exit 1), unchanged.

## 2. Inputs (set here)

### 2.1 Period

`--period` must equal the `period` label of one books period. Any other value is an input error, exit 1, stderr `input error: period <LABEL> is not a books period (<labels joined by ", ">)`, checked after the books run.

### 2.2 Attestation names

The names of the signers are not in the books profile (its keys are fixed by `books-expected.md` 1.2 and any other key stops B1). They come in a separate JSON file given by `--attestation`:

```json
{"signers": [{"signer": "P1", "name": "...", "supplied_by": "...", "date": "YYYY-MM-DD"}]}
```

- For a partnership the signers required are the partners in force on the period's first day, in profile order (B8 rules out a change inside a period).
- Input error, exit 1, stderr starting `input error: attestation`: the file cannot be read or is not JSON; it is not an object with exactly the key `signers`; `signers` is not a list; an item does not have exactly the keys `signer`, `name`, `supplied_by` and `date`; `name` is not text; `supplied_by` is empty; `date` is not `YYYY-MM-DD`; a signer appears twice; a signer is not a partner in force for the period. The file's shape (every case but the last) is checked when it is read, before the books run; whether each signer is a partner in force is checked after the period, before A1.
- A required signer with no item, or with a `name` that is empty after stripping spaces, is a missing name (stop A4). With no `--attestation`, every name is missing.

## 3. Statement rules (set here)

### 3.1 First line, cover and title

- Line 1 is the status line of `books-expected.md` section 0, word for word, like every books output.
- The title is `# Statement of accounts: <entity>, <label>`, where entity is `client_name`, or `client_code` when there is no name.
- Part 1 (cover) is a table of Entity, Client code, Entity type, Period (`<label> (<start> to <end>)`), Basis (`cash basis, reconstructed from bank statements`) and Status (`draft statement of accounts for review, not audited, not attested`, from `03-skill-briefs.md`).

### 3.2 Part 2, accounting policies

Fixed text for a partnership, word for word as in section 4.

### 3.3 Part 3, statement of financial position

- The lines are the B3 `financial_position` lines of the period, in their order and with their names and printed amounts (`b3-expected.md` 2.4), with the B3 rounding line when B3 has one, as a table row `Rounding difference (display only, not posted)`.
- Totals in bold: total assets, total liabilities, net assets, total equity.
- **Lender schedule**, one row per `loans` item received on or before the period end, in profile order: principal and received on from the profile; at the start (credit balance of the loan ledger at the period start), received in the period (credits to it), principal repaid (debits to it), interest paid (6800 lines of the entries that post to the loan ledger), at the end (credit balance at the period end). With no loan: the line `No loans.`

### 3.4 Part 4, profit and loss and partner shares

- Heading `Profit and loss account (cash basis)`; when total income is nil, `Income and expenditure account (cash basis)` (a non-trading year).
- Every income and expense account is printed, in chart order, with these names: 4000 Sales and customer income, 4100 Other income, 5000 Purchases and cost of sales, 6100 Bank charges, 6200 Rent, 6300 Transport, 6400 Utilities, 6500 Wages, 6600 Professional fees, 6800 Interest paid, 6900 Other expenses (`books-expected.md` section 14). Amounts are B3's printed amounts.
- Partner shares: the partners in force, from the B4 allocation of the period, printed figures only (the B4 report keeps the exact form). When B4 has a rounding difference for the period, the line `Rounding difference (display only, not posted): <x>` follows the table.

### 3.5 Part 5, notes

- **5.1 Basis of preparation:** a fixed sentence naming the bank accounts by code (profile order), then `Flags for the period:` and one bullet per books flag of the period, `- <code>: <text>`, in the books order; with no flag, `Flags for the period: none.`
- **5.2 Loans and interest:** for each loan in the lender schedule, `- <id> (<lender>): rows in the period <ids>` (rows of the entries posting to the loan ledger, in posting order), or `- <id> (<lender>): no rows in the period.`; then each F1 flag of the period as `- F1: <text>`. With no loan: `No loans.`
- **5.3 Family and related-party transfers:** a table of the family counterparties, in profile order, that have a row in the period or a held balance not nil at the start or the end: partner (its `drawings_partner`), held in (credits to `2200:<code>`), paid out against the held balance (debits to `2200:<code>`), family support (debits to the partner's drawings in the entries of that counterparty's `funds_held_out` and `family_support` rows), held at the end (credit balance of `2200:<code>`), rows (posting order). With none: `No family or related-party transfers in the period.` Then gifts: a table of gift givers with a `gift_received` row in the period (amount and rows, giver order of first row), then `Gifts held in equity at the period end: <x> (not allocated to partners).` when 3150 is not nil; with neither, `No gifts received.`
- **5.4 Drawings and current accounts:** the B4 current-account rows of the period, printed figures only: partner, opening, share of profit (`not in force` when the partner has none), drawings, of which family support (`none`, or the amount and the rows in brackets), closing, rounding difference (`none` or B4's figure).

### 3.6 Part 6, statement of cash flows

From the B3 cash-flow total of the period. One line per B3 column, in B3 order, every line printed (nil as 0.00); cash-in columns positive, cash-out columns negative:

| B3 column | Line |
|---|---|
| Opening | Opening balances brought in |
| Sales | Sales and customer income |
| Other | Other income |
| Held in | Funds held for others received |
| Gifts | Gifts received |
| Loans in | Loans received |
| Unsettled in | Unsettled receipts (suspense) |
| Operating | Operating payments (out) |
| Interest | Interest paid (out) |
| Assets | Fixed assets bought (out) |
| Principal | Loan principal repaid (out) |
| Opening creditors | Opening creditors paid (out) |
| Held out | Funds held for others paid out (out) |
| Drawings | Drawings and family support (out) |
| Unsettled out | Unsettled payments (suspense) (out) |

`Cash at the start of the period` is B3's closing cash less B3's net (the closing cash of the period before; nil for the first period). Then `Net cash flow for the period` (B3 net) and `Cash at the end of the period` (B3 closing cash), both bold. A nil out-line prints `0.00`, not `-0.00`.

### 3.7 Part 7, supporting schedules, evidence index and attestation

- **7.1** Three fixed lines (section 4). The effective tax rate line of `03-skill-briefs.md` is for a company and is not printed for a partnership (B6).
- **7.2 Evidence index, by reference only.** Bank and wallet statements: each profile account opened on or before the period end, in profile order: code, ledger, name, rows in the period, first and last row dates in the period (`none` with no row), closing statement balance (the `balance` of the account's last row dated on or before the period end, or its `opening_balance` if it has none; `books-expected.md` section 5). Books profile records relied on, in this order: the partner entries in force on the period's first day (`<share in lowest terms> from <from> to <to or "open">`); each loan received on or before the period end (`<lender>, principal <x>, received on <date>`); each opening debt (`<counterparty>, confirmed <amount>` or `<counterparty>, estimate, owner's estimate <x>`); each asset bought on or before the period end (`<description>, cost <x>, row <row_id>, bought on <date>`); each adjustment whose row falls in the period (`to <category>, <counterparty or "no counterparty">: <reason>`). Each with its supplied by and date.
- **7.3 Attestation (unsigned).** The declaration (NTAA s.33(4)(a): the information supplied is true and complete), a table of the required signers in profile order with name, signature `not signed` and date `not dated`, and the closing line of section 4. The plugin never signs, files or sends it.

## 4. K95 period 2024, the expected statement (done-when)

Input: the K95 fixture as supplied, `--period 2024`, and this attestation file:

```json
{"signers": [{"signer": "P1", "name": "Partner One (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}, {"signer": "P2", "name": "Partner Two (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}]}
```

Hand workings for the figures that are not copied:
- Lender schedule L1: at the start 210,000.00 (section 11.1, 2024 opening Cr); received 0.00; principal repaid 50,000.00 (J24-06); interest 0.00 (K95-106 is not in `repayments`, F1); at the end 160,000.00.
- FAM1: held in 40,000.00 (K95-109); paid out against the held balance 40,000.00 and family support 12,000.00 (K95-110, 52,000.00 = 40,000.00 + 12,000.00, F2); held at the end 0.00. FAM2: family support 7,000.00 (K95-108). GFT1: 25,000.00 (K95-107, by adjustment).
- Cash at the start: 86,664.28 - 62,807.02 = 23,857.26, the 2023 closing cash (section 18). Lines: 244,000.00 + 40,000.00 + 25,000.00 = 309,000.00 in; 107,192.98 + 50,000.00 + 40,000.00 + 49,000.00 = 246,192.98 out; net 62,807.02.
- Evidence: BK1 2024 rows K95-101 to K95-117, 17 rows, 2024-01-15 to 2024-12-31, last balance 73,514.53 (section 17, 2024-12); BK2 rows K95-151 to K95-154, 4 rows, 2024-09-09 to 2024-12-02, balance 13,149.75.

The file `statement-of-accounts.md`, byte for byte (the block below, each line ended by one LF):

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Statement of accounts: Kestrel Looms (synthetic), 2024

## 1. Cover

| Item | Detail |
|---|---|
| Entity | Kestrel Looms (synthetic) |
| Client code | K95 |
| Entity type | partnership |
| Period | 2024 (2024-01-01 to 2024-12-31) |
| Basis | cash basis, reconstructed from bank statements |
| Status | draft statement of accounts for review, not audited, not attested |

## 2. Statement of accounting policies

- Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.
- Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.
- Money received for others is a liability (funds held for others), not income. A payment to the same person clears it first; any excess is family support, recorded as drawings of the partner named in the books profile.
- Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it.
- Credits that no rule or register entry settles are held in suspense and never counted as sales.
- Transfers between the partnership's own accounts are neither income nor expense.
- Gifts received are held in equity and are not allocated to partners.
- Drawings are not expenses. They reduce the partner's current account.
- Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a printed total, a rounding line shows the difference; it is display only and not posted.

## 3. Statement of financial position at 2024-12-31

| Line | Amount |
|---|---|
| Fixed assets at cost | 180,000.00 |
| BK1 | 73,514.53 |
| BK2 | 13,149.75 |
| **Total assets** | **266,664.28** |
| Loan L1 (LND1) | 160,000.00 |
| Funds held for others | 0.00 |
| Suspense | 0.00 |
| Reversals clearing | 0.00 |
| **Total liabilities** | **160,000.00** |
| **Net assets** | **106,664.28** |
| Gifts received | 25,000.00 |
| P1 current account | 38,332.14 |
| P2 current account | 43,332.14 |
| **Total equity** | **106,664.28** |

Loans owed (lender schedule):

| Loan | Lender | Principal | Received on | At the start | Received in the period | Principal repaid | Interest paid | At the end |
|---|---|---|---|---|---|---|---|---|
| L1 | LND1 | 250,000.00 | 2023-05-31 | 210,000.00 | 0.00 | 50,000.00 | 0.00 | 160,000.00 |

## 4. Profit and loss account (cash basis), 2024-01-01 to 2024-12-31

| Line | Amount |
|---|---|
| Sales and customer income | 244,000.00 |
| Other income | 0.00 |
| **Total income** | **244,000.00** |
| Purchases and cost of sales | 64,999.98 |
| Bank charges | 93.00 |
| Rent | 30,000.00 |
| Transport | 3,000.00 |
| Utilities | 5,100.00 |
| Wages | 0.00 |
| Professional fees | 0.00 |
| Interest paid | 0.00 |
| Other expenses | 4,000.00 |
| **Total expenses** | **107,192.98** |
| **Cash-basis profit for the period** | **136,807.02** |

Partners' shares of the cash-basis profit:

| Partner | Share | Amount |
|---|---|---|
| P1 | 1/2 | 68,403.51 |
| P2 | 1/2 | 68,403.51 |

## 5. Notes

### 5.1 Basis of preparation

Cash-based reconstruction from the bank statements of BK1 and BK2. Every bank row is one journal entry, and each account's ledger balance equals its statement balance at every month end of the books.

Flags for the period:

- F4: Adjustment applied: row K95-107, uncategorized to gift_received, supplied by synthetic on 2026-11-04
- F1: Interest split not supplied: loan L1, row K95-106, whole amount 50,000.00 treated as principal
- F2: Funds held out above the held balance: row K95-110, 12,000.00 posted as family support to the drawings of P1
- F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant

### 5.2 Loans and interest

- L1 (LND1): rows in the period K95-106
- F1: Interest split not supplied: loan L1, row K95-106, whole amount 50,000.00 treated as principal

### 5.3 Family and related-party transfers

| Counterparty | Partner (drawings) | Held in | Paid out against the held balance | Family support (to drawings) | Held at the end | Rows |
|---|---|---|---|---|---|---|
| FAM1 | P1 | 40,000.00 | 40,000.00 | 12,000.00 | 0.00 | K95-109, K95-110 |
| FAM2 | P2 | 0.00 | 0.00 | 7,000.00 | 0.00 | K95-108 |

| Gift giver | Received in the period | Rows |
|---|---|---|
| GFT1 | 25,000.00 | K95-107 |

Gifts held in equity at the period end: 25,000.00 (not allocated to partners).

### 5.4 Drawings and current accounts

| Partner | Opening | Share of profit | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|
| P1 | -3,071.37 | 68,403.51 | 27,000.00 | 12,000.00 (K95-110) | 38,332.14 | none |
| P2 | -3,071.37 | 68,403.51 | 22,000.00 | 7,000.00 (K95-108) | 43,332.14 | none |

## 6. Statement of cash flows, 2024-01-01 to 2024-12-31

Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out (net nil).

| Line | Amount |
|---|---|
| Cash at the start of the period | 23,857.26 |
| Opening balances brought in | 0.00 |
| Sales and customer income | 244,000.00 |
| Other income | 0.00 |
| Funds held for others received | 40,000.00 |
| Gifts received | 25,000.00 |
| Loans received | 0.00 |
| Unsettled receipts (suspense) | 0.00 |
| Operating payments | -107,192.98 |
| Interest paid | 0.00 |
| Fixed assets bought | 0.00 |
| Loan principal repaid | -50,000.00 |
| Opening creditors paid | 0.00 |
| Funds held for others paid out | -40,000.00 |
| Drawings and family support | -49,000.00 |
| Unsettled payments (suspense) | 0.00 |
| **Net cash flow for the period** | **62,807.02** |
| **Cash at the end of the period** | **86,664.28** |

## 7. Supporting schedules and attestation

### 7.1 Supporting schedules

- Tax computation: supplied by the accountant, not computed here.
- Capital allowances: supplied by the accountant, not computed here.
- The cash-basis profit and each partner's share go to the accountant as the hand-off; the plugin makes no tax adjustment.

### 7.2 Evidence index (by reference only)

Bank and wallet statements:

| Account | Ledger | Name | Rows in the period | First row | Last row | Closing statement balance |
|---|---|---|---|---|---|---|
| BK1 | 1010 | Bank current account (synthetic) | 17 | 2024-01-15 | 2024-12-31 | 73,514.53 |
| BK2 | 1020 | Wallet account (synthetic) | 4 | 2024-09-09 | 2024-12-02 | 13,149.75 |

Books profile records relied on:

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Partner P1 | 1/2 from 2023-05-31 to 2026-12-31 | synthetic | 2026-11-04 |
| Partner P2 | 1/2 from 2023-05-31 to 2026-12-31 | synthetic | 2026-11-04 |
| Loan L1 | LND1, principal 250,000.00, received on 2023-05-31 | synthetic | 2026-11-04 |
| Asset FA1 | Loom (synthetic), cost 180,000.00, row K95-002, bought on 2023-06-05 | synthetic | 2026-11-04 |
| Adjustment K95-107 | to gift_received, GFT1: client confirms the credit is a gift (synthetic) | synthetic | 2026-11-04 |

### 7.3 Attestation (unsigned)

We, the partners named below, declare that the information supplied in this statement of accounts is true and complete.

| Signer | Name | Signature | Date |
|---|---|---|---|
| Partner P1 | Partner One (synthetic) | not signed | not dated |
| Partner P2 | Partner Two (synthetic) | not signed | not dated |

Each partner signs and dates this statement after reviewing it. The plugin never signs, files or sends it.
```

Summary line on stdout: `Statement of accounts: K95, period 2024 (2024-01-01 to 2024-12-31). Draft for review, unsigned.`

### 4.1 JSON (set here)

`statement-of-accounts.json` is `json.dumps(statement, ensure_ascii=False, indent=1)` and one LF, UTF-8. Top-level keys in this order:

`status_line`, `statement_status`, `client_code`, `client_name`, `entity`, `period`, `policies`, `financial_position`, `loan_schedule`, `income_heading`, `profit_and_loss`, `partner_shares`, `notes`, `cash_flow`, `supporting`, `attestation`.

- `period`: `{period, start, end}`. `entity`: `"partnership"`. `statement_status`: the cover status text. `policies`: the nine policy texts of part 2 without the leading `- `.
- `financial_position` and `profit_and_loss`: the B3 period objects, unchanged. `partner_shares`: the B4 period object (`periods[i]` of `books_partners.report`), unchanged.
- `loan_schedule`: list of `{loan, lender, principal, received_on, at_start, received, principal_repaid, interest_paid, at_end}`, amounts as money objects.
- `income_heading`: the part 4 heading text without the period.
- `notes`: `{basis, flags, loans, family, gifts, gifts_held, current_accounts}`: `basis` the 5.1 sentence; `flags` the books flags of the period, unchanged; `loans` list of `{loan, lender, rows}`; `family` list of `{counterparty, partner, held_in, paid_out, family_support, held_at_end, rows}`; `gifts` list of `{giver, received, rows}`; `gifts_held` a money object or null; `current_accounts` the B4 current-account items of the period, unchanged.
- `cash_flow`: `{cash_at_start, lines, net, cash_at_end}`; `lines` a list of `{line, amount}` in part 6 order, out-lines negative.
- `supporting`: `{lines, bank_statements, profile_records}`; `bank_statements` list of `{account, ledger, name, rows, first_row, last_row, closing_statement_balance}` (rows an integer; first and last row a date or null); `profile_records` list of `{record, detail, supplied_by, date}`.
- `attestation`: `{wording, signers, signed, note}`; `signers` list of `{signer, role, name, supplied_by, date, signature, signed_on}` with `role` `"partner"` and `signature` and `signed_on` null; `signed` false; `note` the closing line of 7.3.

## 5. Other K95 periods (figures by hand; whole files are not given)

Each with an attestation file for the partners in force (P1, P2 in every period), names as in section 4.

### 5.1 2023 (2023-05-31 to 2023-12-31)

- Exit 0. Part 3 lines and totals equal `books-expected.md` section 15, 2023 (total assets 203,857.26, total liabilities 210,000.00, net assets -6,142.74, P1 and P2 current accounts -3,071.37, total equity -6,142.74). Part 4 equals section 14, 2023 (profit 13,857.26); shares 6,928.63 each, no rounding line.
- Lender schedule L1: at the start 0.00; received 250,000.00 (K95-001); principal repaid 40,000.00 (K95-011: 45,000.00 less interest 5,000.00); interest 5,000.00; at the end 210,000.00. Note 5.2: `- L1 (LND1): rows in the period K95-001, K95-011`; no F1 line.
- Note 5.3: FAM1 only: held in 60,000.00 (K95-010), paid out 60,000.00 (K95-013), family support 0.00, held at the end 0.00, rows `K95-010, K95-013`. FAM2 has no row and nil balances: not listed. No gift row and 3150 nil: `No gifts received.`
- 5.1: `Flags for the period: none.` Part 6: cash at the start 0.00; sales 127,500.51; other 3,200.00; held in 60,000.00; loans received 250,000.00; operating -111,843.25; interest -5,000.00; assets -180,000.00; principal -40,000.00; held out -60,000.00; drawings -20,000.00; net 23,857.26; cash at the end 23,857.26.
- 7.2 profile records: the partner entries P1 and P2 at 1/2, loan L1, asset FA1; no adjustment (K95-107 is in 2024).

### 5.2 2025

- Exit 0. Part 4: profit 24,950.00, shares 12,475.00 each. Lender schedule L1: 160,000.00 at the start and the end, nil movements; note 5.2 `- L1 (LND1): no rows in the period.`
- Note 5.3: `No family or related-party transfers in the period.`; no gift table; `Gifts held in equity at the period end: 25,000.00 (not allocated to partners).`
- 5.1 flags: F5 only. Part 6: cash at the start 86,664.28, net 24,950.00, cash at the end 111,614.28.

### 5.3 2026

- Exit 0. Part 4: profit 117,950.00, shares 58,975.00 each. 5.4: P1 and P2 drawings 20,000.00, family support `none`, closing 89,782.14 and 94,782.14. Part 6: cash at the start 111,614.28, drawings -40,000.00, net 77,950.00, cash at the end 189,564.28.

### 5.4 2027 as supplied

- Stop A1 (section 7): suspense Cr 18,000.00 at 2027-12-31 from K95-403 (`books-expected.md` section 19).

### 5.5 Variant VS27: K95-403 settled by adjustment, 2027 at 3/10 and 7/10

K95 with one more adjustment, appended to `adjustments`: `{"row_id": "K95-403", "category": "customer_income", "counterparty": "CUS1", "reason": "client confirms the credit is a sale (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}`. Periods 2023 to 2026 are unchanged.

- 2027: sales 50,000.05 + 18,000.00 = 68,000.05; total expenses 25,050.00 (unchanged); profit 42,950.05.
- Shares: 42,950.05 x 3/10 = 12,885.015, printed 12,885.02; 42,950.05 x 7/10 = 30,065.035, printed 30,065.04; printed sum 42,950.06, so the line `Rounding difference (display only, not posted): -0.01` follows the shares table.
- Current accounts: P1 89,782.14 + 12,885.015 = 102,667.155, printed 102,667.16; P2 94,782.14 + 30,065.035 = 124,847.175, printed 124,847.18. Each row's rounding difference: 102,667.16 - (89,782.14 + 12,885.02) = 0, and 124,847.18 - (94,782.14 + 30,065.04) = 0: `none` in both.
- Part 3: total assets 412,514.33 (cash unchanged); suspense 0.00; total liabilities 160,000.00; net assets 252,514.33; gifts 25,000.00, P1 102,667.16, P2 124,847.18; printed parts 252,514.34 against total equity 252,514.33, so the row `| Rounding difference (display only, not posted) | -0.01 |` comes before total equity.
- 5.1 flags: `- F4: Adjustment applied: row K95-403, uncategorized to customer_income, supplied by synthetic on 2026-11-26` then `- F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`.
- Part 6: sales 68,000.05; unsettled receipts 0.00; operating -25,050.00; net 42,950.05; cash at the start 189,564.28; cash at the end 232,514.33.
- 7.2 profile records: `Partner P1 | 3/10 from 2027-01-01 to open`, `Partner P2 | 7/10 from 2027-01-01 to open`, loan L1, asset FA1, `Adjustment K95-403 | to customer_income, CUS1: client confirms the credit is a sale (synthetic) | synthetic | 2026-11-26`.

## 6. Rule cases on single parts (by hand)

- R1 non-trading year: a report whose total income is nil prints the heading `Income and expenditure account (cash basis)`; otherwise `Profit and loss account (cash basis)`.
- R2 no name: with `client_name` absent, the title is `# Statement of accounts: K95, 2024` and the cover's Entity row is `K95`.
- R3 no loan: with `loans` empty and no loan rows, part 3 prints `No loans.` in place of the lender schedule, and 5.2 prints `No loans.`
- R4 an account with no row in the period: the evidence row prints `0`, `none`, `none` and the closing statement balance. K95 2025, BK2: `| BK2 | 1020 | Wallet account (synthetic) | 0 | none | none | 13,149.75 |`.
- R5 an out-line that is nil prints `0.00`.

## 7. Stops (wording from `books-expected.md` section 5; detail and ref set here)

A stop prints, UTF-8 with LF line ends, the five lines of `books.render_stop`: the status line, `Stop: <code>`, `Reason: <reason>`, `Row or input: <ref>`, `Detail: <detail>`. Exit 3, nothing written, `--out` not created. Any books stop comes first and is printed exactly as `books.py` prints it.

| Code | Reason | Ref | Detail |
|---|---|---|---|
| A1 | statement of accounts requested while suspense or reversals clearing is not nil | `<label>: ` then one part per account not nil at the period end, 2300 before 2400, joined by `; `. A part is `<account> rows <ids>` (rows of the period's entries that post to the account, posting order), with `, brought forward` added when the account was not nil at the period start, or `<account> brought forward` when it has no row in the period | `suspense not nil at the period end`, `reversals clearing not nil at the period end`, or `suspense and reversals clearing not nil at the period end` |
| A4 | attestation names missing for the statement | the missing signers in profile order, `partner <code>`, joined by `, ` | `no attestation file given` without `--attestation`; else `no attestation name supplied` |

A1 is checked before A4. Cases (all on K95 unless named):

| Case | Input | Stop | Ref |
|---|---|---|---|
| S1 | as supplied, `--period 2027`, with or without an attestation file | A1 | `2027: 2300 rows K95-403` (detail suspense) |
| S2 | variant VA: K95-103 category `customer_income` changed to `uncategorized`, `--period 2024` | A1 | `2024: 2300 rows K95-103` |
| S3 | VA, `--period 2025` (no 2300 row in 2025; Cr 30,000.00 brought forward) | A1 | `2025: 2300 brought forward` |
| S4 | VA, `--period 2027` | A1 | `2027: 2300 rows K95-403, brought forward` |
| S5 | VA, `--period 2023` | none | exit 0 (2023 unchanged) |
| S6 | variant VB: K95-102 category `bank_fee` changed to `reversed_no_effect` (2400 Dr 50.00), `--period 2024` | A1 | `2024: 2400 rows K95-102` (detail reversals clearing) |
| S7 | VA and VB together, `--period 2024` | A1 | `2024: 2300 rows K95-103; 2400 rows K95-102` (detail suspense and reversals clearing) |
| S8 | as supplied, `--period 2024`, no `--attestation` | A4 | `partner P1, partner P2` (detail `no attestation file given`) |
| S9 | `--period 2024`, signers P1 only | A4 | `partner P2` (detail `no attestation name supplied`) |
| S10 | `--period 2024`, P2's name `"   "` | A4 | `partner P2` |
| S11 | as supplied, `--period 2027`, no `--attestation` | A1 | as S1 (A1 before A4) |
| S12 | K95-008 category `rent` changed to `rent₦`, `--period 2024`, PYTHONIOENCODING=cp1252 | B4 | stdout equal to `books.py` on the same input |

Input errors (exit 1, stdout empty, `--out` not created): `--period 2028` (`input error: period 2028 is not a books period (2023, 2024, 2025, 2026, 2027)`); attestation not JSON; an item with an extra key; a signer `P3`; P1 twice; `supplied_by` empty; `date` `26-11-2026`; no `--period` or no `--out` (usage); a missing input file and an input whose whole text is `{` (stderr equal to `books.py`); entity `company` with `partners` removed (the `books.check_supported` input error, stderr equal to `books.py`).

## 8. Stops A2 and A3 (not reachable in B5; tested in B6)

A2 (`professional_services` true for a company year) and A3 (the small-company test fails) apply to a company year only. In B5 the books accept a partnership only: a `company` entity is the input error of `books.check_supported` (exit 1) before the books run, and with `partners` present it stops B1 first (`b4-expected-erratum-2.md` E2). So no B5 input can reach A2 or A3, and B5 builds neither: code that no test can reach would leave survivors that are not equivalent. B5 tests the exit-1 case above, so the day B6 accepts a company the test fails and points at A2 and A3.

How B6 tests them (to be fixed in the K94 hand file):
- A2: a K94 year with `professional_services` true stops A2, ref the year, whatever its figures; the same year with false does not stop A2.
- A3: a K94 year with turnover above ₦50,000,000 stops A3, ref `<year>: turnover`; fixed assets above ₦250,000,000, ref `<year>: fixed assets`; both, ref `<year>: turnover, fixed assets`. Turnover of exactly ₦50,000,000 passes ("or less"; NTA definition, `01-decisions-and-facts.md` section 5); fixed assets of exactly ₦250,000,000 pass ("not above").
- Order: A2 before A3 (a year failing both stops A2); both before A1; A4 last; any books stop first.
- Inputs: `professional_services` per year and the small-company result come from the tax-tests input for the year, as the plugin already does (`03-skill-briefs.md` section 2, Inputs); B6 states the key shape.
- The company statement also prints the line `Effective tax rate computation: supplied by the accountant, not computed here.` in 7.1, and the signer is a principal officer (NTAA s.11(1)(e)).

## 9. Unchanged by B5

The K95 fixture (55c298ff), `books-expected.md` (2f76becf), the K95 books stdout (382bb616), the K95 `books-report.md` and `books-report.json` (as the plugin's `books_report.py` writes them), the K95 `partners-report.md` (section 4 of `b4-expected.md`) and every earlier suite.

## 10. Choices set here, for Anthony's ruling

1. One period per run, chosen by `--period <label>`; files `statement-of-accounts.md` and `.json` in `--out`.
2. Attestation names come from a separate `--attestation` JSON file, not the books profile (whose keys are fixed; adding one would change `books_profile.py` and the B1 key list). Shape and input errors as in 2.2.
3. A partnership's signers are the partners in force on the period's first day. No file means every name is missing (A4 lists them all); a blank name is a missing name; a file error is exit 1, not A4.
4. Line 1 is the books status line; the cover carries the brief's status "draft statement of accounts for review, not audited, not attested".
5. A1 covers 2300 and 2400 at the period end only (nil during the period does not matter). Ref names the rows of the period that post to the account, and says "brought forward" for an earlier balance, instead of listing every earlier row.
6. A2 and A3 are not built in B5 (section 8); B6 builds and tests them.
7. The statement takes its figures from the B3 and B4 reports and adds only the lender schedule, the family and gift notes, the cash at the start and the evidence index.
8. Part 6 prints every B3 column as a line, cash out as negative figures, plus cash at the start (closing cash less net).
9. Part 4's heading becomes "Income and expenditure account (cash basis)" when total income is nil.
10. The statement prints figures as printed (to the kobo), with the B3 and B4 rounding lines. The exact half-kobo form stays in the B4 report.
11. Partnership policy text and the attestation wording as in section 4.
12. An opening position (a K92-like client) is printed as B3 gives it: opening debts appear in the part 3 lines, the evidence index and the F6 to F8 flags; the lender schedule covers `loans` only. No hand case for an opening position is in B5; one is proposed for B8.
13. The evidence index lists bank statements and the profile records relied on, by reference only (section 3.7); no row text and no amounts other than the profile's own and the closing statement balance.
14. Order of checks: books input errors; the attestation file's shape; the books run (B stops); the period; the signers against the partners in force; A1; A4.
