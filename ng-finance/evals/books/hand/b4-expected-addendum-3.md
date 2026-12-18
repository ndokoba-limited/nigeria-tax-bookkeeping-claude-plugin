# Third addendum to b4-expected.md (Step 5.5, job B4)

Written by hand by Claude on 2026-11-26, after Anthony's B4 review and before the fix and the tests that read it. No script was run to produce any expected value in this file. `b4-expected.md`, its two addenda and two errata are not changed.

Why: `books_partners.py` sets only the newline on stdout; `books.py` also sets UTF-8. On a cp1252 console a character outside cp1252 in a partner code, an `--out` path or a stop text crashes the summary or the stop (exit 1), and an accented letter in a stop gives other bytes than `books.py`.

## A5. Ruling: stdout encoding (Anthony, 2026-11-26)

stdout is UTF-8 with LF line ends, as `books.py`. This replaces "prints four ASCII lines" in section 1 of `b4-expected.md`: it prints the same four lines, UTF-8 encoded, whatever the console encoding. stderr is not reconfigured, as in `books.py`.

## A6. Cases

Every case runs `books_partners.py` with `PYTHONIOENCODING=cp1252`. Where a case compares with `books.py`, `books.py` runs on the same input file, with the same environment and without `--out`. OUT is the `--out` argument as given, printed as Python prints a `Path` of it. Changed rows and profile items keep every other key as in K95. U+1ECC is the letter `Ọ`, outside cp1252; its UTF-8 bytes are `E1 BB 8C`.

| Case | Input | Exit | stdout | Files |
|---|---|---|---|---|
| a | K95 with partner code P2 renamed `Ọ2` in both `partners` entries, in FAM2's `drawings_partner` and in the `counterparty` of rows K95-017, K95-115 and K95-304 | 0 | the four lines below, UTF-8 | both written |
| b | K95, `--out` a folder named `Ọ-out` that does not exist yet | 0 | the four lines below, UTF-8 | both written |
| c | K95 with row K95-008's category `rent` changed to `rent₦` (U+20A6) | 3 | equal to `books.py` | none; OUT not created |
| d | K95 with row K95-008's category changed to `rént` (U+00E9) | 3 | equal to `books.py` | none; OUT not created |
| e | K95 with `partners[0].supplied_by` changed to `owner Ọ1 (invented)` | 0 | the four lines below | both written |
| f | K95, `--out` a nested folder `n1/n2/out` none of which exists | 0 | the four lines below | both written |
| g | an input file whose whole text is `{` | 1 | empty; stderr equal to `books.py` | none |
| h | an input path that does not exist | 1 | empty; stderr equal to `books.py` | none |
| i | `--help` | 0 | starts `usage: books_partners.py`; stderr empty | none |

stdout of a, b, e and f, each line ended by one LF, nothing after:

```text
<status line>
Wrote OUT/partners-report.md
Wrote OUT/partners-report.json
<summary>
```

where `OUT/name` is OUT joined with the file name by the platform's separator, and the summary is:

- a: `Partners: P1, Ọ2. Periods: 5. Rounding lines: 1 in profit shares, 0 in current accounts.`
- b, e, f: `Partners: P1, P2. Periods: 5. Rounding lines: 1 in profit shares, 0 in current accounts.` (section 4).

Stops c and d (B4, `books.py` stop order unchanged): stdout is the five stop lines of `books.render_stop`, UTF-8; row or input `K95-008`; detail `category 'rent₦' has no account` (c), `category 'rént' has no account` (d). The detail line of c ends in bytes `E2 82 A6 27`, of d holds `72 C3 A9 6E 74`.

## A7. Expected files

- a: `partners-report.md` is the K95 block of section 4 with every `P2` replaced by `Ọ2`. Every `P2` in that block is the partner code: SUP2, FAM2 and the row remarks are not printed in it. The JSON has `"partner": "Ọ2"` with the letter itself, not `Ọ`.
- b, f: `partners-report.md` is the K95 block of section 4.
- e: the agreement table's first row is `| P1 | 1/2 | 2023-05-31 | 2026-12-31 | owner Ọ1 (invented) | 2026-11-04 |`; every other line is as the K95 block. In the JSON, `agreement[0].supplied_by` is `owner Ọ1 (invented)` and the file holds the line `   "supplied_by": "owner Ọ1 (invented)",` (three spaces: the agreement item's keys are at depth 3), with the letter as bytes `E1 BB 8C`.
- JSON bytes, every success case: `json.dumps(report, ensure_ascii=False, indent=1)` and one LF, UTF-8, where report is what `books_partners.run` returns for the same input. So the file starts `{` LF ` "status_line": "` (one space), its second key line is ` "client_code": "K95",`, it ends `}` LF, and its last two bytes are not LF LF.

## A8. Points logged as open for B8, not fixed here

- A pipe or a newline in free text (`supplied_by`, for one) breaks the markdown tables of `partners-report.md` (and `books-report.md`).
- `--out` naming an existing file ends in a traceback, not an input error.
