# Addendum 2 to individual-expected.md (Step 5.5, job B7): gaps found during phase 2

Written by hand by Claude on 2026-11-27, during phase 2, before the test edits that depend on it. No script was run to produce any value here. `individual-expected.md` (6d151d50) and its addendum (adf87607) are not changed; this file adds to them.

## Q1. The two profile-only tests of section 26 also need a loan purpose

Section 26 was written before the ruling on choice 14. Under addendum P1.1, an individual's loan without `purpose` stops B1. K95's loan L1 has no `purpose`, so K95's profile relabelled `individual` still stops B1 (`books_profile.loans[1].purpose`) after its `drawings_partner` keys are removed. The first suite run on the review code showed it in exactly these two tests and nowhere else.

Change, in addition to section 26, in both tests: before `assertIsNone(check_profile(p))`, each loan gets `"purpose": "business"`.

| File | Test |
|---|---|
| `test_books_profile.py` (e27cc62a) | `Profile.test_partners_only_for_a_partnership` (class `Stops`) |
| `test_books_company.py` (f4190344) | `test_profile_partners_and_directors` |

No other line changes. The count of earlier test functions changed stays seven.

## Q2. Unknown counterparty on an individual's row (set here)

For a partnership the B4 detail is `counterparty 'X' is not in books_profile.counterparties or partners`, and for a company `... or directors`. An individual has neither, so the detail is `counterparty 'X' is not in books_profile.counterparties`.

| Case | Change | Expected |
|---|---|---|
| W18 | K93-153 counterparty `GFT9` | B4, ref `K93-153`, detail `counterparty 'GFT9' is not in books_profile.counterparties` |

## Q3. `books_partners.py` needs no change

Its entity check already refuses any entity other than a partnership with `input error: entity <entity>: the partner report is for a partnership` (24.5). The file stays at its placed hash.

## Q4. Income by source in the B3 report: no dividend line without a dividend (set here)

The section 14 table puts both periods side by side, so 2024 shows `Dividends received: DIV1 0.00`. Per period, the B3 section and statement part 4 print one line per dividend payer with a row in the period (23.3), so the 2024 B3 table has no dividend line. Figures are unchanged.
