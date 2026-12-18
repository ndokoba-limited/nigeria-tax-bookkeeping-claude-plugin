# Hand-calculated disposals and part business use: synthetic inputs K99, K98, K97

Calculated by hand by Claude on 2026-10-23, before D3 exists. No script was run. Synthetic data only. Builds on `hand/capital-allowances.md` (wholly-business initial and annual allowances, residues) and `hand/basis-periods.md` (timing).

## Rules applied

- Part business use (OL-117): every initial and annual allowance is multiplied by the asset's business_use_share.
- Balancing allowance (OL-102) = residue at disposal minus disposal value, if positive. Balancing charge (OL-102) = disposal value minus residue, if positive, capped at the total allowances made on the asset (initial plus annual made). The item falls in the YA whose basis period contains the disposal date.
- Disposal value (OL-103) is the net proceeds or open-market value as supplied.
- A disposed asset with business_use_share below 1 stops (S27): not reached in these files, because A1 (the only disposed asset) is used wholly for the business.
- Assumptions printed with the output: allowances are treated as claimed in every year (OL-121); costs are capital expenditure not deducted under s.20 (OL-116).

## Part use per file (A2 motor vehicle; A1 and A3 have business_use_share 1)

| File | A2 share | A2 initial (YA 2023) | A2 annual (each year) |
|---|---|---|---|
| K99 | 3/4 | 750,000 x 3/4 = 562,500 | 450,000 x 3/4 = 337,500 |
| K98 | 4/5 | 750,000 x 4/5 = 600,000 | 450,000 x 4/5 = 360,000 |
| K97 | 2/3 | 750,000 x 2/3 = 500,000 | 450,000 x 2/3 = 300,000 |

## Disposal of A1 plant (OL-102) in YA 2025, every file

Residue at disposal 1,280,000 (cost 2,000,000 - initial 400,000 - annual 160,000 - annual 160,000). Allowances made on A1 = 400,000 + 160,000 + 160,000 = 720,000 (the charge cap).

| File | Disposal date | Disposal value | Residue | Result |
|---|---|---|---|---|
| K99 | 2025-09-30 | 1,500,000 | 1,280,000 | balancing charge 1,500,000 - 1,280,000 = **220,000** (under the 720,000 cap) |
| K98 | 2025-08-31 | 1,100,000 | 1,280,000 | balancing allowance 1,280,000 - 1,100,000 = **180,000** |
| K97 | 2025-06-30 | 1,600,000 | 1,280,000 | balancing charge 1,600,000 - 1,280,000 = **320,000** (under the 720,000 cap) |

## Partnership allowances and charges per YA

Allowances after part use, before the balancing item:

| File | YA 2023 | YA 2024 | YA 2025 |
|---|---|---|---|
| K99 | 560,000 + 900,000 + 117,500 = **1,577,500** | 160,000 + 337,500 + 42,500 = **540,000** | 0 + 337,500 + 42,500 = **380,000** |
| K98 | 560,000 + 960,000 + 117,500 = **1,637,500** | 160,000 + 360,000 + 42,500 = **562,500** | 0 + 360,000 + 42,500 = **402,500** |
| K97 | 560,000 + 800,000 + 117,500 = **1,477,500** | 160,000 + 300,000 + 42,500 = **502,500** | 0 + 300,000 + 42,500 = **342,500** |

(A1 = 400,000 + 160,000 = 560,000 in YA 2023, 160,000 in YA 2024, 0 in YA 2025; A3 = 75,000 + 42,500 = 117,500 in YA 2023, then 42,500.)

Totals for D4 (allowances include any balancing allowance; charges shown separately):

| File | YA | Allowances | Charges |
|---|---|---|---|
| K99 | 2023 | 1,577,500 | 0 |
| K99 | 2024 | 540,000 | 0 |
| K99 | 2025 | 380,000 | 220,000 |
| K98 | 2023 | 1,637,500 | 0 |
| K98 | 2024 | 562,500 | 0 |
| K98 | 2025 | 402,500 + 180,000 = 582,500 | 0 |
| K97 | 2023 | 1,477,500 | 0 |
| K97 | 2024 | 502,500 | 0 |
| K97 | 2025 | 342,500 | 320,000 |

## Extra cases (one plant asset, OL-107, cost 2,000,000, first used in YA 2023, disposed of in YA 2025, business_use_share 1; residue 1,280,000, allowances made 720,000)

| Case | Disposal value | Balancing allowance | Balancing charge |
|---|---|---|---|
| Value above cost, charge exactly at the cap | 2,000,000 | 0 | 2,000,000 - 1,280,000 = 720,000 (= cap) |
| Value above the cap point by ₦1 (over) | 2,000,001 | 0 | 720,001, capped at **720,000** |
| Value under the cap point by ₦1 | 1,999,999 | 0 | **719,999** |
| Value well above cost | 2,500,000 | 0 | 1,220,000, capped at **720,000** |
| Value equal to the residue | 1,280,000 | **0** | **0** |
| Value zero | 0 | **1,280,000** | 0 |

Part-use asset with no disposal: K99 A2 above (initial 562,500 in YA 2023, annual 337,500 in each of YA 2023, 2024, 2025; no balancing item).

Cross-check against the advisory chat's arithmetic (2026-10-23): disposals K99 charge 220,000 (YA 2025), K98 balancing allowance 180,000, K97 charge 320,000; partnership allowances per YA after part use, before the balancing item: K99 1,577,500 / 540,000 / 380,000; K98 1,637,500 / 562,500 / 402,500; K97 1,477,500 / 502,500 / 342,500. All agree.
