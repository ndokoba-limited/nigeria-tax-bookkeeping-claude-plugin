# Erratum to categorize-rules-expected.md (B9, finding F1, accepted by Anthony 2026-12-01)

Written by hand by Claude on 2026-12-01, before any test reads it. Invented rows only. It corrects the reasons given for C2, C4 and C8 in section 3 of categorize-rules-expected.md (773469cf) and adds rows that exercise the `side` key. Every expected category and counterparty of C1 to C9 stands.

## E1. Corrected reasons

- C2: `capital_OWN` reads `source`, and C2 names the savings account in `beneficiary` (its `source` is empty), so the rule does not match it, with or without `side`. Unsettled.
- C4: `partnership_PTN1` reads `source`, and C4 names the partnership in `beneficiary`, so the rule does not match it, with or without `side`. The default `capital_investment_keyword` rule ("Capital") gives the category, which `books.py` posts to suspense.
- C8: `gift_FRD1` reads `beneficiary`, and C8 names the friend in `source`, so the rule does not match it, with or without `side`. Unsettled.

The sentence "without `side` it would be `capital_introduced` and `books.py` would stop B4" under C2 is withdrawn. C1 to C9 give the same result with or without `side`; they do not exercise it.

## E2. Rows that exercise `side`

A bank with no `source` or `beneficiary` column (Stanbic, GTBank, Access), so the rules read `remarks` (ruling C4-1: a remarks-field counterparty rule only for such a bank). The pattern is the counterparty's registered identity, never a narration word. Register:

```json
{
  "rules": [
    {"name": "capital_OWN", "field": "remarks", "pattern": "OWNER SAVINGS SYNTH", "assign": "capital_introduced", "side": "credit"},
    {"name": "partnership_PTN1", "field": "remarks", "pattern": "SYNTH-PTN-0001", "assign": "partnership_drawing", "counterparty": "PTN1", "side": "credit"},
    {"name": "gift_FRD1", "field": "remarks", "pattern": "FRIEND ONE SYNTH", "assign": "gift_given", "counterparty": "FRD1", "side": "debit"}
  ],
  "category_priority": ["refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense",
                        "capital_OWN", "partnership_PTN1", "gift_FRD1"]
}
```

Rows on account BK3, `beneficiary` and `source` empty. "No side" is the same register with every `side` key taken out.

| id | trans_date | remarks | debit | credit | category | counterparty | category, no side | counterparty, no side |
|---|---|---|---|---|---|---|---|---|
| D1 | 2025-06-02 00:00:00 | TRF FROM OWNER SAVINGS SYNTH | 0 | 50000 | capital_introduced | null | capital_introduced | null |
| D2 | 2025-06-09 00:00:00 | TRF TO OWNER SAVINGS SYNTH | 5000 | 0 | uncategorized | null | capital_introduced | null |
| D3 | 2025-06-16 00:00:00 | DRAWING FROM SYNTH-PTN-0001 | 0 | 30000 | partnership_drawing | PTN1 | partnership_drawing | PTN1 |
| D4 | 2025-06-23 00:00:00 | CAPITAL CONTRIBUTION TO SYNTH-PTN-0001 | 10000 | 0 | capital_investment_keyword | null | partnership_drawing | PTN1 |
| D5 | 2025-06-30 00:00:00 | GIFT TO FRIEND ONE SYNTH | 10000 | 0 | gift_given | FRD1 | gift_given | FRD1 |
| D6 | 2025-07-07 00:00:00 | GIFT FROM FRIEND ONE SYNTH | 0 | 3000 | uncategorized | null | gift_given | FRD1 |

Why:
- D1, D3, D5: the rule matches the counterparty on its side.
- D2: the savings account on a debit; `capital_OWN` is credit only, so unsettled. Without `side` it is `capital_introduced`, a category `books.py` refuses on a debit (B4, "has no account for a debit row").
- D4: the partnership on a debit; `partnership_PTN1` is credit only, so the default `capital_investment_keyword` rule ("CAPITAL") stands. Without `side`, the partnership rule comes later in the priority and gives `partnership_drawing` with PTN1, which `books.py` refuses on a debit (B4).
- D6: the friend on a credit; `gift_FRD1` is debit only, so unsettled. Without `side` it is `gift_given`, refused on a credit (B4).

So `side` turns three rows that `books.py` would stop on into rows listed as unsettled or left to the default rule.
