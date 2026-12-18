"""Tests for money.py against the hand-calculated values in spec-D0.md B.

Run from this folder with: python test_money.py
Expected values are written literally from the spec, never computed with money.py.
"""
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import money
import ref_rows
from money import MoneyError, amount, load_json, naira, parse_rate, rates_from_figure, round_kobo, share

REFS = SCRIPTS.parent / "references" / "tax"


class MoneyTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rows = ref_rows.load(REFS)

    def test_parse_rate_real_figures(self):
        cases = [
            ("OL-125", "66⅔% of assessable profits", 1, [Fraction(2, 3)]),
            ("OL-112", "20%; 33⅓%", 2, [Fraction(1, 5), Fraction(1, 3)]),
            ("OL-115", "25%; 12½%", 2, [Fraction(1, 4), Fraction(1, 8)]),
            ("OL-107", "20%; 10%", 2, [Fraction(1, 5), Fraction(1, 10)]),
        ]
        for row_id, text, expected, rates in cases:
            with self.subTest(row=row_id):
                figure = self.rows[row_id].figure
                self.assertEqual(figure, text)
                self.assertEqual(rates_from_figure(figure, expected), rates)
        with self.subTest(row="OL-108"):
            figure = self.rows["OL-108"].figure
            self.assertEqual(figure, "25%; no Table II line")
            with self.assertRaises(MoneyError):
                rates_from_figure(figure, 2)
        self.assertEqual(parse_rate("12.5%"), Fraction(1, 8))
        self.assertEqual(parse_rate("0%"), Fraction(0))

    def test_parse_rate_fail_closed(self):
        for token in ("66 ⅔%", "66 2/3%", "1/3%", "10,5%", "½%", "%", "",
                      "33⅓", "33⅓%%", "¼%", "12½ %", "x5%"):
            with self.subTest(token=token):
                with self.assertRaises(MoneyError):
                    parse_rate(token)

    def test_amounts(self):
        ok = [('{"a": 1000000.01}', Fraction(100000001, 100)),
              ('{"a": 5}', Fraction(5)),
              ('{"a": 0}', Fraction(0)),
              ('{"a": 1e2}', Fraction(100))]
        for text, expected in ok:
            with self.subTest(text=text):
                self.assertEqual(amount(load_json(text)["a"], "a"), expected)
        for text in ('{"a": NaN}', '{"a": Infinity}', '{"a": -Infinity}'):
            with self.subTest(text=text):
                with self.assertRaises(MoneyError):
                    load_json(text)
        for text in ('{"a": true}', '{"a": false}', '{"a": "100"}', '{"a": null}',
                     '{"a": -1}', '{"a": -0.01}'):
            with self.subTest(text=text):
                with self.assertRaises(MoneyError) as cm:
                    amount(load_json(text)["a"], "a")
                self.assertTrue(str(cm.exception).startswith("a "), str(cm.exception))
        with self.assertRaises(MoneyError):
            amount(0.5, "x")

    def test_duplicate_keys_refused(self):
        for text, key in (('{"a": 1, "a": 2}', "a"),
                          ('{"p": {"cost": 5, "cost": 6}}', "cost"),
                          ('[{"x": 1}, {"y": 2, "y": 2}]', "y")):
            with self.subTest(text=text):
                with self.assertRaises(MoneyError) as cm:
                    load_json(text)
                self.assertIn(repr(key), str(cm.exception))
        self.assertEqual(load_json('{"a": 1, "b": {"a": 2}}'), {"a": 1, "b": {"a": 2}})

    def test_rate_above_100_refused(self):
        self.assertEqual(parse_rate("100%"), Fraction(1))
        for token in ("101%", "100.5%", "100⅓%", "250%"):
            with self.subTest(token=token):
                with self.assertRaises(MoneyError):
                    parse_rate(token)

    def test_shares(self):
        ok = [("1/2", Fraction(1, 2)), ("3/5", Fraction(3, 5)), ("1/3", Fraction(1, 3)),
              ("1", Fraction(1)), ("2/4", Fraction(1, 2))]
        for text, expected in ok:
            with self.subTest(text=text):
                self.assertEqual(share(text, "s"), expected)
        for value in ("0/1", "2/1", "1/0", "0.5", " 1/2", "1/2 ", "1 / 2", "",
                      0.5, 1, Decimal("0.5"), True):
            with self.subTest(value=repr(value)):
                with self.assertRaises(MoneyError):
                    share(value, "s")

    def test_round_kobo(self):
        ok = [(Decimal("0.005"), Fraction(1, 100)),
              (Decimal("0.004999"), Fraction(0)),
              (Decimal("0.015"), Fraction(2, 100)),
              (Decimal("0.025"), Fraction(3, 100)),
              (Decimal("2.345"), Fraction(235, 100)),
              (Fraction(1, 3), Fraction(33, 100)),
              (Fraction(2, 3), Fraction(67, 100)),
              (Fraction(1, 8), Fraction(13, 100)),
              (Fraction(100000001, 300), Fraction(33333334, 100)),
              (Decimal("-0.005"), Fraction(-1, 100)),
              (Decimal("-0.025"), Fraction(-3, 100)),
              (Fraction(1, 2), Fraction(50, 100)),
              (5, Fraction(500, 100)),
              (Decimal("0.5"), Fraction(50, 100))]
        for value, expected in ok:
            with self.subTest(value=repr(value)):
                self.assertEqual(round_kobo(value), expected)
        for bad in (0.5, "1", True):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(MoneyError):
                    round_kobo(bad)

    def test_naira(self):
        cases = [(Fraction(123456789, 100), "₦1,234,567.89"),
                 (0, "₦0.00"),
                 (Fraction(-1, 2), "-₦0.50"),
                 (Fraction(100000001, 100), "₦1,000,000.01"),
                 (Fraction(1, 3), "₦0.33")]
        for value, expected in cases:
            with self.subTest(value=repr(value)):
                self.assertEqual(naira(value), expected)
        for bad in (0.5, "1", True):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(MoneyError):
                    naira(bad)

    def test_early_rounding(self):
        exact_a = Fraction(1, 4) * Fraction(1, 2) * 2
        self.assertEqual(exact_a, Fraction(1, 4))
        self.assertEqual(naira(exact_a), "₦0.25")
        early_a = round_kobo(Fraction(1, 4) * Fraction(1, 2)) * 2
        self.assertEqual(naira(early_a), "₦0.26")
        self.assertEqual(early_a - exact_a, Fraction(1, 100))
        exact_b = 3 * Fraction(100, 3)
        self.assertEqual(exact_b, Fraction(100))
        self.assertEqual(naira(exact_b), "₦100.00")
        early_b = 3 * round_kobo(Fraction(100, 3))
        self.assertEqual(early_b, Fraction(9999, 100))
        self.assertEqual(naira(early_b), "₦99.99")
        self.assertEqual(exact_b - early_b, Fraction(1, 100))


if __name__ == "__main__":
    unittest.main()
