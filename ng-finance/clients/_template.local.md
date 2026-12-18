# Client profile template

Copy to <client>.local.md in your own project folder (not inside this plugin). Fill every field; write TO COLLECT where unknown. Account numbers: last 4 digits only.

```
identity:       legal name, form (individual | partnership | company), BN/RC, Tax ID,
                registration date, commencement date, year-end
tax_authority:  income tax (State IRS name | NRS), tax office, VAT registration status
people:         partners/directors with share %, each partner's Tax ID
residence:      state of residence (individuals), principal place of business
accounts:       bank/wallet list: institution, account no. (last 4 only in shared files),
                currency, date range held, statement source and format
counterparties: family / customers / suppliers / projects / own-accounts register
income_sources: employer / client / platform, country, currency, PAYE or WHT deducted (y/n)
tax_paid:       per year: PAYE, WHT credit notes, direct payments, receipts
reliefs:        rent paid, pension, NHF, NHIS, life insurance, mortgage interest
tcc:            years required, purpose (s.72(4) list), deadline, accountant name
regime:         per year: old law (<=2025) or NTA 2025 (>=2026)
```

## Categorise register

Read by `scripts/client_register.py`. Rules merge over `DEFAULT_RULES` in `scripts/categorize.py` by name. Patterns are case-insensitive regular expressions. Own-account numbers are needed in full for internal-transfer matching, which is why this file stays in the client's own folder.

```json
{
  "rules": [
    {"name": "family_named_counterparty", "field": "remarks", "pattern": "<SURNAME>|<FIRST NAME>",
     "exclude": ["capital_investment_keyword"]},
    {"name": "personal_household_narration", "field": "remarks", "pattern": "<item>|<item>",
     "exclude": ["capital_investment_keyword", "family_named_counterparty"]},
    {"name": "customer_CUS1", "field": "source", "pattern": "<customer account or name>",
     "assign": "customer_income", "counterparty": "CUS1"},
    {"name": "supplier_SUP1", "field": "beneficiary", "pattern": "<supplier account or name>",
     "assign": "purchases", "counterparty": "SUP1"},
    {"name": "lender_LND1_in", "field": "remarks", "pattern": "<loan disbursement narration>",
     "assign": "loan_received", "counterparty": "LND1"},
    {"name": "lender_LND1_out", "field": "remarks", "pattern": "<loan repayment narration>",
     "assign": "loan_repayment", "counterparty": "LND1"},
    {"name": "drawings_P1", "field": "beneficiary", "pattern": "<partner's own account or name>",
     "assign": "drawings", "counterparty": "P1"},
    {"name": "family_FAM1", "field": "remarks", "pattern": "<family member's name>",
     "assign": "family", "counterparty": "FAM1"}
  ],
  "category_priority": ["refund_unmatched", "capital_investment_keyword", "family_named_counterparty",
                        "personal_household_narration", "bank_fee", "pos_purchase_expense",
                        "customer_CUS1", "supplier_SUP1", "lender_LND1_in", "lender_LND1_out",
                        "drawings_P1", "family_FAM1"],
  "own_accounts": [
    {"number": "<account number>", "name_fragment": "<account name as it appears in narrations>", "code": "BK1"}
  ],
  "transfer_pattern": "<narration text that marks a transfer between own accounts>"
}
```

Books-layer rule keys (read by `books_categorize` in `scripts/categorize.py`): `assign` names the category a rule gives (default: the rule name); `counterparty` gives the row a code from the Books profile below. `"assign": "family"` makes a credit `funds_held_in`, and a debit `funds_held_out` while anything is held for that counterparty, otherwise `family_support`. A later rule in `category_priority` overrides an earlier one. Every books category for customers, suppliers, expense types, loans, drawings and family comes from rules in this register; the plugin has no default rules for them. Four default rules in `scripts/categorize.py` also apply: bank charges, card purchases, capital or investment words and refunds. A rule may also give `capital_introduced`, `partnership_drawing`, `dividend_received` or `gift_given` (an individual) or `share_capital` (a company); match these on the counterparty's account number or registered name, never on a narration word such as "dividend" or "gift". `"side": "credit"` or `"side": "debit"` makes a rule match rows on that side only, so a counterparty who both pays and is paid does not give a credit-only category to a debit; the other side stays unsettled. Read `source` or `beneficiary` where the bank has them (Moniepoint); read `remarks` only for a bank without them (GTBank, Stanbic IBTC, Access).

Books input (`scripts/books_input.py`): each `own_accounts` item needs `code`, the Books profile account code below that the statement belongs to; the bridge matches the account number inside each statement to `number`, and stops I1 when an item has no `code`. Every rule needs a `name`, a `field` and a valid `pattern` (or a `base` that names a rule), and every rule with `assign` must be listed in `category_priority`, or the bridge stops I9. `transfer_pattern` is the narration text that confirms a transfer between two of the client's own accounts with the same date-time and amount.

## Books profile

Read by `scripts/books_profile.py`. Keys and shapes are fixed in `evals/books/hand/books-expected.md` section 1.2 of the plugin; any other key stops B1. Every item carries `supplied_by` and `date` (YYYY-MM-DD). Amounts are numbers in naira; shares are text fractions. `partners` is for a partnership only. Codes are the client's own (invented here).

```json
{
  "entity": {"value": "partnership", "supplied_by": "<who>", "date": "2026-01-01"},
  "year_end": {"value": "12-31", "supplied_by": "<who>", "date": "2026-01-01"},
  "commencement_date": {"value": "2023-05-31", "supplied_by": "<who>", "date": "2026-01-01"},
  "periods": [
    {"start": "2023-05-31", "end": "2023-12-31", "supplied_by": "<who>", "date": "2026-01-01"}
  ],
  "accounts": [
    {"code": "BK1", "ledger": "1010", "name": "<bank, last 4 digits only>", "opened": "2023-05-31", "opening_balance": 0, "supplied_by": "<who>", "date": "2026-01-01"}
  ],
  "partners": [
    {"code": "P1", "share": "1/2", "from": "2023-05-31", "to": null, "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "P2", "share": "1/2", "from": "2023-05-31", "to": null, "supplied_by": "<who>", "date": "2026-01-01"}
  ],
  "counterparties": [
    {"code": "CUS1", "role": "customer", "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "SUP1", "role": "supplier", "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "LND1", "role": "lender", "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "LND2", "role": "lender", "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "LND3", "role": "lender", "supplied_by": "<who>", "date": "2026-01-01"},
    {"code": "FAM1", "role": "family", "drawings_partner": "P1", "supplied_by": "<who>", "date": "2026-01-01"}
  ],
  "loans": [
    {"id": "L1", "lender": "LND1", "ledger": "2101", "principal": 0, "received_on": "2023-05-31", "repayments": [], "supplied_by": "<who>", "date": "2026-01-01"}
  ],
  "assets": [],
  "adjustments": [],
  "opening_debts": [
    {"id": "OD1", "counterparty": "LND2", "opening_basis": "confirmed", "amount": 0, "ledger": "2111", "repayments": [], "supplied_by": "<who>", "date": "2026-01-01"},
    {"id": "OD2", "counterparty": "LND3", "opening_basis": "estimate", "amount": null, "owner_estimate": 0, "ledger": "2112", "repayments": [], "supplied_by": "<who>", "date": "2026-01-01"},
    {"id": "OD3", "counterparty": "SUP1", "opening_basis": "confirmed", "amount": 0, "supplied_by": "<who>", "date": "2026-01-01"}
  ]
}
```

`opening_debts` is optional: leave it out when nothing was owed on the commencement date. Each item is one debt owed on that date, to a `lender` or a `supplier` counterparty, one item per counterparty. `confirmed` gives the `amount` the creditor confirms. It is posted in the opening entry, and repayments reduce it. `estimate` has `amount` null and the owner's figure in `owner_estimate`. It is not posted: lender repayments, and supplier payments up to the estimate, are held in "Repaid, opening balance not supplied" until the creditor confirms. A lender item needs a `ledger` (a 2100s code) and `repayments` (`{row_id, interest}`, as in `loans`); a supplier item has neither. A non-zero `opening_balance` on an account is posted on its `opened` date against "Opening balance, not yet attributed" (equity), never as income.

For a company (`"entity": {"value": "company", ...}`), leave out `partners` and give `directors` instead: `[{"code": "D1", "from": "2025-04-01", "to": null, "supplied_by": "<who>", "date": "2026-01-01"}]`, one item per director, `to` null while in office. `directors` is for a company only, and a company needs it. Shareholders are counterparties with `"role": "shareholder"`. In a company's books, a credit in the category `share_capital` (counterparty a shareholder) is share capital paid in. `drawings` with a director's code moves that director's loan account both ways. A family counterparty's `drawings_partner` names a director. The company statement of accounts also needs the year's `tax-tests` result (`--tax-tests`), and its year of assessment must be the calendar year of the period end.

For an individual (`"entity": {"value": "individual", ...}`), leave out `partners` and `directors`. Each loan needs `"purpose": "business"` or `"purpose": "personal"` (an individual only): a business loan's interest is a business expense, a personal loan's interest is drawings. A family counterparty has no `drawings_partner`. Two more roles: `"role": "partnership"` (a partnership the taxpayer is a partner in) and `"role": "dividend_payer"`. The optional list `partnership_shares` (an individual only) brings in the taxpayer's share of each partnership period's profit, typed from that partnership's partner report: `[{"id": "PS1", "partnership": "PTN1", "partner": "P2", "start": "2025-01-01", "end": "2025-12-31", "amount": 0, "source": "<the partner report it is taken from>", "supplied_by": "<who>", "date": "2026-01-01"}]`; a loss share is negative. Individual-only categories: `capital_introduced` (a credit: money paid in from outside these accounts), `partnership_drawing` (a credit from a `partnership` counterparty: cash drawn, not income), `dividend_received` (a credit from a `dividend_payer`) and `gift_given` (a debit, drawings). `drawings` takes no counterparty; `family_support` is support paid (a debit, drawings) or received (a credit, held in equity, not income).

Text that the reports print in a table may not hold a pipe (`|`) or a line break: in this profile, the codes, account names, `supplied_by`, adjustment reasons, asset descriptions and the ids, `partner` and `source` of partnership shares (stop B1); in the input, a row's `id`, `account` and `counterparty`, and `client_code` and `client_name` (an input error). A bank narration (`remarks`) may hold them; the report shows a pipe as `\|` and a line break as a space.
