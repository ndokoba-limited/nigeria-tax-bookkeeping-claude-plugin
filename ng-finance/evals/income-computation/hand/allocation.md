# Hand-calculated allocation to partners: synthetic inputs K99, K98, K97

Calculated by hand by Claude on 2026-10-23, before D4 exists. No script was run. Synthetic data only. Builds on `hand/basis-periods.md` (adjusted profit per basis period), `hand/disposals-and-part-use.md` (partnership allowances and charges per YA). CRA and tax are D5, not here.

## Rules applied

- Profit share = adjusted profit of the basis period x the partner's share (OL-001).
- Allowances and the balancing charge are allocated by the agreed share (OL-128, assumed with `--assume OL-128=agreed-share`; OPEN row, for the accountant to confirm). Partnership treated as one deemed person (OL-119).
- Assessable profit from the partnership = profit share + charge share (balancing charge added first, OL-122).
- Cap = 66⅔% of the partner's partnership assessable profit (OL-125; fraction read from its Figure cell). Cap base = partnership assessable profit only (approved reading). The cap also applies to a balancing allowance (reading, para 27(2), (7)).
- Allowances due = share of the YA's allowances (initial, annual, balancing allowance) + unabsorbed brought forward (OL-123).
- A = cap on partnership profit; B = cap on (partnership profit + other income). due <= A: no cap issue. A < due <= B: stop S26. due > B: cap binds: stop S13 unless `--assume OL-127=carry-forward` (deduct A, carry the excess forward). Exempt (agro-allied or manufacturing, OL-126): no cap.
- Deduction limited to the remainder of assessable income from all sources (partnership + other income); any part not deducted is carried forward (OL-123).
- Total income (s.36(1)) = profit share + charge share + other income - allowances deducted.
- Exact fractions; amounts with recurring decimals are shown as exact fractions.

## K99 (P1 1/2, P2 1/2; no other income; P1 and P2 identical)

| YA | Profit share | Allowance share | Charge share | Assessable profit | Cap (A = B) | Due | Deducted | Carried forward | Total income |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 18,500,000 / 2 = 9,250,000 | 1,577,500 / 2 = 788,750 | 0 | 9,250,000 | 18,500,000/3 = 6,166,666.666... | 788,750 | 788,750 | 0 | **8,461,250** |
| 2024 | 26,400,000 / 2 = 13,200,000 | 540,000 / 2 = 270,000 | 0 | 13,200,000 | 8,800,000 | 270,000 | 270,000 | 0 | **12,930,000** |
| 2025 | 31,750,000 / 2 = 15,875,000 | 380,000 / 2 = 190,000 | 220,000 / 2 = 110,000 | 15,985,000 | 31,970,000/3 = 10,656,666.666... | 190,000 | 190,000 | 0 | 15,875,000 + 110,000 - 190,000 = **15,795,000** |

## K98 (P1 3/5, no other income; P2 2/5, other income 1,200,000 / 1,350,000 / 1,425,000.75)

P1:

| YA | Profit share | Allowance share | Charge share | Assessable profit | Cap (A = B) | Due | Deducted | Total income |
|---|---|---|---|---|---|---|---|---|
| 2023 | 12,300,000 x 3/5 = 7,380,000 | 1,637,500 x 3/5 = 982,500 | 0 | 7,380,000 | 4,920,000 | 982,500 | 982,500 | **6,397,500** |
| 2024 | 28,750,000 x 3/5 = 17,250,000 | 562,500 x 3/5 = 337,500 | 0 | 17,250,000 | 11,500,000 | 337,500 | 337,500 | **16,912,500** |
| 2025 | 33,100,000 x 3/5 = 19,860,000 | 582,500 x 3/5 = 349,500 | 0 | 19,860,000 | 13,240,000 | 349,500 | 349,500 | **19,510,500** |

P2:

| YA | Profit share | Allowance share | Other income | Assessable profit | A | B | Due | Deducted | Total income |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 12,300,000 x 2/5 = 4,920,000 | 1,637,500 x 2/5 = 655,000 | 1,200,000 | 4,920,000 | 3,280,000 | 6,120,000 x 2/3 = 4,080,000 | 655,000 | 655,000 | 4,920,000 + 1,200,000 - 655,000 = **5,465,000** |
| 2024 | 28,750,000 x 2/5 = 11,500,000 | 562,500 x 2/5 = 225,000 | 1,350,000 | 11,500,000 | 23,000,000/3 = 7,666,666.666... | 12,850,000 x 2/3 = 25,700,000/3 = 8,566,666.666... | 225,000 | 225,000 | 11,500,000 + 1,350,000 - 225,000 = **12,625,000** |
| 2025 | 33,100,000 x 2/5 = 13,240,000 | 582,500 x 2/5 = 233,000 | 1,425,000.75 | 13,240,000 | 26,480,000/3 = 8,826,666.666... | 14,665,000.75 x 2/3 = 9,776,667.1666... | 233,000 | 233,000 | 13,240,000 + 1,425,000.75 - 233,000 = **14,432,000.75** |

No carry-forward in K98. No S26: every due is far below A.

## K97 (P1, P2, P3 each 1/3; no other income; all three identical)

| YA | Profit share (exact) | Allowance share | Charge share | Assessable profit | Cap | Due | Deducted | Total income (exact) |
|---|---|---|---|---|---|---|---|---|
| 2023 | 24,000,000.01 / 3 = 2,400,000,001/300 = 8,000,000.00333... | 1,477,500 / 3 = 492,500 | 0 | 2,400,000,001/300 | 2,400,000,001/450 = 5,333,333.3355... | 492,500 | 492,500 | 2,400,000,001/300 - 492,500 = 2,252,250,001/300 = **7,507,500 + 1/300** (7,507,500.00333...) |
| 2024 | 36,000,000.02 / 3 = 1,800,000,001/150 = 12,000,000.00666... | 502,500 / 3 = 167,500 | 0 | 1,800,000,001/150 | 1,800,000,001/225 = 8,000,000.00444... | 167,500 | 167,500 | 1,800,000,001/150 - 167,500 = 1,774,875,001/150 = **11,832,500 + 1/150** (11,832,500.00666...) |
| 2025 | 45,000,000.01 / 3 = 4,500,000,001/300 = 15,000,000.00333... | 342,500 / 3 = 114,166.666... | 320,000 / 3 = 106,666.666... | (4,500,000,001 + 32,000,000)/300 = 4,532,000,001/300 | 4,532,000,001/450 = 10,071,111.113... | 114,166.666... | 114,166.666... | 4,500,000,001/300 + 32,000,000/300 - 34,250,000/300 = 4,497,750,001/300 = **14,992,500 + 1/300** (14,992,500.00333...) |

Check of the YA 2025 line: charge share - allowance share = (320,000 - 342,500)/3 = -7,500, so total income = 15,000,000.00333... - 7,500 = 14,992,500.00333....

## Extra cases (one partner, share "1", unless stated; allowances and profits given directly to the allocation step)

Cap at, under and over (partnership profit 3,000,000, no other income, not exempt; cap A = B = 2,000,000):

| Allowances due | Result | Deducted | Carried forward | Total income |
|---|---|---|---|---|
| 1,999,999 | runs | 1,999,999 | 0 | 1,000,001 |
| 2,000,000 | runs (at the cap: "shall not exceed") | 2,000,000 | 0 | 1,000,000 |
| 2,000,001 | stop S13 (OL-127) | | | |
| 2,000,001 with `--assume OL-127=carry-forward` | runs | 2,000,000 | 1 (to the next YA, OL-123) | 1,000,000 |

Exempt partner (agro-allied or manufacturing true, OL-126), two years:

| YA | Profit | Allowances this YA | Brought forward | Due | Remainder of assessable income | Deducted | Carried forward | Total income |
|---|---|---|---|---|---|---|---|---|
| 1 | 1,000,000 | 1,500,000 | 0 | 1,500,000 | 1,000,000 | 1,000,000 | 500,000 (OL-123) | 0 |
| 2 | 3,000,000 | 100,000 | 500,000 | 600,000 | 3,000,000 | 600,000 | 0 | 2,400,000 |
No OL-127 involved (the cap does not apply to an exempt partner).

S26 band (partnership profit 3,000,000, other income 600,000; A = 2,000,000, B = 3,600,000 x 2/3 = 2,400,000):

| Allowances due | Result |
|---|---|
| 2,000,000 | runs: deducted 2,000,000, total income 3,000,000 + 600,000 - 2,000,000 = 1,600,000 |
| 2,000,001 | stop S26 (cap-base reading) |
| 2,400,000 | stop S26 |
| 2,400,001 | stop S13 (cap binds on either reading) |
| 2,400,001 with `--assume OL-127=carry-forward` | runs: deducted A = 2,000,000, carried forward 400,001, total income 1,600,000 |
| 2,200,000 with `--assume OL-127=carry-forward` | stop S26 (the band check comes first) |

OL-128: K99 run without `--assume OL-128=agreed-share` stops S12 (it has allowances and a charge to allocate). A partnership with no assets and no charge runs without it.

Cross-check against Anthony's arithmetic (2026-10-23), before CRA: K99 P1 YA 2023 profit 9,250,000, allowances 788,750, total income 8,461,250; YA 2024 13,200,000, 270,000, 12,930,000; YA 2025 15,875,000, allowances 190,000, charge 110,000, total income 15,795,000; K98 P2 YA 2023 profit 4,920,000, allowances 655,000, other income 1,200,000, total income 5,465,000; K97 any partner YA 2023 profit 24,000,000.01/3 exact, allowances 492,500, total income 7,507,500 + 1/300. All agree.
