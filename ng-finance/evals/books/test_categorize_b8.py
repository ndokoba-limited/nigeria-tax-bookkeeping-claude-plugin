"""B8 tests for categorize.py: the five rules the first run of mutate_categorize.py found untested (invented rows).

Cases: b8-expected-addendum-2.md K1 to K5 (pinned below).

    python -B test_categorize_b8.py      # CATEGORIZE_DIR=<folder> picks the categorize.py under test
"""
import hashlib
import os
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SCRIPTS = ROOT / "ng-finance" / "scripts"
TARGET = Path(os.environ.get("CATEGORIZE_DIR", SCRIPTS)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import categorize as cz  # noqa: E402

ADD2 = next(p for p in (HERE / "b8-expected-addendum-2.md", HERE / "hand" / "b8-expected-addendum-2.md") if p.is_file())
ADD2_SHA256 = "244d3c387098f99a79a1a4161bef34f3b575024570b761c620e5fef0d9eec8a4"
ERR = next(p for p in (HERE / "b8-expected-addendum-2-erratum.md", HERE / "hand" / "b8-expected-addendum-2-erratum.md")
           if p.is_file())
ERR_SHA256 = "c2c9cc0837f8d8b49a12fad3d092f5c15208dabc6cc7da84ce8556970e72f557"


def frame(remarks):
    n = len(remarks)
    return pd.DataFrame({"remarks": remarks, "beneficiary": [""] * n, "source": [""] * n, "debit": [1.0] * n,
                         "credit": [0.0] * n, "trans_date": ["2024-01-01 10:00:00"] * n,
                         "reference": [f"REF{i}" for i in range(n)]})


class Addendum2(unittest.TestCase):
    def test_pin(self):
        self.assertEqual(hashlib.sha256(ADD2.read_bytes()).hexdigest(), ADD2_SHA256)

    def test_k1_base_mask_copied(self):
        reg = {"rules": [{"name": "R", "field": "remarks", "pattern": "purchase", "exclude": ["pos_terminal"]}],
               "category_priority": ["R"]}
        cat, masks = cz.categorize(frame(["POS purchase refund"]), reg)
        self.assertEqual(list(cat), ["uncategorized"])
        self.assertEqual(list(masks["pos_terminal"]), [True])

    def test_k2_missing_value_is_empty(self):                # with the addendum 2 erratum E1: a NaN cell
        self.assertEqual(hashlib.sha256(ERR.read_bytes()).hexdigest(), ERR_SHA256)
        reg = {"rules": [{"name": "N", "field": "remarks", "pattern": "nan"}], "category_priority": ["N"]}
        cat, _ = cz.categorize(frame([None, float("nan"), "banana"]), reg)
        self.assertEqual(list(cat), ["uncategorized", "uncategorized", "N"])

    def test_k3_helper_never_assigned(self):
        cat, _ = cz.categorize(frame(["POS purchase at SHOP ONE"]), {"category_priority": ["pos_terminal"]})
        self.assertEqual(list(cat), ["uncategorized"])

    def test_k4_pairs_numbered_by_earliest_row(self):
        when = "2024-03-01 10:00:00"
        df = pd.DataFrame([{"id": rid, "account": acct, "trans_date": when, "remarks": "transfer", "beneficiary": "",
                            "source": "", "debit": dr, "credit": cr, "reference": f"REF-{rid}"}
                           for rid, acct, dr, cr in (("A1", "BK1", 100.0, 0.0), ("Z9", "BK2", 0.0, 100.0),
                                                     ("B1", "BK1", 50.0, 0.0), ("C1", "BK2", 0.0, 50.0))])
        out = cz.books_categorize(df, {}, transfer_pairs=[("B1", "C1"), ("A1", "Z9")])
        self.assertEqual(list(out["transfer_pair"]), ["T1", "T1", "T2", "T2"])

    def test_k5_amount_tolerance(self):
        ids_a = {"number": "1111", "name_fragment": "MY BANK"}
        ids_b = {"number": "2222", "name_fragment": "MY WALLET"}
        a = pd.DataFrame({"remarks": ["Transfer to self"], "beneficiary": ["2222"], "source": ["1111"],
                          "debit": [1000.0], "credit": [0.0], "trans_date": ["2024-01-01 10:00:00"]})

        def b(credit):
            return pd.DataFrame({"remarks": ["Transfer from self"], "beneficiary": ["2222"], "source": ["1111"],
                                 "debit": [0.0], "credit": [credit], "trans_date": ["2024-01-01 10:00:00"]})
        self.assertEqual(cz.find_internal_transfers(a, b(1000.50), ids_a, ids_b, "transfer"),
                         ([], [{"row_a": 0, "reason": "no counterpart with same time and amount"}]))
        self.assertEqual(cz.find_internal_transfers(a, b(1000.01), ids_a, ids_b, "transfer"),
                         ([{"row_a": 0, "row_b": 0, "amount": 1000.0}], []))


if __name__ == "__main__":
    print(f"categorize.py under test: {TARGET / 'categorize.py'}")
    unittest.main(verbosity=1)
