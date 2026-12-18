"""B9 tests for the categorize.py change: the B6 and B7 categories from register rules, and the "side" key.

Expected values come from categorize-rules-expected.md (sha256 pinned): the register of section 2, rows C1 to C9
and stops R1 and R2 of section 3. Invented rows only.

    python -B test_categorize_b9.py
    CATEGORIZE_DIR=<folder with a categorize.py> python -B test_categorize_b9.py
"""
import copy
import hashlib
import json
import os
import re
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
DEFAULT = HERE if (HERE / "categorize.py").is_file() else PLUGIN / "scripts"
TARGET = Path(os.environ.get("CATEGORIZE_DIR", DEFAULT)).resolve()
HAND_DIR = PLUGIN / "evals" / "books" / "hand"
HAND_DIR = HAND_DIR if (HAND_DIR / "categorize-rules-expected.md").is_file() else HERE
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import categorize as cz  # noqa: E402

HAND = (HAND_DIR / "categorize-rules-expected.md").read_text(encoding="utf-8")
assert hashlib.sha256(HAND.encode("utf-8")).hexdigest() == \
    "773469cfbdc22f215908ef246c9b8b90601650d1e22a6c0d00232a6ad94bf064", "categorize-rules-expected.md changed"
REGISTER = json.loads(re.findall(r"```json\n(.*?)\n```", HAND, re.S)[0])


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def hand_rows():
    block = HAND.split("## 3.")[1]
    lines = [cells(l) for l in block.split("\n") if re.match(r"\| C\d ", l)]
    return lines


def frame(rows):
    return pd.DataFrame({
        "id": [r[0] for r in rows], "account": ["BK1"] * len(rows),
        "trans_date": pd.to_datetime([r[1] for r in rows]), "remarks": [r[2] for r in rows],
        "beneficiary": [r[3] for r in rows], "source": [r[4] for r in rows],
        "debit": [float(r[5]) for r in rows], "credit": [float(r[6]) for r in rows]})


def none(x):
    return None if x is None or (not isinstance(x, str) and pd.isna(x)) else x


class HandRows(unittest.TestCase):
    def test_c1_to_c9(self):
        rows = hand_rows()
        self.assertEqual([r[0] for r in rows], [f"C{i}" for i in range(1, 10)])
        out = cz.books_categorize(frame(rows), REGISTER)
        got = [(i, c, none(p)) for i, c, p in zip(out["id"], out["category"], out["counterparty"])]
        want = [(r[0], r[7], None if r[8] == "null" else r[8]) for r in rows]
        self.assertEqual(got, want)

    def test_r1_side_both(self):
        reg = copy.deepcopy(REGISTER)
        reg["rules"][0]["side"] = "both"
        with self.assertRaises(ValueError) as cm:
            cz.books_categorize(frame(hand_rows()), reg)
        self.assertEqual(str(cm.exception), "Rule 'capital_OWN' has side 'both'; use credit or debit")

    def test_r2_unknown(self):
        reg = copy.deepcopy(REGISTER)
        reg["rules"][3]["assign"] = "gift"
        with self.assertRaises(ValueError) as cm:
            cz.books_categorize(frame(hand_rows()), reg)
        self.assertEqual(str(cm.exception), "Rule 'gift_FRD1' assigns unknown category 'gift'")

    def test_hand_rows_without_side(self):
        """C2, C4 and C8 name their counterparty in the column their rule does not read, so they stay unsettled
        with or without "side" (finding F1 of the phase 2 report; the hand file's reasons say otherwise)."""
        reg = copy.deepcopy(REGISTER)
        for r in reg["rules"]:
            del r["side"]
        out = cz.books_categorize(frame(hand_rows()), reg)
        self.assertEqual(out["category"].tolist(), [r[7] for r in hand_rows()])


ERRATUM = (HAND_DIR / "categorize-rules-expected-erratum.md").read_text(encoding="utf-8")
assert hashlib.sha256(ERRATUM.encode("utf-8")).hexdigest() == \
    "e8a234e3f96f03724bdec77ec8544bc6e13dea49443b429bd653e28bcb1b886d", "categorize-rules-expected-erratum.md changed"


class Erratum(unittest.TestCase):
    """categorize-rules-expected-erratum.md E2: rows D1 to D6 with and without side."""

    def rows(self):
        return [cells(l) for l in ERRATUM.split("## E2.")[1].split("\n") if re.match(r"\| D\d ", l)]

    def run_rows(self, register):
        rows = self.rows()
        df = frame([(r[0], r[1], r[2], "", "", r[3], r[4]) for r in rows])
        df["account"] = "BK3"
        out = cz.books_categorize(df, register)
        return [(c, none(p)) for c, p in zip(out["category"], out["counterparty"])]

    def test_with_side(self):
        reg = json.loads(re.findall(r"```json\n(.*?)\n```", ERRATUM, re.S)[0])
        rows = self.rows()
        self.assertEqual([r[0] for r in rows], [f"D{i}" for i in range(1, 7)])
        self.assertEqual(self.run_rows(reg), [(r[5], None if r[6] == "null" else r[6]) for r in rows])

    def test_without_side(self):
        reg = json.loads(re.findall(r"```json\n(.*?)\n```", ERRATUM, re.S)[0])
        for r in reg["rules"]:
            del r["side"]
        rows = self.rows()
        self.assertEqual(self.run_rows(reg), [(r[7], None if r[8] == "null" else r[8]) for r in rows])

    def test_side_changes_three_rows(self):
        rows = self.rows()
        self.assertEqual([r[0] for r in rows if (r[5], r[6]) != (r[7], r[8])], ["D2", "D4", "D6"])


class Change(unittest.TestCase):
    ROWS = [("X1", "2025-01-01 10:00:00", "in", "", "PAYER SYNTH", "0", "100"),
            ("X2", "2025-01-02 10:00:00", "out", "PAYER SYNTH", "", "40", "0")]

    def test_five_categories_assignable(self):
        for cat in ("capital_introduced", "partnership_drawing", "dividend_received", "gift_given",
                    "share_capital"):
            self.assertIn(cat, cz.ASSIGNABLE)
            reg = {"rules": [{"name": "r", "field": "source", "pattern": "PAYER", "assign": cat}],
                   "category_priority": ["r"]}
            out = cz.books_categorize(frame(self.ROWS), reg)
            self.assertEqual(out["category"].tolist(), [cat, "uncategorized"])

    def test_not_assignable_still(self):
        for cat in ("own_account_transfer", "reversed_no_effect", "uncategorized", "gift"):
            self.assertNotIn(cat, cz.ASSIGNABLE)

    def test_side_debit_and_credit(self):
        for side, want in (("debit", ["uncategorized", "gift_given"]), ("credit", ["gift_given", "uncategorized"])):
            reg = {"rules": [{"name": "r", "field": "remarks", "pattern": "in|out", "assign": "gift_given",
                              "side": side}], "category_priority": ["r"]}
            self.assertEqual(cz.books_categorize(frame(self.ROWS), reg)["category"].tolist(), want)

    def test_side_on_a_base_rule_and_in_categorize(self):
        reg = {"rules": [{"name": "h", "field": "remarks", "pattern": "in|out", "category": False},
                         {"name": "r", "base": "h", "side": "credit", "assign": "customer_income"}],
               "category_priority": ["r"]}
        self.assertEqual(cz.books_categorize(frame(self.ROWS), reg)["category"].tolist(),
                         ["customer_income", "uncategorized"])
        cat, masks = cz.categorize(frame(self.ROWS), reg)
        self.assertEqual(cat.tolist(), ["customer_income", "uncategorized"])
        self.assertEqual(masks["r"].tolist(), [True, False])

    def test_side_restricts_an_exclude(self):
        reg = {"rules": [{"name": "credit_only", "field": "remarks", "pattern": "in|out", "side": "credit",
                          "category": False},
                         {"name": "r", "field": "remarks", "pattern": "in|out", "exclude": ["credit_only"],
                          "assign": "other_expense"}],
               "category_priority": ["r"]}
        self.assertEqual(cz.books_categorize(frame(self.ROWS), reg)["category"].tolist(),
                         ["uncategorized", "other_expense"])

    def test_bad_side_in_categorize(self):
        reg = {"rules": [{"name": "r", "field": "remarks", "pattern": "in", "side": "Credit"}],
               "category_priority": ["r"]}
        with self.assertRaises(ValueError) as cm:
            cz.categorize(frame(self.ROWS), reg)
        self.assertEqual(str(cm.exception), "Rule 'r' has side 'Credit'; use credit or debit")

    def test_no_side_key_unchanged(self):
        reg = {"rules": [{"name": "r", "field": "remarks", "pattern": "in|out", "assign": "other_expense"}],
               "category_priority": ["r"]}
        self.assertEqual(cz.books_categorize(frame(self.ROWS), reg)["category"].tolist(),
                         ["other_expense", "other_expense"])


if __name__ == "__main__":
    unittest.main()
