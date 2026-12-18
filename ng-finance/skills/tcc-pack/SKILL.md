---
name: tcc-pack
description: Use when assembling a client's TCC table and evidence pack.
argument-hint: "<client> <income report> <tcc input>"
---

# tcc-pack

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 5e). Tested on synthetic inputs only.

## When to use it

- A client is applying in 2026 for a tax clearance certificate (TCC), and the accountant needs a draft working table for years of assessment 2023, 2024 and 2025 (the 3 years before the application year: OL-042, OL-043; NTAA-053).
- The client is a partnership under the old law (PITA). Each partner is the taxpayer (OL-001), so the table is per partner.
- Use it only after income-computation has given a COMPLETE JSON report for 2023 to 2025.

Arguments: `<client>` is the client code (for example `K99`), the same code as in the report and the tcc input. `<income report>` is the path to the saved JSON report. `<tcc input>` is the path to the tcc input file.

## What it does

For each partner, for the 3 years of assessment before the application year, it gives one draft working table with:

- two column sets, both shown until the accountant rules which law governs:
  - PITA s.85(3) (OL-044): chargeable income, tax payable, tax paid, tax outstanding or nil, TIN;
  - NTAA s.72(3) (NTAA-054): total profits, chargeable income, tax payable, tax paid, tax outstanding;
- tax paid from the tcc input: direct payments plus tax deducted at source with its credit note (OL-046, NTAA-056);
- overpaid, shown apart from both column sets;
- the partner's payments, and the years with no payment.

It also gives a partnership annex labelled "not a TCC figure", the report's notes carried word for word, 17 open points for the accountant, and an evidence index. Output is markdown (the default) or JSON.

## What it does not do

- Companies (CIT), and individuals outside a partnership: not covered.
- YA 2026 and the 2026 law: not built (stop T2). An application year after 2026 stops T2; one before 2026 stops T4.
- Penalties and interest (OL-035, OL-036): never computed.
- Refunds and credits: an overpayment is shown for the accountant only (OL-033). It is not a refund or a credit.
- The TCC application itself. The output is a draft for the accountant. Its first line says it is not a TCC, not a TCC application, and not a statement that a TCC will be issued.
- It never guesses. Any problem stops the run with a T code, and no table figures are printed.

## Data rule

Use synthetic inputs, or inputs the accountant or owner has supplied for the client. The income report and the tcc input stay in the client's own folder. Never copy them into this plugin, and never send them, or any figure from them, to a worker session.

## Input 1: the income report

Make it with income-computation, in JSON, and save the printed text as a file in the client's folder:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/income_report.py" "D:\Clients\X01\X01-income.json" --ref-dir "${CLAUDE_PLUGIN_ROOT}/references/tax" --assume OL-128=agreed-share --format json > "D:\Clients\X01\X01-income-report.json"`

Give `--assume` only as the income-computation skill says. Save with `>` in Bash or in cmd. Do not save it with `>` or `Out-File` in Windows PowerShell 5.1: they add a byte-order mark to the file, and tcc_summary then stops with exit 1 ("Unexpected UTF-8 BOM").

The report must be:

- COMPLETE (else T1);
- for regime old law (PITA) and years 2023, 2024 and 2025 (else T2 or T4);
- made on the current reference files (else T3).

Only the `exact` field of each amount is read, never `text`. Never edit the report by hand. The script checks its shape (a missing key or a wrong type stops T1), but it cannot tell an edited figure from a real one. To change a figure, change the income-computation input and make the report again.

## Input 2: the tcc input file

One JSON file. Every value is an item with three keys, the provenance triple, as in income-computation:

- `value`: the value itself;
- `supplied_by`: who gave it (for example "accountant" or "owner"); never empty;
- `date`: when it was given, as YYYY-MM-DD.

Labels (`client_code`, `client_name`, a partner's `code`, a payment's `partner` and `ya`, an evidence `ref`) are plain values, not items.

| Key | Form | Rule |
|---|---|---|
| `client_code` | text | Must equal the report's client code (else T5). |
| `client_name` | text, optional | Shown in the title. |
| `application_year` | item, a whole number | 2026 only in this build (after 2026 stops T2; before 2026 stops T4). |
| `partners` | a list: `code` (text, unique), `tin` (item, text), `withheld_not_remitted` (item, `true` or `false`) | One entry for every partner in the report. A missing or blank TIN stops T6. A partner not in the report stops T8. `true` stops T9 (OL-045). |
| `payments` | a list: `partner` (text), `ya` (a whole number), `kind` (item, `"direct"` or `"deducted_at_source"`), `amount` (item), `date_paid` (item), `evidence_ref` (item, text), `credit_note_ref` (item, text; only on tax deducted at source) | The partner and the year must be in the report (else T8). Leave a year out when nothing was paid for it. |
| `evidence` | a list: `ref` (text, unique), `type`, `period` and `held_by` (items, text) | References only; no document is copied. |

Formats:

- Amounts are JSON numbers in naira, not text, above zero, in whole kobo (`25000.50`). Anything else stops T5.
- Dates are text `YYYY-MM-DD` and must be real dates.
- A key the script does not know stops the run (T5). Check spelling. A key given twice in the JSON is a file error (exit 1).

Evidence rules:

- Every payment names an `evidence_ref` that is in the evidence list (else T7).
- Tax deducted at source counts as paid only with a `credit_note_ref` that is in the evidence list (else T7; OL-046, NTAA-056). A credit note on a direct payment stops T5.
- No evidence reference is used on more than one payment (else T10).

### Example (synthetic, the form only)

One partner, one direct payment, and one payment of tax deducted at source with its credit note. A real file lists every partner in the report.

```json
{
  "client_code": "X01",
  "client_name": "Example partnership (synthetic)",
  "application_year": {"value": 2026, "supplied_by": "owner", "date": "2026-10-27"},
  "partners": [
    {"code": "P1",
     "tin": {"value": "SYNTH-TIN-0101", "supplied_by": "owner", "date": "2026-10-27"},
     "withheld_not_remitted": {"value": false, "supplied_by": "accountant", "date": "2026-10-27"}}
  ],
  "payments": [
    {"partner": "P1", "ya": 2023,
     "kind": {"value": "direct", "supplied_by": "accountant", "date": "2026-10-27"},
     "amount": {"value": 500000, "supplied_by": "accountant", "date": "2026-10-27"},
     "date_paid": {"value": "2024-03-28", "supplied_by": "accountant", "date": "2026-10-27"},
     "evidence_ref": {"value": "SYNTH-RCPT-0101", "supplied_by": "accountant", "date": "2026-10-27"}},
    {"partner": "P1", "ya": 2024,
     "kind": {"value": "deducted_at_source", "supplied_by": "accountant", "date": "2026-10-27"},
     "amount": {"value": 25000.50, "supplied_by": "accountant", "date": "2026-10-27"},
     "date_paid": {"value": "2024-06-30", "supplied_by": "accountant", "date": "2026-10-27"},
     "evidence_ref": {"value": "SYNTH-RCPT-0102", "supplied_by": "accountant", "date": "2026-10-27"},
     "credit_note_ref": {"value": "SYNTH-CN-0101", "supplied_by": "accountant", "date": "2026-10-27"}}
  ],
  "evidence": [
    {"ref": "SYNTH-RCPT-0101",
     "type": {"value": "payment receipt", "supplied_by": "accountant", "date": "2026-10-27"},
     "period": {"value": "YA 2023", "supplied_by": "accountant", "date": "2026-10-27"},
     "held_by": {"value": "accountant", "supplied_by": "accountant", "date": "2026-10-27"}},
    {"ref": "SYNTH-RCPT-0102",
     "type": {"value": "deduction receipt", "supplied_by": "accountant", "date": "2026-10-27"},
     "period": {"value": "YA 2024", "supplied_by": "accountant", "date": "2026-10-27"},
     "held_by": {"value": "accountant", "supplied_by": "accountant", "date": "2026-10-27"}},
    {"ref": "SYNTH-CN-0101",
     "type": {"value": "credit note", "supplied_by": "accountant", "date": "2026-10-27"},
     "period": {"value": "YA 2024", "supplied_by": "accountant", "date": "2026-10-27"},
     "held_by": {"value": "accountant", "supplied_by": "accountant", "date": "2026-10-27"}}
  ]
}
```

A complete file for practice is `evals/tcc-pack/inputs/K99-tcc.json` (2 partners, 6 payments, 7 evidence entries), run with `evals/tcc-pack/inputs/K99-income-report.json`.

## How to run

The plain call, from the plugin folder:

`python scripts/tcc_summary.py <income-report.json> <tcc.json> --ref-dir <dir> [--format md|json] [--as-of YYYY-MM-DD]`

- `<income-report.json>`: the saved income report (Input 1).
- `<tcc.json>`: the tcc input file (Input 2).
- `--ref-dir`: the folder with the reference tables, `references/tax` in the plugin. Required.
- `--format`: `md` (the default) or `json`.
- `--as-of`: a date printed once, under the status line, for example the date the inputs were confirmed. Optional.

On Windows, put double quotes around every path, because plugin and client folders can contain spaces.

`${CLAUDE_PLUGIN_ROOT}` stands for the plugin folder. Claude Code writes the real folder into this text when it loads the skill; it is not set in the shell. If you type a command yourself, put the plugin folder path in its place.

Example on a synthetic fixture, from any folder:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/tcc_summary.py" "${CLAUDE_PLUGIN_ROOT}/evals/tcc-pack/inputs/K99-income-report.json" "${CLAUDE_PLUGIN_ROOT}/evals/tcc-pack/inputs/K99-tcc.json" --ref-dir "${CLAUDE_PLUGIN_ROOT}/references/tax"`

The same with client files and JSON output:

`python "${CLAUDE_PLUGIN_ROOT}/scripts/tcc_summary.py" "D:\Clients\X01\X01-income-report.json" "D:\Clients\X01\X01-tcc.json" --ref-dir "${CLAUDE_PLUGIN_ROOT}/references/tax" --format json --as-of 2026-10-27`

The table is printed to the screen. To keep it, save the printed text as a file in the client's folder, with `>` in Bash or in cmd as for Input 1.

Synthetic fixtures for practice, in `evals/tcc-pack/inputs/`: `K99-income-report.json` with `K99-tcc.json` (two equal partners), `K98-income-report.json` with `K98-tcc.json` (3/5 and 2/5, one partner with other income), and `K97-income-report.json` with `K97-tcc.json` (three equal partners, figures that round). `K99-income-report-incomplete.json` with `K99-tcc.json` stops T1. The hand-calculated figures are in `evals/tcc-pack/hand/tcc-expected.md`, and the expected output text in `evals/tcc-pack/hand/tcc-report-expected.md`.

Do not add `-I` to the python call. `-I` stops Python from looking in the script's own folder, so `tcc_summary.py` cannot load the scripts beside it (`income_report.py`, `money.py` and `ref_rows.py`) and fails with "No module named".

## Exit codes

- `0`: complete; the table has every figure.
- `3`: INCOMPLETE; the run stopped on a T code. The output gives the code, the reason, the row or input concerned, the step, the checks passed before it, and "No table figures are given."
- `1`: usage or file error (a missing or extra argument, an unknown flag, a bad `--format`, a bad `--as-of` date, a `--ref-dir` that is not a folder, a missing or unreadable file, invalid JSON, a key repeated in the JSON, NaN or Infinity, text that is not UTF-8). One line starting `usage or file error: ` goes to the error stream; nothing is printed as a table.

## After a stop (exit 3)

1. Find the code in the stop table below.
2. Show the stop (code, reason and row or input) to the person who can fix it, named in the last column.
3. Run again only after the tcc input or the report has been corrected. The run stops at the first problem it finds, so a second run can stop on a later step.

No T stop is an assumption: there is no flag that lets a run go past one. Never work around a stop, and never type figures into an output.

## Stop table

In the order the checks run (step a first). The first stop found wins.

| Code | Step | Meaning | Who fixes it, and what to ask |
|---|---|---|---|
| T5 | a | The tcc input is badly formed: a missing or unknown key, an item without `value`, `supplied_by` and `date`, a bad amount or date, a kind other than `direct` or `deducted_at_source`, a credit note on a direct payment, a repeated partner code or evidence reference, or a client code that differs from the report's. The message names the path. | Whoever prepared the tcc input: correct it at the path named (see "Input 2"). |
| T1 | b | The report is not COMPLETE, or one of its sections or keys is missing or of the wrong type. | If the report is INCOMPLETE: resolve its own S stop in income-computation first, then make the report again. If a key is missing or wrong: make the report again with income_report.py; never edit it. |
| T2 | c | The regime is not old law (PITA), a year is 2026 or outside 2023 to 2025, or the application year is after 2026 ("2026 regime not implemented"). | Not covered by this build. Take it to the accountant. |
| T3 | d | The reference files have changed since the report was made. | Run income-computation again on the current reference files, save the new report, then run tcc-pack again. |
| T4 | e | The report does not cover exactly 2023, 2024 and 2025, or the application year is not 2026. | Check the application year with the owner, and make the report for 2023 to 2025. |
| T6 | f | A partner in the report has no TIN, or a blank one, in the tcc input. | The partner or the accountant: ask for the partner's TIN. |
| T8 | g | A partner in the tcc input, or a payment's partner or year, is not in the report. | Whoever prepared the tcc input: check the partner code and the year against the report. |
| T7 | h | A payment's evidence reference is missing or not in the evidence list, or tax deducted at source has no credit note reference in the list. | The owner or the accountant: ask for the receipt or credit note reference, and add it to the evidence list. |
| T10 | i | The same evidence reference is used on more than one payment. | The owner or the accountant: ask which document belongs to which payment. |
| T9 | j | A partner deducted tax and did not remit it (`withheld_not_remitted` is `true`; OL-045). | The accountant. Run again only when the accountant says the input should change. |
| T11 | k | Minimum tax binds on a report line. income-computation stops (S14) before this, so it should not happen. | The accountant. Do not edit the report. |

## How to read the output

- The first line says the output is a draft for the accountant: not a TCC, not a TCC application, and not a statement that a TCC will be issued.
- Both column sets are shown until the accountant rules which law governs a 2026 TCC for 2023 to 2025: PITA s.85(3) (OL-044) or NTAA s.72(3) (NTAA-054). The skill never chooses one.
- "Total profits" in the NTAA set is read as total income (PITA s.36(1)), for the accountant to confirm.
- Tax payable per partner includes the other income that partner declared in income-computation (the TCC note "partnership income plus declared other income"). Each partner confirms that declaration before the pack goes to the accountant.
- The kobo rule: tax payable is the report's exact value rounded half up to the kobo. Tax outstanding (payable minus paid) and overpaid (paid minus payable) are differences of kobo values.
- "nil" appears only when that kobo difference is zero. Tax paid of zero prints `0.00`.
- A partner with no payment in a year is a normal case: tax paid prints `0.00`, the whole tax payable shows as outstanding, and the year is listed under "Years with no payment".
- Overpaid is not a refund or a credit. It is shown for the accountant only (OL-033), and is never set against another year or another partner.
- The partnership annex is not a TCC figure; it is for information only. Outstanding and overpaid are summed per partner, never netted across partners. The partnership's own tax payable is rounded from its own exact value, so it can differ by a kobo from the sum of the partners' lines.
- "Carried from the income report" is word for word from the report: TCC notes, assumptions, notes, assumptions applied, and the open rows relied on.
- Each of the 17 open points is marked "relied on" (the figures use that reading), "not relied on" (it did not affect this report) or "would have stopped the computation" (income-computation stops on that case, so this report does not contain it).
- The evidence index holds references only. No document is copied; `held_by` says who holds it.
- The header gives the sha256 of the income report and of each reference file, so the accountant can tie the table to the report it came from.
- In JSON every amount is `{"text": "2,514,944.14", "exact": "314368018/125"}`. A zero outstanding or overpaid is `{"text": "nil", "exact": "0"}`.

## Never

- Send or file anything.
- State or imply that a certificate will be issued, or that any tax must be paid by a date.
- Compute penalties or interest (OL-035, OL-036).
- Read a `text` field for figures.
- Take figures from anywhere but the report's `exact` values and the tcc input amounts.
- Accept a client's real data into a worker session.
- Edit the report or the output by hand, or work around a stop.

## Open points

The output lists the open points under "Open points for the accountant". Two are the project's open questions for the accountant: which law governs (OL-044 or NTAA-054), and total profits read as total income.

## Tests

Synthetic inputs only:

- `python "${CLAUDE_PLUGIN_ROOT}/evals/tcc-pack/test_tcc_summary.py"`
