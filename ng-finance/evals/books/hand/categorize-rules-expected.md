# Hand case: register rules for the B7 categories (Step 5.5, job B9; B7 addendum P6, choice 9)

Written by hand by Claude on 2026-12-01, before any code change. Invented rows only. Rules follow `scripts/categorize.py` d73347a9 as it stands, plus the two changes proposed in section 1.

## 1. Finding and proposal

Today a register rule cannot give any of `capital_introduced`, `partnership_drawing`, `dividend_received` or `gift_given`: `books_categorize` raises `ValueError: Rule '<name>' assigns unknown category '<category>'`, because `ASSIGNABLE` is built from `BOOKS_CATEGORIES`, which lacks them. The same holds for the company's `share_capital` (B6). Probe run 2026-12-01 on a one-row invented frame: all five raise the error; `customer_income` is assigned. So a real row reaches these categories only through a profile adjustment.

Proposal (Anthony's default):
1. The five categories join `ASSIGNABLE`, so a register rule may give them. Nothing in `DEFAULT_RULES` gives them: no narration word ("dividend", "gift", "capital") sets them. A rule matches the counterparty as the register identifies it (an account number or a registered name, in `source` or `beneficiary`; in `remarks` only for a bank without those columns, **choice C4-1**). A row no rule matches stays `uncategorized` and goes to suspense.
2. **Choice C4-2:** an optional rule key `side`, `"credit"` or `"debit"`. A rule with `side` matches only rows on that side. Without it, a rule for a counterparty who both pays and is paid (the owner's savings account, a partnership) gives a credit-only category to a debit, and `books.py` stops B4 ("has no account for a debit row"). With it, the other side stays unsettled and is listed for the owner. A rule without `side` works as today.
3. The entity is not checked by `categorize.py`. A partnership or company register that gives an individual category is stopped by `books.py` B4 ("category '<category>' is for an individual"), as built in B7.

Where the work belongs: the engine change (1 and 2), its tests on these rows, and the template text are B9, so the bridge and the `categorize` and `books` skills describe a step that exists. The real register entries (which account is the owner's savings, which payer is a dividend payer) are B11, on real data, local only.

## 2. Register used (individual, invented codes)

Books profile counterparties: `PTN1` role partnership, `DIV1` role dividend_payer, `FRD1` role family (no `drawings_partner`, an individual).

```json
{
  "rules": [
    {"name": "capital_OWN", "field": "source", "pattern": "OWNER SAVINGS SYNTH", "assign": "capital_introduced", "side": "credit"},
    {"name": "partnership_PTN1", "field": "source", "pattern": "SYNTH-PTN-0001", "assign": "partnership_drawing", "counterparty": "PTN1", "side": "credit"},
    {"name": "dividend_DIV1", "field": "source", "pattern": "DIVCO SYNTH", "assign": "dividend_received", "counterparty": "DIV1", "side": "credit"},
    {"name": "gift_FRD1", "field": "beneficiary", "pattern": "FRIEND ONE SYNTH", "assign": "gift_given", "counterparty": "FRD1", "side": "debit"}
  ],
  "category_priority": ["refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense",
                        "capital_OWN", "partnership_PTN1", "dividend_DIV1", "gift_FRD1"]
}
```

`capital_OWN` has no counterparty: `books.py` requires none for `capital_introduced` (individual-expected.md 1.6).

## 3. Hand rows and expected result

All on account BK1. `debit` and `credit` in naira.

| id | trans_date | remarks | beneficiary | source | debit | credit | category | counterparty |
|---|---|---|---|---|---|---|---|---|
| C1 | 2025-01-06 10:00:00 | Top up from savings (synthetic) | | OWNER SAVINGS SYNTH | 0 | 50000 | capital_introduced | null |
| C2 | 2025-01-20 10:00:00 | Back to savings (synthetic) | OWNER SAVINGS SYNTH | | 5000 | 0 | uncategorized | null |
| C3 | 2025-02-03 10:00:00 | Partner drawing (synthetic) | | SYNTH-PTN-0001 | 0 | 30000 | partnership_drawing | PTN1 |
| C4 | 2025-02-10 10:00:00 | Capital contribution to SYNTH-PTN-0001 | SYNTH-PTN-0001 | | 10000 | 0 | capital_investment_keyword | null |
| C5 | 2025-03-03 10:00:00 | Interim dividend (synthetic) | | DIVCO SYNTH | 0 | 2000 | dividend_received | DIV1 |
| C6 | 2025-03-10 10:00:00 | Dividend payment (synthetic) | | UNKNOWN SYNTH | 0 | 1500 | uncategorized | null |
| C7 | 2025-04-01 10:00:00 | Birthday gift (synthetic) | FRIEND ONE SYNTH | | 10000 | 0 | gift_given | FRD1 |
| C8 | 2025-04-15 10:00:00 | Gift from friend (synthetic) | | FRIEND ONE SYNTH | 0 | 3000 | uncategorized | null |
| C9 | 2025-05-02 10:00:00 | Gift (synthetic) | GIFT SHOP SYNTH | | 4000 | 0 | uncategorized | null |

Why:
- C1, C3, C5, C7: the register rule on the counterparty, on its side.
- C2: the owner's savings account, but a debit; `capital_OWN` is credit only, so unsettled (without `side` it would be `capital_introduced` and `books.py` would stop B4).
- C4: the partnership's number, but a debit; `partnership_PTN1` is credit only. The narration word "Capital" then matches the default `capital_investment_keyword` rule, which `books.py` posts to suspense (MAP: SUSPENSE), so the row is listed, not guessed.
- C6: the word "Dividend" but no registered payer: unsettled.
- C8: a credit from the friend; `gift_FRD1` is debit only: unsettled.
- C9: the word "Gift" but no registered counterparty: unsettled.

Expected stops of the engine (each a change to the register above; `books_categorize` raises `ValueError`, the bridge prints it as I9):

| Case | Change | Expected |
|---|---|---|
| R1 | `"side": "both"` on `capital_OWN` | `Rule 'capital_OWN' has side 'both'; use credit or debit` |
| R2 | `gift_FRD1` assigns `gift` | `Rule 'gift_FRD1' assigns unknown category 'gift'` (as today) |

The R1 wording is set here; R2 is the existing wording.
