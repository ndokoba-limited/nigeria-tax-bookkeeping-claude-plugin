# Hand calculation: an exact half kobo in the report output (for D8b)

Calculated by hand by Claude on 2026-10-23, after the D8b mutation check found that no D8b output value is an exact half kobo (halves rounded down survived). No script was run on this input before this file was saved. Synthetic data only. Rules as in `hand/full-computation.md` and `hand/report-expected.md`.

Input: K99 with accounting period 1 adjusted profit 18,500,000.01 instead of 18,500,000 (everything else unchanged). Run with `--assume OL-128=agreed-share`. Only YA 2023 changes.

## P1 and P2 (share 1/2 each), YA 2023

| Line | Exact | Shown (half up) | Halves down would show |
|---|---|---|---|
| Profit share | 18,500,000.01 / 2 = 9,250,000.005 = 1,850,000,001/200 | 9,250,000.01 | 9,250,000.00 |
| Allowance share | 1,577,500 / 2 = 788,750 | 788,750.00 | 788,750.00 |
| Total income | 9,250,000.005 - 788,750 = 8,461,250.005 = 1,692,250,001/200 | 8,461,250.01 | 8,461,250.00 |
| Chargeable income | 0.8 x 8,461,250.005 - 200,000 = 6,569,000.004 | 6,569,000.00 | 6,569,000.00 |
| Tax payable | 560,000 + 0.24 x 3,369,000.004 = 1,368,560.00096 | 1,368,560.00 | 1,368,560.00 |

## Reconciliation, YA 2023

| Line | Rounded partner lines | Sum | Rounded total | Difference (half up) | Difference if halves went down |
|---|---|---|---|---|---|
| profit_share | 9,250,000.01 x 2 | 18,500,000.02 | 18,500,000.01 | **-0.01** | +0.01 (sum 18,500,000.00) |
| total_income | 8,461,250.01 x 2 | 16,922,500.02 | 16,922,500.01 | **-0.01** | +0.01 (sum 16,922,500.00) |

Tax payable: 1,368,560.00 x 2 = 2,737,120.00 against the total 2,737,120.00192 shown 2,737,120.00: no difference. Charge share 0. YA 2024 and 2025 are as in `hand/full-computation.md` (no differences).
