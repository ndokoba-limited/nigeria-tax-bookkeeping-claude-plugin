# Expected tcc_summary output text (E3)

Written by hand by Claude on 2026-10-24, before any E3 output code exists and before tcc_summary has run on the INCOMPLETE input below. Synthetic data only. Figures come from `hand/tcc-expected.md` (oracle cb33609e...). Each printed figure is rounded half up (halves away from zero) to the kobo from its own exact value, with income_report's `money_text`.

## Rules for every output (markdown and JSON, COMPLETE and INCOMPLETE)

- The first line of the markdown, and the first key (`notice`) of the JSON, is exactly: `Draft working table for the accountant. It is not a TCC, not a TCC application, and not a statement that a TCC will be issued.` (A JSON text's first line is `{`, so the sentence is its first key.)
- No wording that a TCC is granted, due or eligible. "nil" is a figure only: tax outstanding or overpaid with a zero kobo difference.
- Line endings "\n" only; UTF-8; the text ends with one "\n".
- No timestamp in the body. `As of: YYYY-MM-DD` (markdown) or `as_of` (JSON) only when --as-of is given: in the markdown on the line after `Status: ...`; in the JSON as the last key of `header` (COMPLETE) or right after `client_name` (INCOMPLETE).
- Money: thousands separators, two decimals, no currency sign (`2,514,944.14`, `0.00`). Tax paid of zero prints `0.00` (a sum of payments). Tax outstanding and overpaid print `nil` when zero.
- No em dash in any output text.
- Two runs on the same inputs give identical bytes.

## (a) K98, partner P2, YA 2023 to 2025: the partner block in the markdown (exact text)

From the line `## Partner P2 (share 2/5)` to the line `Years with no payment: 2023`. One empty line before it (after P1's block) and one after it (before the annex heading).

```
## Partner P2 (share 2/5)

- TIN (OL-044): SYNTH-TIN-0004

PITA s.85(3) column set (OL-044):

| YA | Chargeable income | Tax payable | Tax paid | Tax outstanding or nil | TIN |
|---|---|---|---|---|---|
| 2023 | 4,172,000.00 | 793,280.00 | 0.00 | 793,280.00 | SYNTH-TIN-0004 |
| 2024 | 9,900,000.00 | 2,168,000.00 | 2,168,000.00 | nil | SYNTH-TIN-0004 |
| 2025 | 11,345,600.60 | 2,514,944.14 | 2,514,944.14 | nil | SYNTH-TIN-0004 |

NTAA s.72(3) column set (NTAA-054):

| YA | Total profits (read as total income, PITA s.36(1)) | Chargeable income | Tax payable | Tax paid | Tax outstanding |
|---|---|---|---|---|---|
| 2023 | 5,465,000.00 | 4,172,000.00 | 793,280.00 | 0.00 | 793,280.00 |
| 2024 | 12,625,000.00 | 9,900,000.00 | 2,168,000.00 | 2,168,000.00 | nil |
| 2025 | 14,432,000.75 | 11,345,600.60 | 2,514,944.14 | 2,514,944.14 | nil |

Overpaid (in neither column set; refund or credit is for the accountant): 2023 nil; 2024 nil; 2025 nil

Payments:

| YA | Kind | Amount | Date paid | Evidence | Credit note |
|---|---|---|---|---|---|
| 2024 | deducted at source | 50,000.50 | 2024-06-30 | SYNTH-RCPT-9804 | SYNTH-CN-9801 |
| 2024 | direct | 2,117,999.50 | 2025-03-28 | SYNTH-RCPT-9805 | none |
| 2025 | direct | 2,514,944.14 | 2026-03-30 | SYNTH-RCPT-9806 | none |

Years with no payment: 2023
```

Figures, each from its own exact value:
- YA 2023: total profits 5,465,000 and chargeable income 4,172,000 (exact); payable 793,280; paid 0 (no payment); outstanding 793,280.00 - 0.00 = 793,280.00; overpaid nil.
- YA 2024: 12,625,000 and 9,900,000 (exact); payable 2,168,000; paid 50,000.50 + 2,117,999.50 = 2,168,000.00; outstanding nil; overpaid nil.
- YA 2025: total profits 57728003/4 = 14,432,000.75; chargeable income 56728003/5 = 11,345,600.60; payable 314368018/125 = 2,514,944.144 -> 2,514,944.14; paid 2,514,944.14; outstanding 2,514,944.14 - 2,514,944.14 = nil (the kobo rule); overpaid nil.

Block rules (every partner): payment rows in YA order, then tcc input order; kind prints `direct` or `deducted at source`; a missing credit note prints `none`. A partner with no payment at all prints `Payments: none` in place of `Payments:` and its table. The last line lists the years with no payment, comma and space separated, or `none`. The overpaid line lists every YA as `<YA> <amount or nil>`, separated by "; ".

## (b) K97 partnership annex, YA 2023 to 2025 (exact text)

From the heading to the table's last row. One empty line before and after.

```
## Partnership annex: not a TCC figure

Not a TCC figure: for information only. Each partner is the taxpayer (OL-001). Tax outstanding and overpaid are summed per partner, never netted across partners.

| YA | Adjusted profit | Total income | Tax payable (partnership total) | Sum of partners' tax payable | Tax paid | Tax outstanding | Overpaid |
|---|---|---|---|---|---|---|---|
| 2023 | 24,000,000.01 | 22,522,500.01 | 3,556,320.00 | 3,556,320.00 | 2,370,879.99 | 1,185,440.01 | nil |
| 2024 | 36,000,000.02 | 35,497,500.02 | 6,047,520.00 | 6,047,520.00 | 4,031,680.01 | 2,015,840.00 | 0.01 |
| 2025 | 45,000,000.01 | 44,977,500.01 | 7,867,680.00 | 7,867,680.00 | 2,622,560.00 | 5,245,120.00 | nil |
```

Figures: adjusted profit and total income from the report totals (2400000001/100, 1800000001/50, 4500000001/100; 2252250001/100, 1774875001/50, 4497750001/100). Partnership total payable 11113500006/3125 = 3,556,320.00192 -> 3,556,320.00; 18898500012/3125 = 6,047,520.00384 -> 6,047,520.00; 7,867,680 + 6/3125 -> 7,867,680.00. Sum of partners = sum of the partner kobo payables (3 x 1,185,440.00; 3 x 2,015,840.00; 3 x 2,622,560.00). Paid, outstanding and overpaid as in `hand/tcc-expected.md` (K97 annex).

## (c) INCOMPLETE: T1 with an INCOMPLETE income report, markdown (exact text)

Input: `inputs/K99-income-report-incomplete.json`, made by Claude with `income_report.py` on `evals/income-computation/inputs/K99-partnership-equal.json` without --assume (5d stop S12, INCOMPLETE), `--format json`, no --as-of; with `inputs/K99-tcc.json`, `--ref-dir references/tax`, no --as-of. Exit code 3.

```
Draft working table for the accountant. It is not a TCC, not a TCC application, and not a statement that a TCC will be issued.

# TCC working table: K99 (Kestrel Weaving (synthetic))

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: INCOMPLETE

- Stop: T1
- Reason: the income-computation report is not COMPLETE: it has no figures to use
- Row or input: status
- Stopped at step: b (report status)
- Checks passed before the stop: a (tcc input structure)

No table figures are given.
```

Rules for every stop output: the client code and name come from the tcc input when they are text (else the title is `# TCC working table`, or `# TCC working table: <code>` with no name); no money figure anywhere (no text of the form digits, a point and two digits, and no `₦`); no report sha256 and no reference sha256; "Checks passed before the stop" lists every step before the stop step as `<letter> (<step name>)`, comma and space separated, or `none` for a step a stop.

The same stop in JSON (exact text, `json.dumps(indent=2, ensure_ascii=False)` plus "\n"):

```
{
  "notice": "Draft working table for the accountant. It is not a TCC, not a TCC application, and not a statement that a TCC will be issued.",
  "status": "INCOMPLETE",
  "client_code": "K99",
  "client_name": "Kestrel Weaving (synthetic)",
  "stop": {
    "code": "T1",
    "reason": "the income-computation report is not COMPLETE: it has no figures to use",
    "ref": "status",
    "step": "b",
    "step_name": "report status",
    "passed": [
      "a"
    ]
  },
  "message": "No table figures are given."
}
```

## (d) JSON: key names and order (COMPLETE)

Written with income_report's `json_text` (indent 2, ensure_ascii false, "\n" at the end). Money is income_report's `money_obj`: `{"text", "exact"}`, text rounded half up to the kobo, exact the figure's own exact value as a fraction string. Tax outstanding and overpaid of zero are `{"text": "nil", "exact": "0"}`.

1. `notice`: the first-line sentence.
2. `status`: "COMPLETE".
3. `header`: `client_code`, `client_name`, `application_year`, `years`, `regime`, `report_sha256` (sha256 of the income-report file's bytes), `reference_sha256` (the report header's map, name to digest), then `as_of` only if given.
4. `partners`: list in report order; each `code`, `share` (text, "2/5"), `tin`, `years`. Each years entry: `ya`; `pita_s85_3` = {`row`: "OL-044", `chargeable_income`, `tax_payable`, `tax_paid`, `tax_outstanding`, `tin`}; `ntaa_s72_3` = {`row`: "NTAA-054", `total_profits`, `chargeable_income`, `tax_payable`, `tax_paid`, `tax_outstanding`}; `overpaid`; `payments` = list of {`kind` ("direct" or "deducted_at_source", as in the input), `amount`, `date_paid`, `evidence_ref`, `credit_note_ref` (null when none)}.
5. `annex`: {`label`: "not a TCC figure", `years`: list of {`ya`, `adjusted_profit`, `total_income`, `tax_payable_total`, `sum_of_partners_tax_payable`, `tax_paid`, `tax_outstanding`, `overpaid`}}.
6. `carried` (word for word from the report): `tcc_notes`, `assumptions`, `notes` (header lists), `for_the_accountant` (the report's object as it is).
7. `open_points`: list of {`id`, `text`, `status`} from tcc_summary's open_points (E2, marks checked there).
8. `evidence`: list of {`ref`, `type`, `period`, `held_by`}, values only, in tcc input order.

Exact fields of K98 P2 YA 2025 (values to check, layout per json_text): `pita_s85_3.chargeable_income` {"text": "11,345,600.60", "exact": "56728003/5"}; `tax_payable` {"text": "2,514,944.14", "exact": "314368018/125"} (the report's exact; the kobo rule acts on outstanding); `tax_paid` {"text": "2,514,944.14", "exact": "125747207/50"}; `tax_outstanding` {"text": "nil", "exact": "0"}; `ntaa_s72_3.total_profits` {"text": "14,432,000.75", "exact": "57728003/4"}; `overpaid` {"text": "nil", "exact": "0"}. K97 P1 YA 2024 `overpaid` {"text": "0.01", "exact": "1/100"}; K97 P2 YA 2023 `tax_outstanding` {"text": "0.01", "exact": "1/100"}.

INCOMPLETE JSON: `notice`, `status` ("INCOMPLETE"), `client_code`, `client_name` (null when not text), `as_of` only if given, `stop` {`code`, `reason`, `ref`, `step`, `step_name`, `passed`}, `message` ("No table figures are given.").

## (e) Command line and exit codes

`python tcc_summary.py <income-report.json> <tcc.json> --ref-dir <dir> [--format md|json] [--as-of YYYY-MM-DD]`, format md by default.

| Exit | When | stdout | stderr |
|---|---|---|---|
| 0 | complete table | the markdown or JSON table | nothing |
| 3 | a T stop | the INCOMPLETE output (code, reason, ref, step, the checks passed before it, "No table figures are given.") | nothing |
| 1 | usage or file error: missing or extra argument, unknown flag, bad --format, --as-of not YYYY-MM-DD or not a real date, --ref-dir not a folder, a missing report, tcc or reference file, invalid JSON, a duplicate key, a non-finite number, text that is not UTF-8 | nothing | one line starting `usage or file error: ` |

## (f) Markdown layout, COMPLETE (order of sections)

1. The first-line sentence; empty line; `# TCC working table: <code> (<name>)` (or `: <code>` with no name); empty line; income_report's disclaimer line; empty line; `Status: COMPLETE`; `As of: ...` only if given.
2. `## Header`, then these lines, each starting `- `: `Application year: 2026`; `Years of assessment: 2023, 2024, 2025`; `Regime: old law (PITA)`; `Table: per partner, each partner being the taxpayer (OL-001); the partnership annex is not a TCC figure`; `Column sets: PITA s.85(3) (OL-044) and NTAA s.72(3) (NTAA-054), both shown until the accountant rules which law governs`; `Tax paid: direct payments plus tax deducted at source with its credit note reference (OL-046, NTAA-056)`; `Amounts: naira; each figure rounded half up to the kobo from its own exact value; tax outstanding and overpaid are differences of kobo values, "nil" when zero`; `Income report (sha256): <digest>`; `Reference files (sha256):` then `  - <name>: <digest>` per file in the report's order.
3. One block per partner, in report order, as in (a).
4. The annex, as in (b).
5. `## Carried from the income report (word for word)`: `- TCC notes:`, `- Assumptions:`, `- Notes:`, `- Assumptions applied:` each followed by `  - <item>` lines, or `: none` when empty; then `- Open rows relied on:` with `  - <row> (<status>): <rule>` lines, or `: none`.
6. `## Open points for the accountant`: one line per point, `- <id>: <text> (<status>)`.
7. `## Evidence index (references only; no document is copied)`: table `| Reference | Type | Period | Held by |`, one row per evidence entry in tcc input order.

Sections are separated by one empty line; each heading is followed by one empty line.
