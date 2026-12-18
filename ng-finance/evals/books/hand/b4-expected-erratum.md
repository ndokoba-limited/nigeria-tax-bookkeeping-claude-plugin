# Erratum to b4-expected.md (Step 5.5, job B4)

Written by hand by Claude on 2026-11-26, after the first test run of `books_partners.py`, against `b4-expected.md` sha256 6b5ec4a5a6a444e835b73420574adaf05fa99ca08bdf5284b1c02c3707751f37. That file is not changed. This erratum overrides one line of it and nothing else.

## E1. Section 6 (variant VL), summary line

`b4-expected.md` section 6 gives `Partners: P1, P2. Periods: 5. Rounding lines: 1 in profit shares, 4 in current accounts.` That count is a hand error. The expected markdown in the same section has two profit-share rounding lines: 2023 (0.01, the loss at a half kobo) and 2027 (-0.01, as K95). The correct line is:

Summary: `Partners: P1, P2. Periods: 5. Rounding lines: 2 in profit shares, 4 in current accounts.`

The current-account count (4: P1 and P2 in 2024 and 2027) is unchanged. No figure, table or rule in `b4-expected.md` changes.

Found by: `test_books_partners.py` Markdown.test_summary_lines, first run. The script's markdown for VL matched section 6 byte for byte; only the count in the summary line differed.
