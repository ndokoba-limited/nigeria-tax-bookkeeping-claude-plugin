# Erratum to b8-expected-addendum-2.md (Step 5.5, job B8)

Logged 2026-11-30 before the test change, found by the counted run of `mutate_categorize.py` (C08 still survived). `b8-expected-addendum-2.md` (244d3c38) is not edited.

E1 (K2). In a pandas text column, a `None` cell turns into the text `None` under `astype(str)`, not `nan`, so the K2 row with remarks `None` cannot show whether missing values are emptied first. The case is a NaN cell, as pandas gives for a missing cell read from a file: rows with remarks `float("nan")` and `banana`, the same register (`N`, pattern `nan`, priority `["N"]`). Expected: `["uncategorized", "N"]`. The `None` row stays in the test as a second row: `[None, float("nan"), "banana"]` gives `["uncategorized", "uncategorized", "N"]`.
