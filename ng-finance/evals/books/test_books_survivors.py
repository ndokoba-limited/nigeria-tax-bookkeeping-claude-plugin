"""B2 tests for the cases added after the first mutation run (X1 to X5 in
stops-expected-addendum.md, sha256 pinned below): a negative amount just
below nil, the entry order on a date-time tie, funds held not nil at a period
end, a loss period, and a period with no income or expense.

    python -B test_books_survivors.py      # BOOKS_DIR=<folder> picks the books.py under test
"""
import hashlib
import os
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
DEFAULT = HERE if (HERE / "books.py").is_file() else PLUGIN / "scripts"
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
from books_profile import BooksStop  # noqa: E402
from money import load_json  # noqa: E402

FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
ADDENDUM = next(p for p in (HERE / "stops-expected-addendum.md", HERE / "hand" / "stops-expected-addendum.md")
                if p.is_file())
ADDENDUM_SHA256 = "528149fea8d9392e3789b5b0bb6d6483e2d862cabceee3b97fc0746a881a0e7e"
F5 = "F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant"


def k95():
    return load_json(FIXTURE.read_text(encoding="utf-8"))


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def period(result, label):
    return next(p for p in result["periods"] if p["period"] == label)


def entry(result, label, name):
    return next(e for e in period(result, label)["journal"] if e["entry"] == name)


def lines(e):
    return ([(l["account"], Fraction(l["dr"]["exact"])) for l in e["lines"] if l["dr"]],
            [(l["account"], Fraction(l["cr"]["exact"])) for l in e["lines"] if l["cr"]],
            Fraction(e["amount"]["exact"]))


def tb(result, label):
    side = {"Dr": 1, "Cr": -1, "nil": 0}
    p = period(result, label)
    out = {x["account"]: side[x["balance"]["side"]] * Fraction(x["balance"]["exact"]) for x in p["trial_balance"]}
    return out, (Fraction(p["trial_balance_totals"]["dr"]["exact"]), Fraction(p["trial_balance_totals"]["cr"]["exact"]))


def flags(result, label):
    return [f"{f['code']} {f['text']}" for f in period(result, label)["flags"]]


class Survivors(unittest.TestCase):
    def test_addendum_unchanged(self):
        self.assertEqual(hashlib.sha256(ADDENDUM.read_bytes()).hexdigest(), ADDENDUM_SHA256)

    def test_x1_negative_just_below_nil(self):
        d = k95()
        row(d, "K95-020")["credit"] = Decimal("-0.01")
        with self.assertRaises(BooksStop) as cm:
            books.run(d)
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason),
                         ("B10", "K95-020.credit", "an amount is negative"))

    def test_x2_tie_broken_by_row_id(self):
        d = k95()
        r16, r17 = row(d, "K95-016"), row(d, "K95-017")
        r17["trans_date"] = "2023-11-07 10:00:00"
        r17["balance"], r16["balance"] = Decimal("25407.51"), Decimal("15407.51")
        rows = d["rows"]
        i16, i17 = rows.index(r16), rows.index(r17)
        rows[i16], rows[i17] = r17, r16
        result = books.run(d)
        self.assertEqual(entry(result, "2023", "J23-19")["rows"], ["K95-016"])
        self.assertEqual(lines(entry(result, "2023", "J23-19")),
                         ([("3310", 10000)], [("1010", 10000)], 10000))
        self.assertEqual(entry(result, "2023", "J23-20")["rows"], ["K95-017"])
        self.assertEqual(lines(entry(result, "2023", "J23-20")),
                         ([("3320", 10000)], [("1010", 10000)], 10000))
        nov = next(t for t in result["tie_out"] if (t["account"], t["month_end"]) == ("BK1", "2023-11-30"))
        self.assertEqual((nov["ledger"]["text"], nov["statement"]["text"]), ("15,407.51", "15,407.51"))

    def test_x3_funds_held_at_period_end(self):
        d = k95()
        row(d, "K95-110")["category"] = "family_support"
        result = books.run(d)
        bal, totals = tb(result, "2024")
        self.assertEqual((bal["2200"], bal["3310"]), (-40000, 67000))
        self.assertEqual(totals, (469000, 469000))
        self.assertEqual(tb(result, "2025")[0]["2200"], -40000)
        self.assertEqual([f[:2] for f in flags(result, "2024")], ["F4", "F1", "F5"])

    def test_x4_loss_period(self):
        d = k95()
        row(d, "K95-201").update(category="uncategorized", counterparty=None)
        result = books.run(d)
        self.assertEqual(lines(entry(result, "2025", "C25-1")),
                         ([("3900", 65050)], [("5000", 35000), ("6100", 50), ("6200", 30000)], 65050))
        self.assertEqual(lines(entry(result, "2025", "C25-2")),
                         ([("3210", 32525), ("3220", 32525)], [("3900", 65050)], 65050))
        self.assertEqual(flags(result, "2025"),
                         ["F3 Suspense not nil at the period end: 90,000.00, rows K95-201", F5])
        self.assertEqual(flags(result, "2027")[0],
                         "F3 Suspense not nil at the period end: 108,000.00, rows K95-201, K95-403")

    def test_x5_period_with_no_income_or_expense(self):
        d = k95()
        for rid in ("K95-301", "K95-302", "K95-351"):
            row(d, rid)["category"] = "uncategorized"
        row(d, "K95-301")["counterparty"] = None
        result = books.run(d)
        for name in ("C26-1", "C26-2"):
            e = entry(result, "2026", name)
            self.assertEqual((e["lines"], e["amount"]["text"]), ([], "0.00"), name)
        self.assertEqual(lines(entry(result, "2026", "C26-3")),
                         ([("3210", 20000), ("3220", 20000)], [("3310", 20000), ("3320", 20000)], 40000))
        self.assertEqual(tb(result, "2026")[0]["2300"], -117950)


if __name__ == "__main__":
    print(f"books.py under test: {TARGET / 'books.py'}")
    unittest.main()
