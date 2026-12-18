"""B1 tests for books_categorize and "assign" in the categorize.py draft.

Invented rows only. The K95 test runs the categoriser on the K95 fixture's
rows with their category, counterparty and transfer_pair removed, and checks
it gives back exactly the fixture's values (the B0 hand oracle's input).
NaN and None both mean "no value" in that comparison: pandas 2 and 3 differ
in which one a missing JSON null becomes.

Run by Claude on Python 3.12.9 with pandas 2.2.3 (2026-11-05). Anthony
reported the earlier NaN-against-NaN failure on pandas 3.0.5.

    python -B test_categorize_books.py
    CATEGORIZE_DIR=<folder with a categorize.py> python -B test_categorize_books.py
"""
import json
import os
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2] / "ng-finance"
TARGET = Path(os.environ.get("CATEGORIZE_DIR", HERE)).resolve()
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import categorize as cz  # noqa: E402
from reversal_netting import check_reversal_netting, reversed_row_index  # noqa: E402

FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
BOOKS_FIELDS = ["category", "counterparty", "transfer_pair"]


def value(x):
    """None for any "no value" (None, NaN, pd.NA); the value itself otherwise."""
    return None if x is None or (not isinstance(x, str) and pd.isna(x)) else x


def frame(rows):
    """rows: (id, account, trans_date, remarks, debit, credit[, beneficiary, source])."""
    out = []
    for r in rows:
        rid, acct, when, remarks, debit, credit = r[:6]
        ben, src = (r[6], r[7]) if len(r) > 6 else ("", "")
        out.append({"id": rid, "account": acct, "trans_date": when, "remarks": remarks, "beneficiary": ben,
                    "source": src, "debit": debit, "credit": credit, "reference": f"REF-{rid}"})
    return pd.DataFrame(out)


def rule(name, field, pattern, assign, party=None):
    r = {"name": name, "field": field, "pattern": pattern, "assign": assign}
    if party:
        r["counterparty"] = party
    return r


K95_RULES = [
    rule("cus1", "source", "SYNTH-CUS1", "customer_income", "CUS1"),
    rule("cus2", "source", "SYNTH-CUS2", "customer_income", "CUS2"),
    rule("market", "remarks", "Market stall", "customer_income"),
    rule("sup1", "beneficiary", "SYNTH-SUP1", "purchases", "SUP1"),
    rule("loom", "remarks", "Loom purchase", "fixed_asset_purchase", "SUP1"),
    rule("dye", "remarks", "Dye and beads", "purchases"),
    rule("sup2_rent", "beneficiary", "SYNTH-SUP2", "rent", "SUP2"),
    rule("sup2_pos", "remarks", "POS purchase SUP2", "pos_purchase_expense", "SUP2"),
    rule("lnd_in", "remarks", "Loan disbursement LND1", "loan_received", "LND1"),
    rule("lnd_out", "remarks", "Loan repayment LND1", "loan_repayment", "LND1"),
    rule("fam1_in", "source", "SYNTH-FAM1", "family", "FAM1"),
    rule("fam1_out", "beneficiary", "SYNTH-FAM1", "family", "FAM1"),
    rule("fam2", "beneficiary", "SYNTH-FAM2", "family", "FAM2"),
    rule("drw_p1", "remarks", "Drawings P1", "drawings", "P1"),
    rule("drw_p2", "remarks", "Drawings P2", "drawings", "P2"),
    rule("prof", "remarks", "Bookkeeping fee", "professional_fees"),
    rule("other", "remarks", "Packaging", "other_expense"),
    rule("wages", "remarks", "Weaver wages", "wages"),
    rule("fare", "remarks", "Bus fare", "transport"),
    rule("power", "remarks", "Electricity token", "utilities"),
]
K95_REGISTER = {
    "rules": K95_RULES,
    "category_priority": cz.DEFAULT_PRIORITY + [r["name"] for r in K95_RULES],
    "own_accounts": [{"number": "SYNTH-BK1", "name_fragment": "SYNTH-BK1"},
                     {"number": "SYNTH-BK2", "name_fragment": "SYNTH-BK2"}],
    "transfer_pattern": "own wallet|own bank account",
}


class K95RoundTrip(unittest.TestCase):
    def test_categoriser_gives_back_the_fixture(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        full = pd.DataFrame(fixture["rows"])
        df = full.drop(columns=BOOKS_FIELDS)
        bk1, bk2 = df[df["account"] == "BK1"], df[df["account"] == "BK2"]
        own1, own2 = K95_REGISTER["own_accounts"]
        confirmed, ambiguous = cz.find_internal_transfers(bk1, bk2, own1, own2, K95_REGISTER["transfer_pattern"])
        self.assertEqual(ambiguous, [])
        pairs = [(df.at[c["row_a"], "id"], df.at[c["row_b"], "id"]) for c in confirmed]
        self.assertEqual(sorted(pairs), [("K95-009", "K95-051"), ("K95-112", "K95-151")])
        rev = check_reversal_netting(bk1)
        self.assertTrue(rev["passed"])
        reversed_ids = sorted(df.at[i, "id"] for i in reversed_row_index(rev))
        self.assertEqual(reversed_ids, ["K95-018", "K95-019"])
        got = cz.books_categorize(df, K95_REGISTER, pairs, reversed_ids)
        self.assertEqual(list(got["id"]), list(full["id"]))
        mismatches = [(g["id"], f, value(g[f]), value(w[f]))
                      for (_, g), (_, w) in zip(got.iterrows(), full.iterrows())
                      for f in BOOKS_FIELDS if value(g[f]) != value(w[f])]
        self.assertEqual(mismatches, [])
        self.assertEqual(len(got), 59)


class Assign(unittest.TestCase):
    def test_categorize_honours_assign(self):
        reg = {"rules": [rule("cus", "source", "C1", "customer_income")], "category_priority": ["cus"]}
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "sale", 0, 100, "", "C1")])
        cat, _ = cz.categorize(df, reg)
        self.assertEqual(list(cat), ["customer_income"])

    def test_counterparty_follows_the_winning_rule(self):
        reg = {"rules": [rule("a", "remarks", "yarn", "purchases", "SUP1"),
                         rule("b", "remarks", "yarn special", "purchases")],
               "category_priority": ["a", "b"]}
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "yarn", 10, 0),
                    ("X2", "BK1", "2024-01-01 11:00:00", "yarn special", 10, 0)])
        got = cz.books_categorize(df, reg)
        self.assertEqual(list(got["counterparty"]), ["SUP1", None])

    def test_unknown_assign(self):
        reg = {"rules": [rule("a", "remarks", "x", "sales")], "category_priority": ["a"]}
        with self.assertRaisesRegex(ValueError, "unknown category 'sales'"):
            cz.books_categorize(frame([("X1", "BK1", "2024-01-01 10:00:00", "x", 1, 0)]), reg)

    def test_transfer_cannot_be_assigned(self):
        reg = {"rules": [rule("a", "remarks", "x", "own_account_transfer")], "category_priority": ["a"]}
        with self.assertRaisesRegex(ValueError, "unknown category 'own_account_transfer'"):
            cz.books_categorize(frame([("X1", "BK1", "2024-01-01 10:00:00", "x", 1, 0)]), reg)

    def test_family_rule_needs_counterparty(self):
        reg = {"rules": [rule("a", "remarks", "x", "family")], "category_priority": ["a"]}
        with self.assertRaisesRegex(ValueError, "has no counterparty"):
            cz.books_categorize(frame([("X1", "BK1", "2024-01-01 10:00:00", "x", 1, 0)]), reg)


class Family(unittest.TestCase):
    REG = {"rules": [rule("f1", "remarks", "FAMA", "family", "FAM1"),
                     rule("f2", "remarks", "FAMB", "family", "FAM2")],
           "category_priority": ["f1", "f2"]}

    def test_side_and_held_balance(self):
        df = frame([
            ("X1", "BK1", "2024-01-01 10:00:00", "FAMA out", 500, 0),    # nothing held: support
            ("X2", "BK2", "2024-01-02 10:00:00", "FAMA in", 0, 1000),    # held 1000
            ("X3", "BK1", "2024-01-03 10:00:00", "FAMA out", 1500, 0),   # held: out (books split the excess)
            ("X4", "BK1", "2024-01-04 10:00:00", "FAMA out", 100, 0),    # held now 0: support
            ("X5", "BK1", "2024-01-02 09:00:00", "FAMB out", 100, 0),    # FAM2 has its own balance
        ])
        got = cz.books_categorize(df, self.REG)
        self.assertEqual(list(got["category"]),
                         ["family_support", "funds_held_in", "funds_held_out", "family_support", "family_support"])
        self.assertEqual(list(got["counterparty"]), ["FAM1", "FAM1", "FAM1", "FAM1", "FAM2"])

    def test_date_order_not_row_order(self):
        df = frame([("X1", "BK1", "2024-02-01 10:00:00", "FAMA out", 100, 0),
                    ("X2", "BK1", "2024-01-01 10:00:00", "FAMA in", 0, 100)])
        got = cz.books_categorize(df, self.REG)
        self.assertEqual(list(got["category"]), ["funds_held_out", "funds_held_in"])

    def test_partial_out_leaves_balance(self):
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "FAMA in", 0, 100),
                    ("X2", "BK1", "2024-01-02 10:00:00", "FAMA out", 40, 0),
                    ("X3", "BK1", "2024-01-03 10:00:00", "FAMA out", 60.01, 0),
                    ("X4", "BK1", "2024-01-04 10:00:00", "FAMA out", 1, 0)])
        got = cz.books_categorize(df, self.REG)
        self.assertEqual(list(got["category"]),
                         ["funds_held_in", "funds_held_out", "funds_held_out", "family_support"])

    def test_reversed_family_rows_hold_nothing(self):
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "FAMA in", 0, 100),
                    ("X2", "BK1", "2024-01-02 10:00:00", "FAMA out", 100, 0)])
        got = cz.books_categorize(df, self.REG, reversed_ids=["X1"])
        self.assertEqual(list(got["category"]), ["reversed_no_effect", "family_support"])
        self.assertEqual(list(got["counterparty"]), [None, "FAM1"])


class PairsAndReversals(unittest.TestCase):
    def test_pairs_numbered_by_date_and_override_rules(self):
        reg = {"rules": [rule("a", "remarks", "move", "purchases", "SUP1")], "category_priority": ["a"]}
        df = frame([("X1", "BK1", "2024-03-01 10:00:00", "move", 5, 0),
                    ("X2", "BK2", "2024-03-01 10:00:00", "move", 0, 5),
                    ("X3", "BK1", "2024-01-01 10:00:00", "move", 7, 0),
                    ("X4", "BK2", "2024-01-01 10:00:00", "move", 0, 7)])
        got = cz.books_categorize(df, reg, transfer_pairs=[("X1", "X2"), ("X3", "X4")])
        self.assertEqual(list(got["category"]), ["own_account_transfer"] * 4)
        self.assertEqual(list(got["transfer_pair"]), ["T2", "T2", "T1", "T1"])
        self.assertEqual(list(got["counterparty"]), [None] * 4)

    def test_unknown_ids(self):
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "a", 1, 0)])
        with self.assertRaisesRegex(ValueError, "'X9' is not in the rows"):
            cz.books_categorize(df, transfer_pairs=[("X1", "X9")])
        with self.assertRaisesRegex(ValueError, "'X8' is not in the rows"):
            cz.books_categorize(df, reversed_ids=["X8"])

    def test_reversed_wins_over_transfer_pair(self):
        # A row both paired by check #5 and netted as a reversal: the reversal
        # wins and the row keeps no pair id. Its former partner is left alone
        # with the pair id, so the books stop B5 (a pair must be exactly two rows).
        df = frame([("X1", "BK1", "2024-01-01 10:00:00", "move", 5, 0),
                    ("X2", "BK2", "2024-01-01 10:00:00", "move", 0, 5)])
        got = cz.books_categorize(df, transfer_pairs=[("X1", "X2")], reversed_ids=["X1"])
        self.assertEqual(list(got["category"]), ["reversed_no_effect", "own_account_transfer"])
        self.assertEqual(list(got["transfer_pair"]), [None, "T1"])
        self.assertEqual(list(got["counterparty"]), [None, None])


class NoBooksDefaults(unittest.TestCase):
    ROWS = [("X1", "BK1", "2024-01-01 10:00:00", "Shop rent March", 1, 0),
            ("X2", "BK1", "2024-01-01 10:01:00", "Bus fare", 1, 0),
            ("X3", "BK1", "2024-01-01 10:02:00", "Electricity token", 1, 0),
            ("X4", "BK1", "2024-01-01 10:03:00", "September wages", 1, 0),
            ("X5", "BK1", "2024-01-01 10:04:00", "Stamp duty", 1, 0),
            ("X6", "BK1", "2024-01-01 10:05:00", "Refund of bus fare", 0, 1)]

    def test_without_register_only_the_existing_defaults_apply(self):
        got = cz.books_categorize(frame(self.ROWS))
        self.assertEqual(list(got["category"]), ["uncategorized"] * 4 + ["bank_fee", "refund_unmatched"])
        self.assertEqual(list(got["counterparty"]), [None] * 6)

    def test_books_categories_come_from_the_register(self):
        reg = {"rules": [rule("rent_sup2", "remarks", "rent", "rent", "SUP2"),
                         rule("fare", "remarks", "bus fare", "transport")],
               "category_priority": cz.DEFAULT_PRIORITY + ["rent_sup2", "fare"]}
        got = cz.books_categorize(frame(self.ROWS), reg)
        self.assertEqual(list(got["category"]),
                         ["rent", "transport", "uncategorized", "uncategorized", "bank_fee", "transport"])
        self.assertEqual(list(got["counterparty"]), ["SUP2", None, None, None, None, None])

    def test_categorize_matches_books_categorize_without_assign(self):
        cat, _ = cz.categorize(frame(self.ROWS))
        self.assertEqual(list(cat), list(cz.books_categorize(frame(self.ROWS))["category"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
