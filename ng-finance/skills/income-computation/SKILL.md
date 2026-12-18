---
name: income-computation
description: Use when computing a client's income and tax for a year and regime.
user-invocable: false
---

# income-computation

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 5d). Tested on synthetic inputs only.

## What it does

It computes each partner's income and personal income tax for a partnership under the old law (PITA), for years of assessment 2023, 2024 and 2025. For each partner and year it works out:

- the basis period (PITA s.24, new trade);
- the profit share, the share of capital allowances and balancing charges, and the 66⅔% cap;
- total income, the consolidated relief allowance (CRA), chargeable income and tax by band;
- minimum tax, used only as a check.

It prints one report in markdown or JSON. Every figure is kept exact and rounded half up to the kobo only when printed.

## What it does not do

- Companies, sole traders and individuals: not covered (stop S19).
- YA 2026 and the 2026 law: not built (stop S1). Years before 2023: stop S2.
- A business that started before 1 January 2023: not built (stops S23 or S18).
- Losses, cessation, partner changes, life insurance premiums and reliefs such as pension or NHF: the run stops and says so.
- It never guesses. If an input or a rule is missing, the run stops with a code, a reason and the row or input concerned. No tax figure is printed for a run that stops.
- It does not decide anything for the accountant. Assumptions and open rows are printed for the accountant to confirm.

## Data rule

Use synthetic inputs, or inputs the accountant or owner has supplied for the client. Client files stay in the client's own folder. Never copy client inputs or reports into this plugin, and never send them to a worker.

## The input file

One JSON file. Top level: `client_code` (text), `client_name` (text, optional) and `inputs`.

Every input value is an item with three keys, the provenance triple:

- `value`: the value itself;
- `supplied_by`: who gave it (for example "accountant" or "owner"); never empty;
- `date`: when it was given, as YYYY-MM-DD.

The report lists every item's path, supplier and date (not its value) under Provenance. Labels such as `period`, `code`, `id` and `description` are plain values, not items.

Formats:

- Amounts are JSON numbers in naira, not text. Kobo are allowed (`1425000.75`). No negative amounts.
- Dates are text `YYYY-MM-DD`.
- Shares are text: `"1"` or a fraction such as `"2/5"`.
- True or false values are JSON `true` or `false`.
- A key the script does not know stops the run (S5). Check spelling.

Keys in `inputs`:

| Key | Value |
|---|---|
| `entity` | `"partnership"` |
| `years_of_assessment` | a list of years, consecutive, starting with the commencement year, for example `[2023, 2024, 2025]` |
| `commencement_date` | the date the trade started, 2023-01-01 or later |
| `agro_allied_or_manufacturing` | `true` or `false`; `true` means the 66⅔% cap does not apply (OL-126) |
| `accounting_periods` | a list, one entry per accounting period from commencement: `period` (1, 2, 3, ...), `start`, `end`, `adjusted_profit` (the tax-adjusted profit, from the accountant) |
| `partners` | a list, one entry per partner: `code`, `share`, the declarations below |
| `assets` | a list (empty if none): `id`, `description`, `class_row`, `cost`, `date_incurred`, `date_first_used`, `business_use_share`, `connected_seller`, `disposal` |

Accounting periods: period 1 starts on the commencement date; each period starts the day after the one before ends; no period is longer than 12 months.

Each partner must carry these declarations:

- Other income: exactly one of `no_other_income` (value `true`) or `other_assessable_income` (an object keyed by year as text, one item per year of assessment, for example `{"2023": {item}, "2024": {item}}`). Both, neither, or a year missing stops the run (S21).
- `salary_and_interest_on_capital_nil`: must be `true`. This build does not handle salary or interest on capital paid to a partner (S22).
- `employment_income_at_or_below_minimum_wage`: `true` or `false`. `true` stops the run (S15), because the minimum-wage amount is an open row.

Assets:

- `class_row`: one of OL-104 to OL-115 in `references/tax/old-law-2023-2025.md`, the PITA Fifth Schedule classes: OL-104 building, OL-105 industrial building, OL-106 mining, OL-107 plant, OL-109 furniture and fittings, OL-110 motor vehicle, OL-112 plantation equipment, OL-113 housing estate, OL-114 ranching and plantation, OL-115 research and development. OL-108 and OL-111 are open rows and stop the run (S8).
- `cost`, `date_incurred`, `date_first_used`: an asset bought before trading started is treated as incurred on the commencement date.
- `business_use_share`: `"1"` for wholly business use, or a fraction such as `"4/5"`. Supplied by the accountant; never assumed.
- `connected_seller`: `true` or `false`. `true` stops the run (S10).
- `disposal`: an item with value `null` if the asset was not disposed of, or an object `{"disposal_date": {item}, "disposal_value": {item}}`.

Leave `basis_periods` out. The script works out the basis periods itself.

### Worked example (synthetic)

One year, two partners, one asset. This is a complete file and runs as it stands (with `--assume OL-128=agreed-share`, because the van gives allowances to share).

```json
{
  "client_code": "X01",
  "client_name": "Example partnership (synthetic)",
  "inputs": {
    "entity": {"value": "partnership", "supplied_by": "accountant", "date": "2026-10-23"},
    "years_of_assessment": {"value": [2023], "supplied_by": "accountant", "date": "2026-10-23"},
    "commencement_date": {"value": "2023-01-01", "supplied_by": "accountant", "date": "2026-10-23"},
    "agro_allied_or_manufacturing": {"value": false, "supplied_by": "accountant", "date": "2026-10-23"},
    "accounting_periods": [
      {"period": 1,
       "start": {"value": "2023-01-01", "supplied_by": "accountant", "date": "2026-10-23"},
       "end": {"value": "2023-12-31", "supplied_by": "accountant", "date": "2026-10-23"},
       "adjusted_profit": {"value": 9000000, "supplied_by": "accountant", "date": "2026-10-23"}}
    ],
    "partners": [
      {"code": "P1",
       "share": {"value": "1/2", "supplied_by": "owner", "date": "2026-10-23"},
       "no_other_income": {"value": true, "supplied_by": "owner", "date": "2026-10-23"},
       "salary_and_interest_on_capital_nil": {"value": true, "supplied_by": "owner", "date": "2026-10-23"},
       "employment_income_at_or_below_minimum_wage": {"value": false, "supplied_by": "owner", "date": "2026-10-23"}},
      {"code": "P2",
       "share": {"value": "1/2", "supplied_by": "owner", "date": "2026-10-23"},
       "other_assessable_income": {"2023": {"value": 500000, "supplied_by": "owner", "date": "2026-10-23"}},
       "salary_and_interest_on_capital_nil": {"value": true, "supplied_by": "owner", "date": "2026-10-23"},
       "employment_income_at_or_below_minimum_wage": {"value": false, "supplied_by": "owner", "date": "2026-10-23"}}
    ],
    "assets": [
      {"id": "A1", "description": "delivery van",
       "class_row": {"value": "OL-110", "supplied_by": "accountant", "date": "2026-10-23"},
       "cost": {"value": 4000000, "supplied_by": "accountant", "date": "2026-10-23"},
       "date_incurred": {"value": "2023-02-01", "supplied_by": "accountant", "date": "2026-10-23"},
       "date_first_used": {"value": "2023-02-10", "supplied_by": "accountant", "date": "2026-10-23"},
       "business_use_share": {"value": "1", "supplied_by": "accountant", "date": "2026-10-23"},
       "connected_seller": {"value": false, "supplied_by": "accountant", "date": "2026-10-23"},
       "disposal": {"value": null, "supplied_by": "accountant", "date": "2026-10-23"}}
    ]
  }
}
```

## How to run

The plain call, from the plugin folder:

`python scripts/income_report.py <input.json> --ref-dir <dir> [--assume OL-128=agreed-share] [--format md|json] [--as-of YYYY-MM-DD]`

- `<input.json>`: the client's input file.
- `--ref-dir`: the folder with the reference tables, `references/tax` in the plugin. Required.
- `--assume`: see the rule below. Give it once per row.
- `--format`: `md` (the default) or `json`.
- `--as-of`: a date printed in the report, for example the date the inputs were confirmed. Optional.

On Windows, put double quotes around every path, because plugin and client folders can contain spaces.

`${CLAUDE_PLUGIN_ROOT}` stands for the plugin folder. Claude Code writes the real folder into this text when it loads the skill; it is not set in the shell. If you type a command yourself, put the plugin folder path in its place.

Example on a synthetic fixture, from any folder:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/income_report.py" "${CLAUDE_PLUGIN_ROOT}/evals/income-computation/inputs/K99-partnership-equal.json" --ref-dir "${CLAUDE_PLUGIN_ROOT}/references/tax" --assume OL-128=agreed-share`

The same with a client file and JSON output:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/income_report.py" "D:\Clients\X01\X01-income.json" --ref-dir "${CLAUDE_PLUGIN_ROOT}/references/tax" --assume OL-128=agreed-share --format json --as-of 2026-10-23`

The report is printed to the screen. To keep it, save the printed text as a file in the client's folder.

Synthetic fixtures for practice, in `evals/income-computation/inputs/`: `K99-partnership-equal.json` (two equal partners), `K98-partnership-unequal.json` (3/5 and 2/5, one partner with other income) and `K97-partnership-thirds.json` (three equal partners, figures that round). All three need `--assume OL-128=agreed-share`. Their hand-calculated results are in `evals/income-computation/hand/full-computation.md`.

Do not add `-I` to the python call. `-I` stops Python from looking in the script's own folder, so `income_report.py` cannot load the scripts beside it (`money.py`, `basis_periods.py` and the rest) and fails with "No module named 'money'".

## The --assume rule

Only two assumptions are accepted. Anything else stops the run (S25).

| Assumption | Meaning | When it is needed |
|---|---|---|
| `OL-128=agreed-share` | Capital allowances and balancing charges are shared between partners in the agreed profit-sharing ratio. The law text does not say this (OL-128 is an open row). | Whenever the partnership has allowances or a balancing charge to share. Without it the run stops (S12). |
| `OL-127=carry-forward` | Allowances above the 66⅔% cap are carried forward to later years. The law text does not say this (OL-127 is an open row). | Only when the cap binds. Without it the run stops (S13). |

Each assumption is for the accountant to confirm. When one is used, the report prints it in the header, in the TCC notes and under "For the accountant". If it was given but not needed, the report says "supplied, not needed".

The S12 message itself names the flag. Even so, explain the assumption before running with it.

Every complete report also prints, under Notes, two fixed readings for the accountant: allowances are treated as claimed in every year (OL-121), and asset costs are capital expenditure with disposal values as supplied (OL-116, OL-103). These are not `--assume` options; nothing needs to be given for them.

Never add an assumption just to make a stop go away. Before using one, tell the user what it means (the table above) and that the accountant must confirm it.

## Exit codes

- `0`: complete; the report has every figure.
- `3`: INCOMPLETE; the run stopped. The report says why and gives no tax figures.
- `1`: usage or file error (bad arguments, missing or unreadable file, invalid JSON, a key repeated in the JSON, NaN or Infinity, bad `--as-of` date, missing reference folder). A message goes to the error stream; nothing is printed as a report.

## What the report contains

A complete report has, in order:

1. Header: client, entity, years, regime, how amounts are rounded, the sha256 of each reference file, assumptions, TCC notes and notes.
2. Basis periods: each year's basis period, the rule used (s.24(a), (b) or (c)) and the adjusted profit.
3. Capital allowances after part use: per asset and year, initial and annual allowances, balancing allowance or charge, and the residue.
4. Computation per partner, per year: basis period, profit share, balancing charge share, allowance share, allowances brought forward, due, cap, deducted and carried forward, other income, total income (PITA s.36(1)), CRA, chargeable income, each tax band, tax payable, and minimum tax (shown as a check; "not above tax payable, no stop"). Each line names its rows.
5. Partnership totals per year.
6. Reconciliation: each figure is rounded from its own exact value, so the rounded partner lines can differ from the rounded total by a kobo. The difference is shown, never adjusted. "No differences." when there are none.
7. Provenance: every input item's path, supplier and date.
8. For the accountant: assumptions applied and the open rows the figures rely on.

In JSON the same content is given with each amount as `{"text": "13,240,000.00", "exact": "13240000"}`; `exact` is the exact value as a fraction.

## What an INCOMPLETE report means

The run met something it cannot decide. The report shows:

- the stop code and the reason;
- the row or input concerned;
- the step it stopped at and the checks passed before it;
- "No tax figures are given.";
- the provenance table (only if the file structure check passed).

What to do next:

1. Find the code in the stop table below.
2. Fix the input, or get the missing fact or ruling from the accountant or owner.
3. Run again. The run stops at the first problem it finds, so a second run can stop on a different code.

Never type figures into a report by hand and never work around a stop.

## Stop table

| Code | Meaning | What to do |
|---|---|---|
| S1 | A year of assessment is 2026. The 2026 law is not built. | Remove 2026 from `years_of_assessment`. |
| S2 | A year of assessment is outside 2023 to 2025. | Use only 2023, 2024 and 2025. |
| S3 | A reference row the run needs is not VERIFIED or does not apply to the year. | Do not assume it. Ask the owner; the row must be checked and verified first. |
| S4 | A reference row's wording or figure has changed from what the scripts expect. | Do not run on it. Ask the owner to check the reference table against the law. |
| S5 | An input is missing, misspelt, of the wrong type or badly formed, or an unknown key is present. The message names it. | Correct that input (see "The input file"). |
| S6 | An adjusted profit is below zero (a loss). Loss relief is not built. | Take it to the accountant. |
| S7 | A cessation date is given. Cessation is not built. | Take it to the accountant. |
| S8 | An asset's class row is open (OL-108 or OL-111: no annual rate in the table). | Ask the accountant for the class and the rate ruling. |
| S9 | An asset's class row is not one of OL-104 to OL-115. | Use a class row from the asset list above. |
| S10 | An asset was bought from a connected seller. The initial allowance is then set by the tax authority (OL-097). | Take it to the accountant. |
| S11 | An asset's business-use share is missing or not a fraction from 0 to 1. | Get the share from the accountant and enter it. |
| S12 | There are allowances or charges to share between partners and `--assume OL-128=agreed-share` was not given. | Explain the assumption to the user; run with it only if they accept that the accountant must confirm it. |
| S13 | The 66⅔% cap binds for a partner and year (OL-125), and carrying the excess forward is not in the law text. | Explain `--assume OL-127=carry-forward`; use it only on the same terms. |
| S14 | Minimum tax (1% of total income, OL-018) would be above the band tax for a partner and year. The base for minimum tax is not settled. | Take it to the accountant. |
| S15 | A partner is flagged as earning at or below the minimum wage. The minimum-wage amount is an open row (OL-021). | Take it to the accountant. |
| S16 | A life insurance premium is given. Not built. | Take it to the accountant. |
| S17 | Partner changes are given. Not built. | Take it to the accountant. |
| S18 | The basis periods do not work: years not consecutive from the commencement year, a period over 12 months, a gap or overlap between periods, or a commencement before 2023. | Correct the years or the periods; for a start before 2023, take it to the accountant. |
| S19 | The entity is not a partnership. | Not covered by this skill. |
| S20 | The partner shares do not add up to exactly 1. | Correct the shares. |
| S21 | A partner's other-income declaration is missing, doubled or incomplete. | Give either `no_other_income` or `other_assessable_income` for every year. |
| S22 | A partner's salary and interest on capital is not declared nil. | Take it to the accountant. |
| S23 | The trade started before 1 January 2023. | Take it to the accountant. Not built. |
| S24 | A relief amount (pension, NHF, NHIS, life assurance, gratuities, other exempt deductions) is given. Not built. | Take it to the accountant. |
| S25 | An `--assume` other than the two allowed was given. | Remove it. |
| S26 | A partner has other income, and the allowances due fall between the two readings of the cap base (partnership profit only, or with other income). | Take it to the accountant for a ruling on the cap base. |
| S27 | A disposed asset had part business use. How the share applies to the balancing adjustment is not ruled. | Take it to the accountant. |

## Open rows relied on

- OL-128 (allocation by agreed share): used only with `--assume OL-128=agreed-share`.
- OL-127 (carry-forward above the cap): used only with `--assume OL-127=carry-forward`.

The report lists under "For the accountant" every open row a complete run relied on, with its status and rule. Readings the build uses and the accountant still has to confirm are in the project's open questions: the cap base, gross income for CRA taken as total income, the s.24(c) reading of year 3, no time proration of allowances in a short first period, and the cap applying to a balancing allowance.

## Tests

Synthetic inputs only:

- `python "${CLAUDE_PLUGIN_ROOT}/evals/income-computation/test_money.py"`
- `python "${CLAUDE_PLUGIN_ROOT}/evals/income-computation/test_basis_and_allowances.py"`
- `python "${CLAUDE_PLUGIN_ROOT}/evals/income-computation/test_computation.py"`
- `python "${CLAUDE_PLUGIN_ROOT}/evals/income-computation/test_stops_and_output.py"`
