# Hand calculation: minimum-tax equality case, one-kobo case, and a half-kobo rounding case (for D8a)

Calculated by hand by Claude on 2026-10-23, before D8a. No script was run. Synthetic data only. Rules as in `hand/cra-and-bands.md` and `hand/full-computation.md`.

## Minimum tax equal to band tax, and one kobo above it

Input: K99's commencement and accounting periods, no assets, two partners P1 share 1/23 and P2 share 22/23, both with no other income, adjusted profit X in every accounting period. Nothing to allocate, so no OL-128 assumption is needed.

For P1 in each YA:
- Total income TI = X/23 (no allowances, no other income).
- 1% of TI = X/2,300, below 200,000, so CRA = 200,000 + 20% x TI = 200,000 + X/115.
- Chargeable C = TI - CRA = X/23 - X/115 - 200,000 = 4X/115 - 200,000.
- For the X used below, C is about 43,478, inside the first band (up to 300,000), so band tax = 7% x C = 7X/2,875 - 14,000.
- Minimum tax - band tax = X/2,300 - 7X/2,875 + 14,000 = 14,000 - X x (7/2,875 - 1/2,300) = 14,000 - X x (28/11,500 - 5/11,500) = 14,000 - 23X/11,500 = **14,000 - X/500**.

| X (adjusted profit) | P1 total income | P1 chargeable | P1 band tax | P1 minimum tax | Minimum - band | Result |
|---|---|---|---|---|---|---|
| 7,000,000 | 7,000,000/23 = 304,347.826... | 1,000,000/23 = 43,478.26... | 70,000/23 = 3,043.478... | 70,000/23 = 3,043.478... | **0** | equal: not above, **no stop** |
| 6,999,995 | 6,999,995/23 = 304,347.608... | 999,996/23 = 43,478.08... | 69,999.72/23 = 3,043.466... | 69,999.95/23 = 3,043.476... | 14,000 - 13,999.99 = **0.01** | one kobo above: **S14** (OL-018), partner P1, YA 2023 |

Exact working for X = 6,999,995: C = 4 x 6,999,995/115 - 200,000 = 27,999,980/115 - 23,000,000/115 = 4,999,980/115 = 999,996/23; band tax = 0.07 x 999,996/23 = 69,999.72/23; minimum tax = 6,999,995/2,300 = 69,999.95/23; difference = 0.23/23 = 0.01.

P2 (22/23) in both cases: TI = 22X/23, about 6,695,652; band tax about 1,029,565 is far above 1% of TI (about 66,957): no stop at P2. In the second case the run stops at P1 in YA 2023, the first partner-year checked.

## Half-kobo rounding case

Band tax on chargeable income 0.50 (first band, 7%): 0.07 x 0.50 = **0.035**, exactly half a kobo above 0.03. Rounded half up (away from zero): **0.04**. A rule that rounds halves down would print 0.03; truncation would print 0.03.

## Values from the fixtures that really round (for the kobo-text assertions)

| Value | Exact | Kobo text | Truncated would be |
|---|---|---|---|
| K97 profit share YA 2024 | 1,800,000,001/150 = 12,000,000.00666... | 12,000,000.01 | 12,000,000.00 |
| K97 total income YA 2024 | 1,774,875,001/150 = 11,832,500.00666... | 11,832,500.01 | 11,832,500.00 |
| K97 chargeable YA 2024 | 9,266,000 + 2/375 = 9,266,000.00533... | 9,266,000.01 | 9,266,000.00 |
| K97 cap YA 2023 | 2,400,000,001/450 = 5,333,333.3355... | 5,333,333.34 | 5,333,333.33 |
| K97 allowance share YA 2025 | 342,500/3 = 114,166.666... | 114,166.67 | 114,166.66 |
| K97 charge share YA 2025 | 320,000/3 = 106,666.666... | 106,666.67 | 106,666.66 |
| K98 P2 cap A YA 2025 | 26,480,000/3 = 8,826,666.666... | 8,826,666.67 | 8,826,666.66 |
| K98 P2 cap B YA 2025 | 29,330,001.50/3 = 9,776,667.1666... | 9,776,667.17 | 9,776,667.16 |
| K98 P2 minimum tax YA 2025 | 144,320.0075 | 144,320.01 | 144,320.00 |
| K98 P2 tax payable YA 2025 | 2,514,944.144 | 2,514,944.14 | 2,514,944.14 |
