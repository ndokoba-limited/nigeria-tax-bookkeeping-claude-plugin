# Addendum 3 to b5-expected.md (Step 5.5, job B5): three gift givers

Written by hand by Claude on 2026-11-26, after Anthony's review of the B5 fix and before the test that reads it. No script was run to produce any expected value in this file. `b5-expected.md` (7f498bc7), `b5-expected-addendum.md` (0e097a4f) and `b5-expected-addendum-2.md` (91ec3a4e) are not changed. `statement_of_accounts.py` is not changed. The figures are from the K95 fixture rows (55c298ff).

Why: Anthony's mutant that sorts the gift givers by code in reverse survives. In variant VG (addendum 2, E7) the order of first rows is GFT2, GFT1, which is also reverse code order.

## F1. Variant VG3 (mutant M14c)

K95 with:
- two counterparties added after GFT1, in this order: `{"code": "GFT2", "role": "gift_giver"}` and `{"code": "GFT3", "role": "gift_giver"}`, each with `supplied_by` synthetic and `date` 2026-11-26;
- K95-103 (2024-02-10, 30,000.00) changed to `gift_received`, GFT2;
- K95-113 (2024-10-14, 64,000.00) changed to `gift_received`, GFT3.

GFT1 keeps K95-107 (2024-04-02, 25,000.00, by adjustment).

2024, with the attestation file of `b5-expected.md` section 4: exit 0. The gifts table body of note 5.3, in this order:

`| GFT2 | 30,000.00 | K95-103 |`
`| GFT1 | 25,000.00 | K95-107 |`
`| GFT3 | 64,000.00 | K95-113 |`

Then `Gifts held in equity at the period end: 119,000.00 (not allocated to partners).` (25,000 + 30,000 + 64,000; 3150 was nil at 2023-12-31).

The order of first rows (GFT2, GFT1, GFT3) is neither ascending code order (GFT1, GFT2, GFT3, which is also profile order) nor descending code order (GFT3, GFT2, GFT1). It is not the reverse of the first-row order either (GFT3, GFT1, GFT2).
