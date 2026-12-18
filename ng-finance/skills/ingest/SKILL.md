---
name: ingest
description: Use when loading a client's bank or wallet statements into the ng-finance workflow.
argument-hint: "<client> <statement file or folder>"
---

# ingest

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 4 part 1). Tested locally on real exports for Moniepoint, GTBank, Stanbic IBTC and Access Bank; results match the earlier reconciliation exactly.

## Data rule

Statements are client data. Run these scripts locally on the client's own folder. Never copy statements, parsed rows or check outputs into this plugin, and never send them to a worker. Workers only ever see pseudonymised exception rows (`docs/pseudonymisation-spec.md` at the repo root).

## Steps

1. Put the client's exports in their own folder, one subfolder per bank (for example `<client folder>/raw/moniepoint/`).
2. Run:
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/load_statement.py" --bank <moniepoint|gtb|stanbic|access> --dir "<raw folder>" --out "<client folder>/reconciled/<name>.json"` The `--out` folder must exist first: `load_statement.py` does not make it, and ends in an error if it is missing. Make `<client folder>/reconciled/` once if the client folder has none.
3. Read the printed PASS/FAIL lines. Any FAIL is investigated to root cause before categorising; never adjust data to make a check pass.

## What the scripts do

- **Bank profiles** (`scripts/bank_profiles/`): one module per export format. Each knows its own columns, sign convention and quirks; none holds account numbers or names.
- **Chunk merge**: date-chunked exports of one account are grouped by the account number inside each file, ordered by stated date range, and the balance must chain across files.
- **Balance-chain order** (`chain_reorder.py`): rows that share a timestamp are put in the order the balance actually moved.
- **Reversal netting** (`reversal_netting.py`): pairs marked by the bank's reversal suffix are netted; unmatched reversals are flagged, not netted.
- **Checks** (`checks.py`): #1 balance reconciliation (opening derived from the first row), #2 duplicates (bank reference ID where the profile says it is unique, otherwise date, amounts, narration and balance), #3 running-balance contiguity (breaks under NGN 1 reported, not failed), #6 sign convention, #12 outliers (fee lines excluded from the median and the flags; informational), reversal netting, and #11 an independent recount where the profile supports it.

## Adding a bank

Write `scripts/bank_profiles/<bank>.py` with BANK, FILE_GLOB, REFERENCE_IS_UNIQUE and `parse_file(path) -> (header, df)`, add it to `PROFILES`, and confirm the format on a real export (locally) before relying on it. Record format facts in the module docstring, never real rows or numbers.
