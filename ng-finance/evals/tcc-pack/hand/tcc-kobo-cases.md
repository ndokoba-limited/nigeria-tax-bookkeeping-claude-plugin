# Hand calculation: two kobo-rule cases for the tcc pack (added during E2)

Calculated by hand by Claude on 2026-10-23, after the E2 mutation check showed that no fixture payable rounds up (every exact payable is less than half a kobo above a kobo) and that the report's text field always equals the rounded exact value. No script has run on these inputs. Synthetic data only. Rules as in `hand/tcc-expected.md`.

Both cases start from `inputs/K99-income-report.json` and `inputs/K99-tcc.json` unchanged, except for the one report field named. Only K99 P1 YA 2023 changes; every other line is as in `hand/tcc-expected.md`.

Paths below are 1-based labels, as in the stop refs: `computation[1].years[1]` means P1, YA 2023, which is `computation[0]["years"][0]` in the zero-based JSON arrays.

## Case 1: an exact payable of half a kobo rounds up

Change: report `computation[1].years[1].tax_payable.exact` set to "1368560005/1000" (1,368,560.005). Text unchanged.

| Line | Value |
|---|---|
| Exact tax payable | 1,368,560.005 |
| Tax payable (half up to the kobo) | **1,368,560.01** (truncation or halves down would give 1,368,560.00) |
| Paid (P1 YA 2023, unchanged) | 1,368,560.00 |
| Outstanding | 1,368,560.01 - 1,368,560.00 = **0.01** (truncation would give nil) |
| Overpaid | nil |

## Case 2: the text field is never read

Change: report `computation[1].years[1].tax_payable.text` set to "0.00". Exact unchanged ("1368560").

| Line | Value |
|---|---|
| Tax payable (from exact) | **1,368,560.00** (reading the text would give 0.00) |
| Paid | 1,368,560.00 |
| Outstanding | **nil** |
| Overpaid | **nil** (reading the text would give an overpayment of 1,368,560.00) |
