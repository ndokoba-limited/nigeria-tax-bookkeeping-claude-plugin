# Second addendum to b3-expected.md (Step 5.5, job B3b)

Written by hand by Claude on 2026-11-26, after Anthony's ruling and before the fix and the tests that read it. No script was run to produce any expected value in this file. `b3-expected.md` (7d1f121a) and `b3-expected-addendum.md` (08067ae4) are not changed.

Why: `books_report.py` (plugin b19c5615, B3 closed) sets only the newline on stdout; `books.py` also sets UTF-8. On a cp1252 console an `--out` folder name with a character outside cp1252 crashes the "Wrote" lines after both files are written (exit 1), and a stop whose text holds the naira sign crashes `render_stop` (exit 1, where `books.py` exits 3). The same fault was fixed in `books_partners.py` (B4, `b4-expected-addendum-3.md` 549afd3a).

## B1. Ruling: stdout encoding (Anthony, 2026-11-26)

stdout is UTF-8 with LF line ends, as `books.py`. This replaces "ASCII only, so a cp1252 console can print it" in section 1.2 of `b3-expected.md`: the same four lines are printed, UTF-8 encoded, whatever the console encoding. stderr is not reconfigured, as in `books.py`. Nothing else in the B3 contract changes: the markdown and JSON files keep their bytes, so the K95 books report does not change.

## B2. Cases

Every case runs the B3b `books_report.py` with `PYTHONIOENCODING=cp1252`. Where a case compares with `books.py`, `books.py` runs on the same input file, with the same environment and without `--out`. Where a case compares with the plugin, the plugin's `scripts/books_report.py` (b19c5615, unchanged) runs on the same input with `PYTHONIOENCODING=utf-8` and its own `--out` folder. OUT is the `--out` argument as given, printed as Python prints a `Path` of it. U+1ECC is the letter `Ọ`, outside cp1252; its UTF-8 bytes are `E1 BB 8C`. Changed rows keep every other key as in K95.

| Case | Input | Exit | stdout | Files |
|---|---|---|---|---|
| a | K95, `--out` a folder `out` that does not exist yet | 0 | the four lines below | both written, each equal byte for byte to the plugin's |
| b | K95, `--out` a folder named `Ọ-out` that does not exist yet | 0 | the four lines below, UTF-8 | both written, each equal byte for byte to the plugin's |
| c | K95, `--out` a nested folder `n1/n2/Ọ-out` none of which exists | 0 | the four lines below, UTF-8 | both written, each equal byte for byte to the plugin's |
| d | K95 with row K95-008's category `rent` changed to `rent₦` (U+20A6) | 3 | equal to `books.py` | none; OUT not created |
| e | K95 with row K95-008's category changed to `rént` (U+00E9) | 3 | equal to `books.py` | none; OUT not created |
| f | an input file whose whole text is `{` | 1 | empty; stderr equal to `books.py` | none |
| g | an input path that does not exist | 1 | empty; stderr equal to `books.py` | none |
| h | `--help` | 0 | starts `usage: books_report.py`; stderr empty | none |

stdout of a, b and c, each line ended by one LF (no CR anywhere), nothing after:

```text
<status line>
Wrote OUT/books-report.md
Wrote OUT/books-report.json
<count line>
```

where `<status line>` is the status line of `books-expected.md` section 0, `OUT/name` is OUT joined with the file name by the platform's separator, and `<count line>` is the K95 count of `b3-expected.md` section 3.1: `Listed: 3 rows (S 1, I 1, H 1, E 0). Resolved by adjustment: 1.`

Stops d and e (B4, `books.py` stop order unchanged): stdout is the five stop lines of `books.render_stop`, UTF-8; row or input `K95-008`; detail `category 'rent₦' has no account` (d), `category 'rént' has no account` (e). The detail line of d ends in bytes `E2 82 A6 27`, of e holds `72 C3 A9 6E 74`. stderr is empty.

## B3. Mutation

The B3 harness gains one mutant, R61: the UTF-8 setting is removed (`sys.stdout.reconfigure(newline="\n")`, the B3 line). Cases b, c and d catch it.

## B4. Points logged as open for B8, not fixed here

- A pipe or a newline in free text breaks the markdown tables of `books-report.md` (and `partners-report.md`).
- `--out` naming an existing file ends in a traceback, not an input error.
