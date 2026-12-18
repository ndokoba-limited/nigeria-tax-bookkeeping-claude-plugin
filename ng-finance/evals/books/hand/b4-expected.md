# Hand calculation: partner allocation and current accounts (Step 5.5, job B4 oracle)

Calculated by hand by Claude on 2026-11-26, before any B4 code exists. No script was run on any fixture for this file. Synthetic data only: the invented partnership K95 (`evals/books/inputs/K95-books-partnership.json`, sha256 55c298ff...), two invented variants of it written here (VT and VL), and K92 run A (`evals/books/inputs/K92-run-a.json`, 93f99a42...).

Rules come from `docs/handover/02-build-plan.md` job B4 and design decisions 10, 11 and 14, `books-expected.md` sections 4 (rule 7), 6, 7, 15, 16 and 19, and Anthony's B3 rulings of 2026-11-05 (one report per run; the rounding line printed in B3's position and hand-off; the partner allocation report of section 16 kept for B4). Choices this file makes are marked **set here** and listed in section 9 for Anthony's ruling.

`books-expected.md` (2f76becf), the K95 fixture (55c298ff) and the K95 books stdout (382bb616) are not changed by B4.

## 1. Output contract (set here)

- New script `scripts/books_partners.py`: `python books_partners.py INPUT.json [--profile CLIENT.local.md] --out DIR`. It runs the books (`books.check_profile`, `books.check_supported`, `books.build`, the same path as `books_report.run`), so its stops, stop text and exit codes are those of `books.py`: 3 stopped (stdout is `books.render_stop`, no files written), 1 input or usage error (message on stderr), 0 success. `--out` is required.
- On success it writes `DIR/partners-report.md` and `DIR/partners-report.json` (UTF-8, LF line ends) and prints four ASCII lines: the status line, `Wrote <md path>`, `Wrote <json path>`, and `Partners: <codes, comma and space>. Periods: <n>. Rounding lines: <a> in profit shares, <b> in current accounts.` It does not print any figure. `books.py`, `books_report.py` and their outputs are not changed.
- Partnership only, as `books.py` (`check_supported`). Partner order: first appearance in `books_profile.partners`. Period order: as in the books result.
- Two runs on the same input are byte-identical, and the console run passes under `PYTHONIOENCODING=cp1252`.

## 2. Allocation and current-account rules

1. **Ratio and effective dates.** The shares for a period are the `partners` entries in force on the period's first day (`books.in_force`). `books.py` stop B8 already guarantees they sum to 1 and do not change inside a period (`books-expected.md` section 6), so no time apportionment is ever made. A partner with no entry in force on that day is **not in force** for the period: share `null` in JSON, `not in force` in markdown, counted as 0 in the roll-forward (**set here**).
2. **Profit.** The cash-basis profit for the period: total income (4000, 4100) less total expenses, from the trial balance before closing, the same figure as `books_report.profit_and_loss` and `books-expected.md` section 14. A loss is negative.
3. **Share.** Each partner in force gets profit x share, exact (a Fraction). A loss gives a negative share. Nothing is rounded before printing.
4. **Rounding (money.py).** Every printed figure is `money.round_kobo` of its own exact value (half away from zero, so -14,321.625 prints -14,321.63), printed through `books.text` (`money.naira` without the sign). A total is printed from its own exact value.
5. **Rounding line, profit shares** (`books-expected.md` section 6): printed profit less the sum of the printed shares of the partners in force; printed when not nil, else `none`.
6. **Current account roll-forward.** Opening = the partner's current account (32n0) balance at the period start, a credit balance positive. Drawings = the net of the partner's drawings account (33n0) postings in the period before closing entry C3 (debits positive). Closing = opening + share - drawings, exact; it equals the 32n0 balance after C3.
7. **Rounding line, current accounts (set here):** printed closing less (printed opening + printed share - printed drawings); printed when not nil, else `none`. Display only, not posted.
8. **Family support (set here):** the part of drawings posted by a row whose posted category (after adjustments) is `family_support`, or the excess of a `funds_held_out` row above the held balance (F2). Shown as the amount and the row ids in journal order, or `none`.
9. **Not allocated to partners (set here):** the period's flags F5 (gifts held in equity) and F6 (opening balance not yet attributed), word for word from the books result, in its flag order. These balances are never shared to partners.
10. **Exact display (set here):** in markdown a figure whose exact value differs from its printed value is shown as `<exact>; <printed>`. The exact value is a decimal (thousands commas, at least two places, no trailing zeros beyond two) when it has at most six decimal places, otherwise a mixed number of naira in lowest terms (`8,316 2/3`; a value under one naira is `2/3`; negative values lead with `-`). In JSON every figure is `{"text", "exact"}` as `books.money_obj` (`exact` is `str(Fraction)`).
11. **Shares** are printed as `str(Fraction)` in lowest terms (`1/2`, `3/10`, `1`). A `to` of null prints `open`.

## 3. JSON layout (set here)

Keys in this order:

```
{"status_line", "client_code",
 "agreement": [{"partner", "share", "from", "to", "supplied_by", "date"}],          profile order
 "periods": [{"period", "start", "end", "profit",
              "in_force": [{"partner", "share", "from", "to"}],
              "allocation": [{"partner", "share", "amount"}],                         every partner; share and amount null when not in force
              "printed_parts_sum", "rounding_difference", "not_allocated"}],          printed_parts_sum is text; rounding_difference money or null; not_allocated a list of flag objects
 "current_accounts": [{"partner", "period", "opening", "share", "drawings", "family_support",
                       "family_support_rows", "closing", "rounding_difference"}]}     partner order, then period order; share null when not in force
```

## 4. K95 as supplied (done-when: 2024 at 1/2, 1/2; 2027 at 3/10, 7/10)

Figures from `books-expected.md` sections 14 and 16, worked again here.

- Profits: 2023 13,857.26; 2024 136,807.02; 2025 24,950.00; 2026 117,950.00; 2027 24,950.05.
- 2024 at 1/2: 136,807.02 / 2 = 68,403.51 each, exactly; parts 136,807.02; no rounding line.
- 2027 at 3/10 and 7/10: 7,485.015 and 17,465.035; printed 7,485.02 and 17,465.04; parts 24,950.06; rounding 24,950.05 - 24,950.06 = -0.01.
- Drawings: P1 2023 10,000.00 (K95-016); 2024 27,000.00 = 15,000.00 (K95-114) + 12,000.00 family support (K95-110: 52,000.00 out against 40,000.00 held from K95-109, F2); 2026 20,000.00 (K95-303). P2 2023 10,000.00 (K95-017); 2024 22,000.00 = 15,000.00 (K95-115) + 7,000.00 family support (K95-108, `family_support`, FAM2 to P2); 2026 20,000.00 (K95-304). K95-013 (2023) clears 60,000.00 held exactly: no family support.
- Roll-forward: as `books-expected.md` section 16. 2027 P1 89,782.14 + 7,485.015 = 97,267.155, printed 97,267.16; printed parts 89,782.14 + 7,485.02 = 97,267.16, no line. P2 94,782.14 + 17,465.035 = 112,247.175, printed 112,247.18; parts 112,247.18, no line. No current-account rounding line in K95.
- Not allocated: F5 25,000.00 in 2024 to 2027 (`books-expected.md` section 8).
- Summary line: `Partners: P1, P2. Periods: 5. Rounding lines: 1 in profit shares, 0 in current accounts.`

Expected `partners-report.md`, byte for byte (the file ends with one newline after the last line):

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Partner allocation and current accounts

Client: K95

## Partnership agreement as supplied

| Partner | Share | From | To | Supplied by | Date |
|---|---|---|---|---|---|
| P1 | 1/2 | 2023-05-31 | 2026-12-31 | synthetic | 2026-11-04 |
| P2 | 1/2 | 2023-05-31 | 2026-12-31 | synthetic | 2026-11-04 |
| P1 | 3/10 | 2027-01-01 | open | synthetic | 2026-11-04 |
| P2 | 7/10 | 2027-01-01 | open | synthetic | 2026-11-04 |

## Profit shares

| Period | Start | End | Profit | Shares in force | P1 | P2 | Printed parts sum | Rounding difference |
|---|---|---|---|---|---|---|---|---|
| 2023 | 2023-05-31 | 2023-12-31 | 13,857.26 | P1 1/2, P2 1/2 | 6,928.63 | 6,928.63 | 13,857.26 | none |
| 2024 | 2024-01-01 | 2024-12-31 | 136,807.02 | P1 1/2, P2 1/2 | 68,403.51 | 68,403.51 | 136,807.02 | none |
| 2025 | 2025-01-01 | 2025-12-31 | 24,950.00 | P1 1/2, P2 1/2 | 12,475.00 | 12,475.00 | 24,950.00 | none |
| 2026 | 2026-01-01 | 2026-12-31 | 117,950.00 | P1 1/2, P2 1/2 | 58,975.00 | 58,975.00 | 117,950.00 | none |
| 2027 | 2027-01-01 | 2027-12-31 | 24,950.05 | P1 3/10, P2 7/10 | 7,485.015; 7,485.02 | 17,465.035; 17,465.04 | 24,950.06 | -0.01 |

## Current accounts

| Partner | Period | Opening | Share | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|---|
| P1 | 2023 | 0.00 | 6,928.63 | 10,000.00 | none | -3,071.37 | none |
| P1 | 2024 | -3,071.37 | 68,403.51 | 27,000.00 | 12,000.00 (K95-110) | 38,332.14 | none |
| P1 | 2025 | 38,332.14 | 12,475.00 | 0.00 | none | 50,807.14 | none |
| P1 | 2026 | 50,807.14 | 58,975.00 | 20,000.00 | none | 89,782.14 | none |
| P1 | 2027 | 89,782.14 | 7,485.015; 7,485.02 | 0.00 | none | 97,267.155; 97,267.16 | none |
| P2 | 2023 | 0.00 | 6,928.63 | 10,000.00 | none | -3,071.37 | none |
| P2 | 2024 | -3,071.37 | 68,403.51 | 22,000.00 | 7,000.00 (K95-108) | 43,332.14 | none |
| P2 | 2025 | 43,332.14 | 12,475.00 | 0.00 | none | 55,807.14 | none |
| P2 | 2026 | 55,807.14 | 58,975.00 | 20,000.00 | none | 94,782.14 | none |
| P2 | 2027 | 94,782.14 | 17,465.035; 17,465.04 | 0.00 | none | 112,247.175; 112,247.18 | none |

## Not allocated to partners

| Period | Note |
|---|---|
| 2023 | none |
| 2024 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |
| 2025 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |
| 2026 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |
| 2027 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |

Rounding differences are display only and not posted: the ledger keeps exact values, and no kobo is moved to any partner.
```

K95 JSON exact values (`exact` strings, `str(Fraction)`, read as Fractions): 2027 P1 share 7485015/1000 = 1497003/200, P2 17465035/1000 = 3493007/200; closing P1 97267155/1000 = 19453431/200, P2 112247175/1000 = 4489887/40; 2027 rounding_difference -1/100; every 2023 to 2026 rounding_difference null.

## 5. Variant VT: a third partner joins on 2025-01-01, shares in thirds

K95 with `books_profile.partners` replaced by these five entries (`supplied_by` synthetic, `date` 2026-11-26); nothing else changes. B8 passes: the only change day is 2025-01-01, a period start; the shares sum to 1 on every day; no partner overlaps. P3 gets accounts 3230 and 3330.

| Partner | Share | From | To |
|---|---|---|---|
| P1 | 1/2 | 2023-05-31 | 2024-12-31 |
| P2 | 1/2 | 2023-05-31 | 2024-12-31 |
| P1 | 1/3 | 2025-01-01 | null |
| P2 | 1/3 | 2025-01-01 | null |
| P3 | 1/3 | 2025-01-01 | null |

Working:
- 2023 and 2024 as K95 (P3 not in force).
- 2025: 24,950.00 / 3 = 8,316 2/3 each, printed 8,316.67; parts 24,950.01; rounding -0.01.
- 2026: 117,950.00 / 3 = 39,316 2/3 each, printed 39,316.67; parts 117,950.01; rounding -0.01.
- 2027: 24,950.05 / 3 = 8,316.68333... = 8,316 41/60 each, printed 8,316.68; parts 24,950.04; rounding 0.01.
- P1: 2025 38,332.14 + 8,316 2/3 = 46,648 + 7/50 + 2/3 = 46,648 121/150 (46,648.8066...), printed 46,648.81; parts 38,332.14 + 8,316.67 = 46,648.81, no line. 2026: 46,648 121/150 + 39,316 2/3 - 20,000 = 65,964 + 221/150 = 65,965 71/150 (65,965.4733...), printed 65,965.47; parts 46,648.81 + 39,316.67 - 20,000.00 = 65,965.48; line -0.01. 2027: 65,965 71/150 + 8,316 41/60 = 74,281 + 142/300 + 205/300 = 74,282 47/300 (74,282.1566...), printed 74,282.16; parts 65,965.47 + 8,316.68 = 74,282.15; line 0.01.
- P2: 2025 43,332.14 + 8,316 2/3 = 51,648 121/150, printed 51,648.81, no line. 2026 70,965 71/150, printed 70,965.47; parts 51,648.81 + 39,316.67 - 20,000.00 = 70,965.48; line -0.01. 2027 79,282 47/300, printed 79,282.16; parts 79,282.15; line 0.01.
- P3: 2023 and 2024 opening 0.00, not in force, closing 0.00. 2025 8,316 2/3, printed 8,316.67. 2026 8,316 2/3 + 39,316 2/3 = 47,633 1/3, printed 47,633.33; parts 8,316.67 + 39,316.67 = 47,633.34; line -0.01. 2027 47,633 1/3 + 8,316 41/60 = 55,949 + 20/60 + 41/60 = 55,950 1/60 (55,950.0166...), printed 55,950.02; parts 47,633.33 + 8,316.68 = 55,950.01; line 0.01.
- Check 2027: 74,282 47/300 + 79,282 47/300 + 55,950 5/300 = 209,514 99/300 = 209,514.33; with the gifts 25,000.00 that is 234,514.33, K95's 2027 net assets (`books-expected.md` section 15).
- Not allocated as K95. Summary: `Partners: P1, P2, P3. Periods: 5. Rounding lines: 3 in profit shares, 6 in current accounts.`

Expected markdown: the K95 file with these sections in place of the K95 ones (status line, title, client line, the not-allocated section and the last line are as K95):

```markdown
## Partnership agreement as supplied

| Partner | Share | From | To | Supplied by | Date |
|---|---|---|---|---|---|
| P1 | 1/2 | 2023-05-31 | 2024-12-31 | synthetic | 2026-11-26 |
| P2 | 1/2 | 2023-05-31 | 2024-12-31 | synthetic | 2026-11-26 |
| P1 | 1/3 | 2025-01-01 | open | synthetic | 2026-11-26 |
| P2 | 1/3 | 2025-01-01 | open | synthetic | 2026-11-26 |
| P3 | 1/3 | 2025-01-01 | open | synthetic | 2026-11-26 |

## Profit shares

| Period | Start | End | Profit | Shares in force | P1 | P2 | P3 | Printed parts sum | Rounding difference |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 2023-05-31 | 2023-12-31 | 13,857.26 | P1 1/2, P2 1/2 | 6,928.63 | 6,928.63 | not in force | 13,857.26 | none |
| 2024 | 2024-01-01 | 2024-12-31 | 136,807.02 | P1 1/2, P2 1/2 | 68,403.51 | 68,403.51 | not in force | 136,807.02 | none |
| 2025 | 2025-01-01 | 2025-12-31 | 24,950.00 | P1 1/3, P2 1/3, P3 1/3 | 8,316 2/3; 8,316.67 | 8,316 2/3; 8,316.67 | 8,316 2/3; 8,316.67 | 24,950.01 | -0.01 |
| 2026 | 2026-01-01 | 2026-12-31 | 117,950.00 | P1 1/3, P2 1/3, P3 1/3 | 39,316 2/3; 39,316.67 | 39,316 2/3; 39,316.67 | 39,316 2/3; 39,316.67 | 117,950.01 | -0.01 |
| 2027 | 2027-01-01 | 2027-12-31 | 24,950.05 | P1 1/3, P2 1/3, P3 1/3 | 8,316 41/60; 8,316.68 | 8,316 41/60; 8,316.68 | 8,316 41/60; 8,316.68 | 24,950.04 | 0.01 |

## Current accounts

| Partner | Period | Opening | Share | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|---|
| P1 | 2023 | 0.00 | 6,928.63 | 10,000.00 | none | -3,071.37 | none |
| P1 | 2024 | -3,071.37 | 68,403.51 | 27,000.00 | 12,000.00 (K95-110) | 38,332.14 | none |
| P1 | 2025 | 38,332.14 | 8,316 2/3; 8,316.67 | 0.00 | none | 46,648 121/150; 46,648.81 | none |
| P1 | 2026 | 46,648 121/150; 46,648.81 | 39,316 2/3; 39,316.67 | 20,000.00 | none | 65,965 71/150; 65,965.47 | -0.01 |
| P1 | 2027 | 65,965 71/150; 65,965.47 | 8,316 41/60; 8,316.68 | 0.00 | none | 74,282 47/300; 74,282.16 | 0.01 |
| P2 | 2023 | 0.00 | 6,928.63 | 10,000.00 | none | -3,071.37 | none |
| P2 | 2024 | -3,071.37 | 68,403.51 | 22,000.00 | 7,000.00 (K95-108) | 43,332.14 | none |
| P2 | 2025 | 43,332.14 | 8,316 2/3; 8,316.67 | 0.00 | none | 51,648 121/150; 51,648.81 | none |
| P2 | 2026 | 51,648 121/150; 51,648.81 | 39,316 2/3; 39,316.67 | 20,000.00 | none | 70,965 71/150; 70,965.47 | -0.01 |
| P2 | 2027 | 70,965 71/150; 70,965.47 | 8,316 41/60; 8,316.68 | 0.00 | none | 79,282 47/300; 79,282.16 | 0.01 |
| P3 | 2023 | 0.00 | not in force | 0.00 | none | 0.00 | none |
| P3 | 2024 | 0.00 | not in force | 0.00 | none | 0.00 | none |
| P3 | 2025 | 0.00 | 8,316 2/3; 8,316.67 | 0.00 | none | 8,316 2/3; 8,316.67 | none |
| P3 | 2026 | 8,316 2/3; 8,316.67 | 39,316 2/3; 39,316.67 | 0.00 | none | 47,633 1/3; 47,633.33 | -0.01 |
| P3 | 2027 | 47,633 1/3; 47,633.33 | 8,316 41/60; 8,316.68 | 0.00 | none | 55,950 1/60; 55,950.02 | 0.01 |
```

## 6. Variant VL: a loss period with a half kobo

K95 with one more adjustment appended to `books_profile.adjustments`: `{"row_id": "K95-012", "category": "gift_received", "counterparty": "GFT1", "reason": "loss variant (synthetic)", "supplied_by": "synthetic", "date": "2026-11-26"}`. Nothing else changes. K95-012 (2023-09-04, credit 42,500.51, CUS2) becomes a gift held in 3150, so 2023 sales fall to 85,000.00.

Working:
- 2023 profit: 13,857.26 - 42,500.51 = -28,643.25 (income 85,000.00 + 3,200.00 = 88,200.00, expenses 116,843.25). At 1/2: -14,321.625 each, rounded half away from zero to -14,321.63; parts -28,643.26; rounding -28,643.25 - (-28,643.26) = 0.01. 2024 to 2027 as K95.
- P1: 2023 0 - 14,321.625 - 10,000 = -24,321.625, printed -24,321.63; parts 0.00 - 14,321.63 - 10,000.00 = -24,321.63, no line. 2024 -24,321.625 + 68,403.51 - 27,000 = 17,081.885, printed 17,081.89; parts -24,321.63 + 68,403.51 - 27,000.00 = 17,081.88; line 0.01. 2025 29,556.885, printed 29,556.89; parts 17,081.89 + 12,475.00 = 29,556.89, no line. 2026 29,556.885 + 58,975 - 20,000 = 68,531.885, printed 68,531.89; no line. 2027 68,531.885 + 7,485.015 = 76,016.90 exactly; parts 68,531.89 + 7,485.02 = 76,016.91; line -0.01.
- P2: 2023 -24,321.625. 2024 -24,321.625 + 68,403.51 - 22,000 = 22,081.885, printed 22,081.89; parts 22,081.88; line 0.01. 2025 34,556.885, no line. 2026 73,531.885, no line. 2027 73,531.885 + 17,465.035 = 90,996.92 exactly; parts 73,531.89 + 17,465.04 = 90,996.93; line -0.01.
- Check 2027: 76,016.90 + 90,996.92 + gifts 67,500.51 = 234,514.33, K95's 2027 net assets (net assets do not change; only the split between equity lines does).
- Not allocated: F5 42,500.51 in 2023; F5 67,500.51 in 2024 to 2027.
- Summary: `Partners: P1, P2. Periods: 5. Rounding lines: 1 in profit shares, 4 in current accounts.`

Expected markdown: the K95 file with these sections in place of the K95 ones (agreement table as K95):

```markdown
## Profit shares

| Period | Start | End | Profit | Shares in force | P1 | P2 | Printed parts sum | Rounding difference |
|---|---|---|---|---|---|---|---|---|
| 2023 | 2023-05-31 | 2023-12-31 | -28,643.25 | P1 1/2, P2 1/2 | -14,321.625; -14,321.63 | -14,321.625; -14,321.63 | -28,643.26 | 0.01 |
| 2024 | 2024-01-01 | 2024-12-31 | 136,807.02 | P1 1/2, P2 1/2 | 68,403.51 | 68,403.51 | 136,807.02 | none |
| 2025 | 2025-01-01 | 2025-12-31 | 24,950.00 | P1 1/2, P2 1/2 | 12,475.00 | 12,475.00 | 24,950.00 | none |
| 2026 | 2026-01-01 | 2026-12-31 | 117,950.00 | P1 1/2, P2 1/2 | 58,975.00 | 58,975.00 | 117,950.00 | none |
| 2027 | 2027-01-01 | 2027-12-31 | 24,950.05 | P1 3/10, P2 7/10 | 7,485.015; 7,485.02 | 17,465.035; 17,465.04 | 24,950.06 | -0.01 |

## Current accounts

| Partner | Period | Opening | Share | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|---|
| P1 | 2023 | 0.00 | -14,321.625; -14,321.63 | 10,000.00 | none | -24,321.625; -24,321.63 | none |
| P1 | 2024 | -24,321.625; -24,321.63 | 68,403.51 | 27,000.00 | 12,000.00 (K95-110) | 17,081.885; 17,081.89 | 0.01 |
| P1 | 2025 | 17,081.885; 17,081.89 | 12,475.00 | 0.00 | none | 29,556.885; 29,556.89 | none |
| P1 | 2026 | 29,556.885; 29,556.89 | 58,975.00 | 20,000.00 | none | 68,531.885; 68,531.89 | none |
| P1 | 2027 | 68,531.885; 68,531.89 | 7,485.015; 7,485.02 | 0.00 | none | 76,016.90 | -0.01 |
| P2 | 2023 | 0.00 | -14,321.625; -14,321.63 | 10,000.00 | none | -24,321.625; -24,321.63 | none |
| P2 | 2024 | -24,321.625; -24,321.63 | 68,403.51 | 22,000.00 | 7,000.00 (K95-108) | 22,081.885; 22,081.89 | 0.01 |
| P2 | 2025 | 22,081.885; 22,081.89 | 12,475.00 | 0.00 | none | 34,556.885; 34,556.89 | none |
| P2 | 2026 | 34,556.885; 34,556.89 | 58,975.00 | 20,000.00 | none | 73,531.885; 73,531.89 | none |
| P2 | 2027 | 73,531.885; 73,531.89 | 17,465.035; 17,465.04 | 0.00 | none | 90,996.92 | -0.01 |

## Not allocated to partners

| Period | Note |
|---|---|
| 2023 | F5: Gifts received of 42,500.51 are held in equity and not allocated to partners: for the accountant |
| 2024 | F5: Gifts received of 67,500.51 are held in equity and not allocated to partners: for the accountant |
| 2025 | F5: Gifts received of 67,500.51 are held in equity and not allocated to partners: for the accountant |
| 2026 | F5: Gifts received of 67,500.51 are held in equity and not allocated to partners: for the accountant |
| 2027 | F5: Gifts received of 67,500.51 are held in equity and not allocated to partners: for the accountant |
```

## 7. K92 run A: an opening position (3160 is not shared)

From `opening-expected.md` (profit 35,450.00 in 2024 and 49,450.00 in 2025; position lines 300 and 301; partners P1 1/2 and P2 1/2 from 2024-03-01, open; no drawings; gift K92-005 25,000.00; O24-1 3160 Dr 122,000.00, not cleared).

- 2024: 17,725.00 each; 2025: 24,725.00 each; no rounding line. P1 and P2: 0.00 + 17,725.00 = 17,725.00; 17,725.00 + 24,725.00 = 42,450.00.
- Not allocated, each period, in this order: F5 `Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant`; F6 `Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant`.
- Summary: `Partners: P1, P2. Periods: 2. Rounding lines: 0 in profit shares, 0 in current accounts.`

Expected markdown (whole file):

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Partner allocation and current accounts

Client: K92

## Partnership agreement as supplied

| Partner | Share | From | To | Supplied by | Date |
|---|---|---|---|---|---|
| P1 | 1/2 | 2024-03-01 | open | synthetic | 2026-11-05 |
| P2 | 1/2 | 2024-03-01 | open | synthetic | 2026-11-05 |

## Profit shares

| Period | Start | End | Profit | Shares in force | P1 | P2 | Printed parts sum | Rounding difference |
|---|---|---|---|---|---|---|---|---|
| 2024 | 2024-03-01 | 2024-12-31 | 35,450.00 | P1 1/2, P2 1/2 | 17,725.00 | 17,725.00 | 35,450.00 | none |
| 2025 | 2025-01-01 | 2025-12-31 | 49,450.00 | P1 1/2, P2 1/2 | 24,725.00 | 24,725.00 | 49,450.00 | none |

## Current accounts

| Partner | Period | Opening | Share | Drawings | Of which family support | Closing | Rounding difference |
|---|---|---|---|---|---|---|---|
| P1 | 2024 | 0.00 | 17,725.00 | 0.00 | none | 17,725.00 | none |
| P1 | 2025 | 17,725.00 | 24,725.00 | 0.00 | none | 42,450.00 | none |
| P2 | 2024 | 0.00 | 17,725.00 | 0.00 | none | 17,725.00 | none |
| P2 | 2025 | 17,725.00 | 24,725.00 | 0.00 | none | 42,450.00 | none |

## Not allocated to partners

| Period | Note |
|---|---|
| 2024 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |
| 2024 | F6: Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant |
| 2025 | F5: Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant |
| 2025 | F6: Opening balance not yet attributed: deficit of 122,000.00 (the debts exceed the cash), for the accountant |

Rounding differences are display only and not posted: the ledger keeps exact values, and no kobo is moved to any partner.
```

## 8. Rule cases on single figures (exact display, rule 10; rounding, rules 4, 5 and 7)

| Exact value | Shown as | Printed |
|---|---|---|
| 7485015/1000 | 7,485.015 | 7,485.02 |
| -14321625/1000 | -14,321.625 | -14,321.63 |
| 24950 / 3 | 8,316 2/3 | 8,316.67 |
| 2/3 | 2/3 | 0.67 |
| -2/3 | -2/3 | -0.67 |
| -24950 / 3 | -8,316 2/3 | -8,316.67 |
| 1/1000000 | 0.000001 | 0.00 |
| 1/10000000 | 1/10000000 | 0.00 |
| 6928.63 | 6,928.63 | 6,928.63 |
| 1234567.5 | 1,234,567.50 | 1,234,567.50 |

Profit-share line for a loss of -0.05 at 3/10 and 7/10: -0.015 and -0.035, printed -0.02 and -0.04, parts -0.06, line -0.05 - (-0.06) = 0.01. The same loss at 1/2, 1/2: -0.025 each, printed -0.03, parts -0.06, line 0.01. Profit 0 at any shares: parts 0.00, no line.

## 9. Choices set here, for Anthony's ruling

1. A new script `books_partners.py` with its own files `partners-report.md` and `partners-report.json`, run like `books_report.py`; `books_report.py` is not changed.
2. A partner not in force in a period is still listed in that period (share `not in force`, null in JSON), so the roll-forward shows every partner every period.
3. The current-account rounding line (rule 7), printed per row, display only.
4. Family support shown as its own column (rule 8): `family_support` rows and F2 excesses.
5. F5 and F6 printed word for word as "Not allocated to partners".
6. Exact display: a decimal up to six places, else a mixed number of naira (rule 10); format `<exact>; <printed>`.
7. Shares printed in lowest terms (`str(Fraction)`), so a supplied `2/4` prints `1/2`.
8. The brief's "2027 at 70/30" is read as P1 3/10 and P2 7/10, as the K95 profile and `books-expected.md` section 16 give it.
9. A positive rounding difference is printed `0.01` with no plus sign (`money.naira`), as B3 prints it.
