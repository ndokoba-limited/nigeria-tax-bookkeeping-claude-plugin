# Addendum 2 to bridge-expected.md (B9 phase 2, Anthony's probe findings of 2026-12-01)

Written by hand by Claude on 2026-12-01, before any code or test change for these items. It adds to bridge-expected.md and its first addendum (c7297f45); where it changes a rule, it says so. The one new row id (V17) was worked with `printf '%s' '<string>' | sha256sum` from the string written below. Invented data only. Variants are changes to the base K91 fixture of bridge-expected.md sections 2 and 3.

## B1. Stop output and the new line (Anthony's item 6)

A stopped run writes nothing and deletes nothing. When the `--out` file already exists, the stop block gains a fifth line:

```
Output: nothing written; the file at --out is from an earlier run
```

It is printed only for a stop (exit 3) and only when the `--out` file exists when the stop is printed. Input errors (exit 1) are unchanged.

Case S1: run the base fixture with `--out F` (exit 0, F written); change the client file to variant V9 (the family rule loses its counterparty); run again with the same `--out F`. Exit 3, stdout exactly:

```
Stop: I9
Reason: the register's rules cannot be applied
Row or input: family_FAM1
Detail: Family rule 'family_FAM1' has no counterparty
Output: nothing written; the file at --out is from an earlier run
```

F is byte for byte the file of the first run. Without F (section 6 of bridge-expected.md), the block has four lines as before.

## B2. The `--out` file (Anthony's item 1)

Input error, exit 1, one stderr line, nothing written, in this order after the checks of bridge-expected.md 1.6 that stand (`--client` exists, `--raw` exists and is a folder, `--out` not inside the plugin folder, `--out` not a folder). Paths are compared resolved and, on Windows, without regard to case (`os.path.normcase`).

| Case | `--out` | stderr |
|---|---|---|
| O1 | the `--client` file itself | `input error: --out is the --client file` |
| O2 | `raw/moniepoint/K91-BK1-2024-01.xlsx` (a statement) | `input error: --out is inside the --raw folder` |
| O3 | `raw/books-input.json` | `input error: --out is inside the --raw folder` |
| O4 | `books-input.txt` beside the client file | `input error: --out must end in .json` |
| O5 | an existing `old.json` holding `{"note": "synthetic"}` | `input error: --out already exists and is not a books input for K91` |
| O6 | an existing `other.json` that is the base books input with `client_code` changed to `K90` | `input error: --out already exists and is not a books input for K91` |
| O7 | an existing `bad.json` holding the text `not json` | `input error: --out already exists and is not a books input for K91` |
| O8 | an existing `prev.json` that is the base books input of an earlier run (`client_code` K91) | none: exit 0, stdout as A5, the file replaced |

"Ends in .json": the file name ends in `.json`, in any case. "A books input": UTF-8 JSON, an object with exactly the keys `client_code`, `client_name` and `rows`, `rows` a list, and `client_code` equal to `--code`. In O1 to O7 the named file and every client file and statement are byte for byte as before the run.

## B3. Files the bridge does not read (Anthony's item 2)

Stop I2 for: any file directly in the raw folder; any sub-folder inside a bank folder; any file in a bank folder that the bank profile's pattern (`FILE_GLOB`) does not match. Ignored everywhere: `desktop.ini`, `Thumbs.db`, and any file or folder whose name starts with a dot. The stop names the folder and a count, never a file name. On Windows the pattern match ignores case (`*.xlsx` matches `A.XLSX`), as `Path.glob` does today.

I2 reason, replacing the 1.6 text: `a raw sub-folder is not a known bank profile or holds no file of that bank's type, or the raw folder or a bank folder holds a file or folder the bridge does not read`.

Order: the files directly in the raw folder are checked first; then each bank folder in name order: an unknown profile, then sub-folders, then files that do not match, then no matching file.

| Variant | Change | Row or input | Detail |
|---|---|---|---|
| V19a | `K91-BK1-2024-02.xlsx` moved from `raw/moniepoint` to `raw` | raw | 1 file directly in the raw folder, not in a bank folder |
| V19b | `K91-BK1-2024-02.xlsx` moved into `raw/moniepoint/old/` | raw/moniepoint | 1 sub-folder inside the bank folder |
| V19c | `raw/moniepoint/extra.csv` and `raw/moniepoint/K91-old.xls` added (text `synthetic`) | raw/moniepoint | 2 files that are not *.xlsx |
| V19d | `raw/desktop.ini`, `raw/.DS_Store`, `raw/.cache/` (a folder), `raw/moniepoint/Thumbs.db`, `raw/moniepoint/.~lock.K91.xlsx#` added | | no stop: exit 0, stdout as A5 |

Each stop is exit 3 with the four-line block (`Stop: I2`, the reason above, the ref and detail). One file or folder is "1 file" or "1 sub-folder"; more take "files" and "sub-folders".

## B4. An account with no rows (Anthony's item 3)

Accepted when every file of the account states zero totals (Total Debit and Total Credit 0) and an opening and a closing balance each equal to the account's `opening_balance` in the books profile. Then it is printed as 0 rows with no row checks run, its coverage line is printed as for any account, it takes no part in transfer matching, and it adds no row. Otherwise stop I6. A bank profile that states no totals (Stanbic, Access) cannot meet this, so an account there with no rows stops I6 (**choice B4-1**, set here: the ruling says the files must state zero totals).

Variant V15 (accepted). The register's `own_accounts` gains `{"number": "SYNTH-MP-0004", "name_fragment": "HERON SPARE", "code": "BK4"}`; the books profile `accounts` gains, last, `{"code": "BK4", "ledger": "1040", "name": "Moniepoint spare (synthetic)", "opened": "2024-01-01", "opening_balance": 0, ...}`; `raw/moniepoint/K91-BK4-2024.xlsx` is a Moniepoint file with Account Number `SYNTH-MP-0004`, Currency NGN, Date `01/01/2024 - 31/12/2024`, Opening Balance 0, Closing Balance 0, Total Debit 0, Total Credit 0, the header row, and no row. Exit 0, stdout:

```
Books input from bank statements for the books script: categories from the client's register only; no row edited.
Accounts: 4. Rows: 15.
BK1: 11 rows, 2 files, checks passed 7 of 7, chain ties 0
BK2: 2 rows, 1 file, checks passed 7 of 7, chain ties 0
BK3: 2 rows, 1 file, checks passed 6 of 6, chain ties 0
BK4: 0 rows, 1 file, no row checks run
BK1: statements cover 2024-01-01 to 2024-02-29 (stated ranges of 2 files)
BK2: statements cover 2024-01-01 to 2024-01-31 (stated range of 1 file)
BK3: range not read (stanbic gives no stated range); rows from 2024-02-12 to 2024-02-29; coverage not checked
BK4: statements cover 2024-01-01 to 2024-12-31 (stated range of 1 file)
Not covered: BK1 2024-03-01 to 2024-12-31 (period 2024)
Not covered: BK2 2024-02-01 to 2024-12-31 (period 2024)
Reversal pairs netted: 1 (2 rows)
Own-account transfer pairs: 1 (2 rows)
Categories: bank_fee 3, customer_income 1, drawings 1, funds_held_in 1, funds_held_out 1, own_account_transfer 2, purchases 2, reversed_no_effect 2, uncategorized 2
Unsettled rows (uncategorized): 2
Wrote <out>
```

The rows are the 15 base rows, byte for byte. Downstream (to be checked in the build, not computed here): `books.py` with the V15 profile exits 0 and its `tie_out` has 48 lines, BK4's twelve at 0.00 ledger and statement; `books_report.py` exits 0. If either does not take an account with no rows, the build stops and tells Anthony before changing it.

Variant V15b (stop). As V15, but the BK4 file states Closing Balance 100.00. Exit 3:

```
Stop: I6
Reason: an ingest check failed
Row or input: BK4 check no_rows
Detail: an account with no rows needs files that state zero totals and opening and closing balances equal to the books profile's opening_balance
```

## B5. Register mistakes (Anthony's items 4 and 5)

Every one stops I9 (reason as 1.6), checked after I8 and before `books_categorize` runs, in this order:
1. `rules`, when given, is a list; `category_priority`, when given, is a list of text.
2. Each register rule in order (position n from 1): an object; a non-empty text `name`; a name not used by an earlier register rule. Then the rule as merged over the defaults: a `base` that names a rule, or else a non-empty text `field` and a non-empty text `pattern` that is a valid regular expression; `exclude`, when given, a list of text; `assign`, when given, text; `counterparty`, when given, text.
3. Each `category_priority` name names a rule.
4. Each rule with `assign` is in `category_priority` (default priority when the register gives none).
5. Each rule `field` is a column of the rows (as before).
6. `books_categorize` (as before: unknown category, family rule without counterparty, `side`, a rule cycle).

A position names a rule that has no usable name (`rule <n>`); otherwise the rule's name is named.

| Case | Change to the base register | Row or input | Detail |
|---|---|---|---|
| G1 | `rules` is `{}` | rules | rules is not a list |
| G2 | `category_priority` is `"customer_CUS1"` | category_priority | category_priority is not a list of rule names |
| G3 | rule 2 is the text `"supplier_SUP1"` | rule 2 | the rule is not an object |
| G4 | rule 3 has no `name` | rule 3 | the rule has no name |
| G5 | rule 4's `name` is `customer_CUS1` | rule 4 | the name 'customer_CUS1' is used twice |
| G6 | rule 1's `pattern` is `CUST ONE (SYNTH` | customer_CUS1 | the pattern is not a valid regular expression |
| G7 | rule 2 has no `pattern` | supplier_SUP1 | the rule has no pattern |
| G8 | rule 3 has no `field` | drawings_P1 | the rule has no field |
| G9 | a fifth rule `{"name": "extra_SUP1", "base": "no_such_rule", "assign": "purchases", "counterparty": "SUP1"}`, also last in `category_priority` | extra_SUP1 | the base 'no_such_rule' names no rule |
| G10 | rule 1's `exclude` is `"bank_fee"` | customer_CUS1 | exclude is not a list of rule names |
| G11 | rule 2's `assign` is `5` | supplier_SUP1 | assign is not text |
| G12 | rule 2's `counterparty` is `["SUP1"]` | supplier_SUP1 | counterparty is not text |
| G13 | `category_priority` gains `customer_CUS2` | category_priority | 'customer_CUS2' names no rule |
| G14 | `drawings_P1` taken out of `category_priority` | drawings_P1 | the rule assigns a category but is not in category_priority |
| G15 | no `category_priority` key | customer_CUS1 | the rule assigns a category but is not in category_priority |

G5 (a name used twice by register rules) is set here, **choice B5-1**: the later rule would replace the earlier one silently. A register rule may still reuse a default rule's name to override it, as the template does. G15 follows from item 5: without `category_priority` the default priority applies, and it names no register rule.

No input in the client file or the statements ends in a traceback: anything not caught by a stop or a named input error ends as one stderr line `input error: the inputs could not be read (<error type>)`, exit 1 (**choice B5-2**, set here), naming no file content.

## B6. Anthony's surviving mutants Z04, Z10, Z11

Variant V18 (Z04, an amount that is not finite). The cell Settlement Debit of w2 in `K91-BK2-2024-01.xlsx` holds the text `inf` (the Moniepoint profile reads it as an infinite number). The kobo check splits in two: an amount that is not finite stops first. Exit 3:

```
Stop: I5
Reason: a currency other than NGN, an amount that is not a whole number of kobo, or a date-time that does not read
Row or input: BK2
Detail: an amount is not a finite number
```

I5's reason stands; "not a finite number" is a case of "not a whole number of kobo".

Variant V16 (Z10, file names that sort against their dates). BK1's January file is named `K91-BK1-x-2024-01.xlsx`, so it sorts after `K91-BK1-2024-02.xlsx`. Exit 0, stdout as A5 and the rows as the base, byte for byte: the cover line is `BK1: statements cover 2024-01-01 to 2024-02-29 (stated ranges of 2 files)` and there is no BK1 gap line.

Variant V17 (Z11, the first and third accounts). BK1's February file gains, after r10 in file order:

| # | Date | Type | Ref | Debit | Credit | Before | After | Beneficiary | Source | Narration |
|---|---|---|---|---|---|---|---|---|---|---|
| r10b | 2024-02-25 10:00:00 | TRANSFER | HW-0013 | 1,000.00 | 0 | 89,989.25 | 88,989.25 | SYNTH-ST-0003 | | Own transfer to HERON STANBIC (synthetic) |

r11 then has Before 88,989.25 and After 88,939.25; the February summary has Total Debit 31,050.00 and Closing Balance 88,939.25. BK3's Stanbic file gains, between s1 and s2, `2024-02-25`, credit 1,000.00, "Own transfer from HERON MAIN (synthetic)", balance 8,500.00; s2's balance is 8,450.00 and the row-1 cell reads `Closing Balance : 8,450.00`. Neither BK2 row names BK1's or BK3's number or name fragment in this way, so only the BK1 and BK3 pairing finds the candidate. Hash string: `2024-02-25 10:00:00|1000.00|0.00|88989.25|HW-0013|Own transfer to HERON STANBIC (synthetic)`, h `759561f5`. Exit 3:

```
Stop: I8
Reason: an own-account transfer candidate is not confirmed, or one row is in two pairs
Row or input: BK1-20240225-01-759561f5
Detail: no counterpart with the same date-time and amount
```

Anthony's equivalents, accepted 2026-12-01, go to `EQUIVALENT` in `mutate_b9.py`: Z06 (`b < cursor or` dropped from the coverage loop), Z08 (the period label from the start date), Z09 (the gap test written as an overlap). Z04, Z10 and Z11 go to `MUTANTS`.

## B7. Open item kept

A4-1 (Stanbic, GTBank and Access give no stated range) stays open, as ruled.
