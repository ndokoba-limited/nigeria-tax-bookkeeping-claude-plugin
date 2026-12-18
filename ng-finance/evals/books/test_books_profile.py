"""B1 tests for books_profile.py (draft): stops B1, B9 and B10 on invented profiles.

    python -B test_books_profile.py
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2] / "ng-finance"
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(HERE))

from books_profile import BooksStop, check_profile, load_books_profile  # noqa: E402
from money import load_json  # noqa: E402

FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
TEMPLATE = PLUGIN / "clients" / "_template.local.md"


def k95():
    return load_json(FIXTURE.read_text(encoding="utf-8"))["books_profile"]


def text_with(block):
    return f"# Client\n\n## Categorise register\n\n```json\n{{}}\n```\n\n## Books profile\n\n```json\n{block}\n```\n"


class Stops(unittest.TestCase):
    def stops(self, profile, code, ref):
        with self.assertRaises(BooksStop) as cm:
            check_profile(profile)
        self.assertEqual((cm.exception.code, cm.exception.ref), (code, ref), cm.exception.reason)
        return cm.exception

    def test_k95_and_template_pass(self):
        self.assertIsNone(check_profile(k95()))
        profile = load_books_profile(TEMPLATE)
        self.assertEqual(profile["entity"]["value"], "partnership")

    def test_load_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.local.md"
            path.write_text(text_with(json.dumps(json.loads(FIXTURE.read_text(encoding="utf-8"))["books_profile"])),
                            encoding="utf-8")
            self.assertEqual(load_books_profile(path)["year_end"]["value"], "12-31")

    def test_b1_missing_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.local.md"
            path.write_text("# Client\n\n## Categorise register\n\n```json\n{}\n```\n", encoding="utf-8")
            with self.assertRaises(BooksStop) as cm:
                load_books_profile(path)
            self.assertEqual((cm.exception.code, cm.exception.reason), ("B1", "books profile missing"))

    def test_b1_bad_json_and_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.local.md"
            for block in ('{"entity": ', '{"assets": [], "assets": []}'):
                path.write_text(text_with(block), encoding="utf-8")
                with self.assertRaises(BooksStop) as cm:
                    load_books_profile(path)
                self.assertEqual(cm.exception.code, "B1")

    def test_b1_unknown_keys(self):
        p = k95(); p["invoices"] = []
        self.stops(p, "B1", "books_profile.invoices")
        p = k95(); p["loans"][0]["rate"] = "10%"
        self.stops(p, "B1", "books_profile.loans[1].rate")
        p = k95(); p["entity"]["note"] = "x"
        self.stops(p, "B1", "books_profile.entity.note")
        p = k95(); p["loans"][0]["repayments"][0]["fee"] = 1
        self.stops(p, "B1", "books_profile.loans[1].repayments[1].fee")

    def test_b1_missing_keys_and_provenance(self):
        p = k95(); del p["assets"]
        self.stops(p, "B1", "books_profile.assets")
        p = k95(); del p["partners"]
        self.stops(p, "B1", "books_profile.partners")
        p = k95(); del p["accounts"][1]["supplied_by"]
        self.stops(p, "B1", "books_profile.accounts[2].supplied_by")
        p = k95(); p["periods"][0]["supplied_by"] = " "
        self.stops(p, "B1", "books_profile.periods[1].supplied_by")
        p = k95(); p["counterparties"][0]["date"] = "2026-13-01"
        self.stops(p, "B1", "books_profile.counterparties[1].date")

    def test_b1_shapes(self):
        cases = [
            (lambda p: p["year_end"].__setitem__("value", "1231"), "books_profile.year_end.value"),
            (lambda p: p["commencement_date"].__setitem__("value", "31/05/2023"),
             "books_profile.commencement_date.value"),
            (lambda p: p["periods"][1].__setitem__("end", "2024-02-30"), "books_profile.periods[2].end"),
            (lambda p: p["partners"][0].__setitem__("share", "0.5"), "books_profile.partners[1].share"),
            (lambda p: p["partners"][2].__setitem__("share", "3/2"), "books_profile.partners[3].share"),
            (lambda p: p["partners"][0].__setitem__("to", ""), "books_profile.partners[1].to"),
            (lambda p: p["counterparties"][0].__setitem__("role", "debtor"), "books_profile.counterparties[1].role"),
            (lambda p: p["counterparties"][5].pop("drawings_partner"),
             "books_profile.counterparties[6].drawings_partner"),
            (lambda p: p["counterparties"][0].__setitem__("drawings_partner", "P1"),
             "books_profile.counterparties[1].drawings_partner"),
            (lambda p: p["loans"][0].__setitem__("principal", "250000"), "books_profile.loans[1].principal"),
            (lambda p: p["loans"][0].__setitem__("principal", True), "books_profile.loans[1].principal"),
            (lambda p: p["loans"][0].__setitem__("repayments", {}), "books_profile.loans[1].repayments"),
            (lambda p: p["assets"][0].__setitem__("cost", None), "books_profile.assets[1].cost"),
            (lambda p: p["adjustments"][0].__setitem__("counterparty", ""), "books_profile.adjustments[1].counterparty"),
            (lambda p: p.__setitem__("assets", {}), "books_profile.assets"),
            (lambda p: p["counterparties"].append(copy.deepcopy(p["counterparties"][0])),
             "books_profile.counterparties[9]"),
            (lambda p: p["accounts"][1].__setitem__("code", "BK1"), "books_profile.accounts[2]"),
        ]
        for change, ref in cases:
            p = k95()
            change(p)
            with self.subTest(ref=ref):
                self.stops(p, "B1", ref)

    def test_null_counterparty_in_adjustment_is_allowed(self):
        p = k95(); p["adjustments"][0]["counterparty"] = None
        self.assertIsNone(check_profile(p))

    def test_partners_only_for_a_partnership(self):
        p = k95(); p["entity"]["value"] = "individual"
        self.stops(p, "B1", "books_profile.partners")
        del p["partners"]
        for c in p["counterparties"]:                        # B7: individual-expected.md section 26
            c.pop("drawings_partner", None)
        for loan in p["loans"]:                              # B7: individual-expected-addendum-2.md Q1
            loan["purpose"] = "business"
        self.assertIsNone(check_profile(p))

    def test_b9_entity(self):
        p = k95(); p["entity"]["value"] = "trust"
        self.stops(p, "B9", "books_profile.entity")

    def test_b10_amounts(self):
        cases = [
            (lambda p: p["loans"][0].__setitem__("principal", -1), "books_profile.loans[1].principal"),
            (lambda p: p["assets"][0].__setitem__("cost", load_json("180000.005")), "books_profile.assets[1].cost"),
            (lambda p: p["loans"][0]["repayments"][0].__setitem__("interest", load_json("-0.01")),
             "books_profile.loans[1].repayments[1].interest"),
            (lambda p: p["accounts"][0].__setitem__("opening_balance", load_json("0.001")),
             "books_profile.accounts[1].opening_balance"),
        ]
        for change, ref in cases:
            p = k95()
            change(p)
            with self.subTest(ref=ref):
                self.stops(p, "B10", ref)
        p = k95(); p["assets"][0]["cost"] = load_json("180000.10")
        self.assertIsNone(check_profile(p))

    def test_stop_order(self):
        p = k95(); p["entity"]["value"] = "trust"; p["invoices"] = []
        self.stops(p, "B1", "books_profile.invoices")
        p = k95(); p["entity"]["value"] = "trust"; p["loans"][0]["principal"] = -1
        self.stops(p, "B9", "books_profile.entity")


if __name__ == "__main__":
    unittest.main(verbosity=1)
