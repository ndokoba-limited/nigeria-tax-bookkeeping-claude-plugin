"""Baseline tests for categorize.py as it stood before Step 5.5 (invented rows).

The plugin had no test of its own for categorize.py, so these pin the
behaviour read from the current file (sha256 f0126a4e...). They must pass
against the current plugin file and against the B1 draft unchanged.

    python -B test_categorize_baseline.py            # the plugin's scripts/categorize.py (default)
    CATEGORIZE_DIR=<folder> python -B test_categorize_baseline.py   # another copy of categorize.py
"""
import os
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[2] / "ng-finance" / "scripts"
TARGET = Path(os.environ.get("CATEGORIZE_DIR", SCRIPTS)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import categorize as cz  # noqa: E402
from reversal_netting import check_reversal_netting  # noqa: E402


def frame(remarks, **cols):
    n = len(remarks)
    data = {"remarks": remarks, "beneficiary": [""] * n, "source": [""] * n,
            "debit": [1.0] * n, "credit": [0.0] * n, "trans_date": ["2024-01-01 10:00:00"] * n,
            "reference": [f"REF{i}" for i in range(n)]}
    data.update(cols)
    return pd.DataFrame(data)


REGISTER = {
    "rules": [
        {"name": "family_named_counterparty", "field": "remarks", "pattern": "OKAFOR|ADA",
         "exclude": ["capital_investment_keyword"]},
        {"name": "personal_household_narration", "field": "remarks", "pattern": "rice|garri",
         "exclude": ["capital_investment_keyword", "family_named_counterparty"]},
    ],
    "category_priority": ["refund_unmatched", "capital_investment_keyword", "family_named_counterparty",
                          "personal_household_narration", "bank_fee", "pos_purchase_expense"],
}


class Defaults(unittest.TestCase):
    def test_default_rules(self):
        rows = ["POS purchase at SHOP ONE", "POS purchase ACME INVESTMENTS", "Value Added Tax on transfer",
                "Refund of stamp duty", "capital injection", "Stamp duty", "school fees", "Refund capital",
                "ATM transfer at MAIN ST", "SMS alert charge"]
        want = ["pos_purchase_expense", "pos_purchase_expense", "bank_fee", "refund_unmatched",
                "capital_investment_keyword", "bank_fee", "uncategorized", "capital_investment_keyword",
                "pos_purchase_expense", "bank_fee"]
        cat, masks = cz.categorize(frame(rows))
        self.assertEqual(list(cat), want)
        self.assertTrue({"pos_terminal", "capital_investment_keyword", "refund_unmatched", "bank_fee",
                         "pos_purchase_expense"} <= set(masks))

    def test_merge_rules_one_argument(self):
        rules, priority = cz.merge_rules({})
        self.assertEqual(priority, cz.DEFAULT_PRIORITY)
        self.assertEqual(set(rules), {r["name"] for r in cz.DEFAULT_RULES})


class Register(unittest.TestCase):
    def test_template_style_register(self):
        rows = ["Transfer to ADA OKAFOR", "ADA capital contribution", "bag of rice", "rice for ADA",
                "POS purchase rice", "Value added tax", "ADA stamp duty"]
        want = ["family_named_counterparty", "capital_investment_keyword", "personal_household_narration",
                "family_named_counterparty", "personal_household_narration", "bank_fee",
                "family_named_counterparty"]
        cat, _ = cz.categorize(frame(rows), REGISTER)
        self.assertEqual(list(cat), want)

    def test_register_overrides_default_by_name(self):
        reg = {"rules": [{"name": "bank_fee", "pattern": "sms alert charge"}]}
        cat, _ = cz.categorize(frame(["Value added tax", "SMS alert charge"]), reg)
        self.assertEqual(list(cat), ["uncategorized", "bank_fee"])

    def test_rule_cycle(self):
        reg = {"rules": [{"name": "a", "base": "b"}, {"name": "b", "base": "a"}], "category_priority": ["a"]}
        with self.assertRaisesRegex(ValueError, "Rule cycle"):
            cz.categorize(frame(["x"]), reg)


class Reversals(unittest.TestCase):
    def test_reversed_rows_last(self):
        df = frame(["Value added tax", "Value added tax reversal", "Stamp duty"],
                   debit=[50.0, 0.0, 50.0], credit=[0.0, 50.0, 0.0],
                   reference=["R1", "R1_RVSL", "R2"],
                   trans_date=["2024-01-01 10:00:00", "2024-01-01 11:00:00", "2024-01-02 10:00:00"])
        result = check_reversal_netting(df)
        cat, masks = cz.categorize(df, None, result)
        self.assertEqual(list(cat), ["reversed_no_effect", "reversed_no_effect", "bank_fee"])
        self.assertEqual(list(masks["reversed_no_effect"]), [True, True, False])


class Breakdown(unittest.TestCase):
    def test_breakdown(self):
        df = frame(["a", "b", "c"], debit=[50.0, 3.75, 0.0], credit=[0.0, 0.0, 1000.0])
        cat = pd.Series(["bank_fee", "bank_fee", "uncategorized"])
        self.assertEqual(cz.breakdown(df, cat), {
            "bank_fee": {"txns": 2, "debit": 53.75, "credit": 0.0},
            "uncategorized": {"txns": 1, "debit": 0.0, "credit": 1000.0},
        })


class InternalTransfers(unittest.TestCase):
    def test_confirmed_and_ambiguous(self):
        a = pd.DataFrame({
            "remarks": ["Transfer to self", "pay", "to MY WALLET", "pay"],
            "beneficiary": ["2222", "OTHER", "", "2222"],
            "source": ["1111"] * 4,
            "debit": [1000.0, 10.0, 500.0, 700.0], "credit": [0.0] * 4,
            "trans_date": ["2024-01-01 10:00:00", "2024-01-02 10:00:00", "2024-01-03 10:00:00",
                           "2024-01-04 10:00:00"],
        })
        b = pd.DataFrame({
            "remarks": ["Transfer from self", "pay"],
            "beneficiary": ["2222", "2222"],
            "source": ["1111", "1111"],
            "debit": [0.0, 0.0], "credit": [1000.0, 700.0],
            "trans_date": ["2024-01-01 10:00:00", "2024-01-04 10:00:00"],
        })
        ids_a = {"number": "1111", "name_fragment": "MY BANK"}
        ids_b = {"number": "2222", "name_fragment": "MY WALLET"}
        confirmed, ambiguous = cz.find_internal_transfers(a, b, ids_a, ids_b, "transfer")
        self.assertEqual(confirmed, [{"row_a": 0, "row_b": 0, "amount": 1000.0}])
        self.assertEqual(ambiguous, [
            {"row_a": 2, "reason": "no counterpart with same time and amount"},
            {"row_a": 3, "row_b": 1, "amount": 700.0,
             "reason": "cross-reference found but narration does not read as a transfer"},
        ])


if __name__ == "__main__":
    print(f"categorize.py under test: {TARGET / 'categorize.py'}")
    unittest.main(verbosity=1)
