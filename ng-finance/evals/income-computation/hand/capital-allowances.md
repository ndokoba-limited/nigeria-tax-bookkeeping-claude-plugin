# Hand-calculated initial and annual allowances: synthetic inputs K99, K98, K97

Calculated by hand by Claude on 2026-10-23, before D2 exists. No script was run. Synthetic data only. Wholly-business figures, before part business use (OL-117), disposal values and balancing adjustments (D3). Timing from `hand/basis-periods.md`.

## Rates (read from the reference rows; PITA Fifth Schedule Tables I and II)

| Class | Row | Figure cell | Initial rate | Annual rate |
|---|---|---|---|---|
| Plant (excluding furniture and fittings) | OL-107 | 20%; 10% | 20% | 10% |
| Furniture and fittings | OL-109 | 15%; 10% | 15% | 10% |
| Motor vehicle | OL-110 | 25%; 20% | 25% | 20% |

## Rules applied

- Initial allowance (OL-096): rate x cost, once, in the YA whose basis period contains the first use. All nine assets are first used in the YA 2023 basis period.
- Annual allowance (OL-098): annual rate x (cost - initial allowance), the same amount each year, in every YA where the asset is owned and in use at the end of the basis period (OL-100), including the first year.
- Pre-trading expenditure (OL-094): A3 in every file was bought before the commencement date and is deemed incurred on the commencement date.
- ₦10 retention (OL-099): a YA's annual amount is reduced only if it would take the written-down value below ₦10. Not reached in any of these years (the smallest year-end residue below is ₦297,500).
- Residue at each year end (OL-101) = cost - initial allowance - annual allowances made to that date.
- A1 plant is disposed of inside the YA 2025 basis period in every file, so no annual allowance for YA 2025 (OL-100); its residue before disposal is the YA 2024 year-end residue.

## Arithmetic (identical in K99, K98 and K97: same costs, same timing)

A1 plant, cost ₦2,000,000, OL-107:
- Initial allowance: 20% x 2,000,000 = **400,000** (YA 2023)
- Base for annual allowance: 2,000,000 - 400,000 = 1,600,000
- Annual allowance: 10% x 1,600,000 = **160,000** a year (YA 2023, YA 2024; none in YA 2025)
- Residue: YA 2023 end 2,000,000 - 400,000 - 160,000 = 1,440,000; YA 2024 end 1,440,000 - 160,000 = 1,280,000; before disposal in YA 2025: **1,280,000**

A2 motor vehicle, cost ₦3,000,000, OL-110:
- Initial allowance: 25% x 3,000,000 = **750,000** (YA 2023)
- Base: 3,000,000 - 750,000 = 2,250,000
- Annual allowance: 20% x 2,250,000 = **450,000** a year (YA 2023, YA 2024, YA 2025)
- Residue: YA 2023 end 3,000,000 - 750,000 - 450,000 = 1,800,000; YA 2024 end 1,350,000; YA 2025 end 900,000

A3 furniture and fittings, cost ₦500,000, OL-109:
- Initial allowance: 15% x 500,000 = **75,000** (YA 2023)
- Base: 500,000 - 75,000 = 425,000
- Annual allowance: 10% x 425,000 = **42,500** a year (YA 2023, YA 2024, YA 2025)
- Residue: YA 2023 end 500,000 - 75,000 - 42,500 = 382,500; YA 2024 end 340,000; YA 2025 end 297,500

## Per asset per year (all three files)

| File | Asset | YA 2023 initial | YA 2023 annual | YA 2024 annual | YA 2025 annual | Residue end 2023 | Residue end 2024 | Residue end 2025 (or before disposal) |
|---|---|---|---|---|---|---|---|---|
| K99 | A1 plant | 400,000 | 160,000 | 160,000 | 0 (disposed 2025-09-30) | 1,440,000 | 1,280,000 | 1,280,000 before disposal |
| K99 | A2 motor vehicle | 750,000 | 450,000 | 450,000 | 450,000 | 1,800,000 | 1,350,000 | 900,000 |
| K99 | A3 furniture | 75,000 | 42,500 | 42,500 | 42,500 | 382,500 | 340,000 | 297,500 |
| K98 | A1 plant | 400,000 | 160,000 | 160,000 | 0 (disposed 2025-08-31) | 1,440,000 | 1,280,000 | 1,280,000 before disposal |
| K98 | A2 motor vehicle | 750,000 | 450,000 | 450,000 | 450,000 | 1,800,000 | 1,350,000 | 900,000 |
| K98 | A3 furniture | 75,000 | 42,500 | 42,500 | 42,500 | 382,500 | 340,000 | 297,500 |
| K97 | A1 plant | 400,000 | 160,000 | 160,000 | 0 (disposed 2025-06-30) | 1,440,000 | 1,280,000 | 1,280,000 before disposal |
| K97 | A2 motor vehicle | 750,000 | 450,000 | 450,000 | 450,000 | 1,800,000 | 1,350,000 | 900,000 |
| K97 | A3 furniture | 75,000 | 42,500 | 42,500 | 42,500 | 382,500 | 340,000 | 297,500 |

Partnership totals per year, wholly business (same in all three files): YA 2023: 400,000 + 160,000 + 750,000 + 450,000 + 75,000 + 42,500 = **1,877,500**; YA 2024: 160,000 + 450,000 + 42,500 = **652,500**; YA 2025: 450,000 + 42,500 = **492,500** (before the A1 balancing adjustment and before part use).

Cross-check against Anthony's arithmetic (2026-10-23): A1 initial 400,000, annual 160,000; A2 initial 750,000, annual 450,000; A3 initial 75,000, annual 42,500; plant residue before disposal 1,280,000. All agree.

Short first period: K98's first basis period is six months (1 July to 31 December 2023); the YA 2023 annual allowances above are the full amounts, with no time proration (see `hand-calculation-notes.md`; accountant question).
