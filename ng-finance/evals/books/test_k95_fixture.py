"""B1 test on the K95 fixture itself (Anthony's ruling of 2026-11-04).

The fixture must be unchanged since B0, parse as JSON, and have rows where
exactly one of debit and credit is above zero, every amount is a whole number
of kobo, ids are unique, and each account's balance column chains row by row
from the account's opening balance. Reads the fixture; never writes it.

    python -B test_k95_fixture.py
"""
import hashlib
import json
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2] / "ng-finance"
FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
B0_SHA256 = "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb"
ROW_KEYS = {"id", "account", "trans_date", "reference", "remarks", "beneficiary", "source", "debit", "credit",
            "balance", "category", "counterparty", "transfer_pair"}


def exact(x):
    return Fraction(str(x))


class K95Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = FIXTURE.read_bytes()
        cls.data = json.loads(cls.raw.decode("utf-8"), parse_float=Decimal)
        cls.rows = cls.data["rows"]

    def test_unchanged_since_b0(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), B0_SHA256)

    def test_row_keys(self):
        for r in self.rows:
            self.assertEqual(set(r), ROW_KEYS, r["id"])

    def test_exactly_one_side(self):
        for r in self.rows:
            self.assertEqual((exact(r["debit"]) > 0) + (exact(r["credit"]) > 0), 1, r["id"])

    def test_whole_kobo(self):
        for r in self.rows:
            for field in ("debit", "credit", "balance"):
                self.assertEqual((exact(r[field]) * 100).denominator, 1, (r["id"], field))
                self.assertGreaterEqual(exact(r[field]), 0, (r["id"], field))

    def test_unique_ids(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 59)

    def test_balance_chain(self):
        opening = {a["code"]: exact(a["opening_balance"]) for a in self.data["books_profile"]["accounts"]}
        self.assertEqual({r["account"] for r in self.rows}, set(opening))
        for code, start in opening.items():
            rows = sorted((r for r in self.rows if r["account"] == code), key=lambda r: (r["trans_date"], r["id"]))
            running = start
            for r in rows:
                running += exact(r["credit"]) - exact(r["debit"])
                with self.subTest(row=r["id"]):
                    self.assertEqual(exact(r["balance"]), running)
            closing = {"BK1": Fraction("221364.58"), "BK2": Fraction("11149.75")}[code]
            self.assertEqual(running, closing)


if __name__ == "__main__":
    unittest.main(verbosity=1)
