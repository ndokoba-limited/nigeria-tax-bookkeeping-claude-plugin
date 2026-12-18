# Addendum 2 to b8-expected.md (Step 5.5, job B8): hand cases for the categorize.py survivors

Written by hand on 2026-11-30 after the first run of `mutate_categorize.py` (32 mutants: 27 caught, 5 survived) and before any test for them, and hashed before any script reads it. `categorize.py` (plugin d73347a9) is not changed: each case states what the placed code does by its own rules (its docstring and code), and each survivor is a rule that no test exercised. The tests go in a new file `test_categorize_b8.py`, added to `mutate_categorize.py`'s tests. Invented rows only.

Frames as `test_categorize_baseline.py` `frame` (remarks given; beneficiary and source empty; debit 1.0, credit 0.0; trans_date 2024-01-01 10:00:00) unless stated.

## K1. A base rule's mask is copied (mutant C04)

A rule with `"base"` starts from a copy of the base rule's mask, so narrowing it by its excludes does not change the base rule. Case: register `{"rules": [{"name": "R", "field": "remarks", "pattern": "purchase", "exclude": ["pos_terminal"]}], "category_priority": ["R"]}`, one row `POS purchase refund`.
- `pos_terminal` matches the row; `pos_purchase_expense` (base `pos_terminal`, excludes `refund_unmatched`) does not; `R` is `purchase` and not `pos_terminal`, so it does not match.
- Expected: category `uncategorized`; the mask `pos_terminal` is True for the row.

## K2. A missing field value is empty text, not "nan" (mutant C08)

Case: register `{"rules": [{"name": "N", "field": "remarks", "pattern": "nan"}], "category_priority": ["N"]}`, rows with remarks `None` and `banana`.
- Expected: `["uncategorized", "N"]`.

## K3. A helper rule is never assigned (mutant C09)

Case: register `{"category_priority": ["pos_terminal"]}`, row `POS purchase at SHOP ONE`.
- `pos_terminal` has `"category": false`, so it is never assigned, also when it is listed in `category_priority`.
- Expected: `uncategorized`.

## K4. Transfer pairs are numbered by their earliest row (mutant C17)

`books_categorize`, frame of `test_categorize_books.py` `frame`, four rows all at `2024-03-01 10:00:00`: `A1` (BK1, debit 100), `Z9` (BK2, credit 100), `B1` (BK1, debit 50), `C1` (BK2, credit 50); `transfer_pairs` `[("B1", "C1"), ("A1", "Z9")]`.
- Pairs are ordered by the smallest (trans_date, id) of their two rows: (A1, Z9) has A1, (B1, C1) has B1, so (A1, Z9) is `T1` and (B1, C1) is `T2`.
- Expected `transfer_pair`, in row order A1, Z9, B1, C1: `T1, T1, T2, T2`.

## K5. An internal-transfer match needs the same amount to 0.01 (mutant C30)

`find_internal_transfers`, the frames of `test_categorize_baseline.py` `Transfers` cut to one row each: a: remarks `Transfer to self`, beneficiary `2222`, source `1111`, debit 1000.00; b: remarks `Transfer from self`, beneficiary `2222`, source `1111`, credit 1000.50; both 2024-01-01 10:00:00; ids as that test; pattern `transfer`.
- 1000.50 differs from 1000.00 by 0.50, above the tolerance of 0.01.
- Expected: confirmed `[]`; ambiguous `[{"row_a": 0, "reason": "no counterpart with same time and amount"}]`.
- With b's credit 1000.01 (within 0.01): confirmed `[{"row_a": 0, "row_b": 0, "amount": 1000.0}]`, ambiguous `[]`.
