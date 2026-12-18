# Addendum 4 to bridge-expected.md (B9 phase 3 review, Anthony's wording ruling of 2026-12-01)

Written by hand by Claude on 2026-12-01, before any code or test change for it. Invented data only.

## D1. The finding

The bridge's first output line said the categories come "from the client's register only". That is wrong: `categorize.py`'s `DEFAULT_RULES` also give four categories, `bank_fee` (bank charges: VAT, stamp duty, SMS alert and ATM charges), `pos_purchase_expense` (card-terminal purchases), `capital_investment_keyword` (capital or investment words) and `refund_unmatched` (refunds). The base K91 output has three `bank_fee` rows (BK1-20240110-02, BK1-20240229-01, BK3-20240229-01), all from the default rule.

## D2. The new first line

Old line:

```
Books input from bank statements for the books script: categories from the client's register only; no row edited.
```

New line:

```
Books input from bank statements for the books script: categories from the client's register and four default rules (bank charges, card purchases, capital or investment words, refunds); no row edited.
```

## D3. Every expected output that carries it

The new line replaces the old one, as the first line, in each of these; every other line stands:
- bridge-expected.md section 4 (the base stdout; already replaced by addendum A5);
- bridge-expected-addendum.md A5 (the base stdout) and A6 (V13);
- bridge-expected-addendum-2.md B4 (V15), and every run its tables point to "stdout as A5": B2 case O8, B3 V19d, B6 V16;
- bridge-expected-addendum-3.md W15 (V22, "stdout as A5").

Stop blocks do not carry the first line and are unchanged.

## D4. The command's help text

The `--help` description of `books_input.py` said "(categories from the client's register only; no row edited)". It becomes "(categories from the client's register and four default rules; no row edited)".
