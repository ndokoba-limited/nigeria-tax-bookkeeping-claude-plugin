"""Tests for the income computation end to end (D6a) and the report (D6b): fixtures against hand/full-computation.md,
every stop S1 to S27, the stop order and step tags, unknown keys, provenance, report text and the CLI.
Expected values come from evals/income-computation/hand/*.md, never from the code.

Run from any folder: python test_stops_and_output.py
"""
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import basis_periods as bp
import capital_allowances as ca
import income_computation as ic
import income_report as rep
import money
import ref_rows

REFS = SCRIPTS.parent / "references" / "tax"
ROWS = ref_rows.load(REFS)
INPUTS = HERE / "inputs"
HAND = HERE / "hand"
REPORT = SCRIPTS / "income_report.py"
K99, K98, K97 = "K99-partnership-equal.json", "K98-partnership-unequal.json", "K97-partnership-thirds.json"
AGREED = {"OL-128": "agreed-share"}
EARLY = [("2022-12-31", "2023-12-30"), ("2023-12-31", "2024-12-29"), ("2024-12-30", "2025-12-29")]
MONEY = re.compile(r"[0-9],[0-9]{3}|[0-9]\.[0-9]{2}")       # a thousands comma or two decimals: a computed figure
REPORT_EXPECTED_SHA256 = "e4335abbfa0e0d949d52969f3ac5883cdbad6c332fafbfa8fccf4a3038654c9a"

def it(v):
    return {"value": v, "supplied_by": "synthetic", "date": "2026-10-22"}

def doc(name=K99):
    return copy.deepcopy(money.load_json_file(INPUTS / name))

def rows_with(changes, status=None):
    # a copy of the reference rows with some Figure cells replaced; status = {row_id: new Status}
    rows = copy.deepcopy(ROWS)
    for row_id, figure in changes.items():
        rows[row_id].cells["Figure"] = figure
    for row_id, value in (status or {}).items():
        rows[row_id].cells["Status"] = value
    return rows

def compute(d, assume=AGREED, rows=ROWS):
    return ic.compute(d, rows, assume, REFS)

def cli(args, env=None):
    # runs income_report.py; returns (exit code, stdout bytes, stderr text)
    r = subprocess.run([sys.executable, str(REPORT)] + [str(a) for a in args], capture_output=True, env=env)
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")

def fixture_args(name, *extra):
    return [INPUTS / name, "--ref-dir", REFS] + list(extra)

def hand_block(letter):
    # the first fenced block under the heading "## (<letter>)" in hand/report-expected.md
    text = (HAND / "report-expected.md").read_text(encoding="utf-8")
    section = text.split(f"## ({letter})", 1)[1]
    return section.split("```\n", 1)[1].split("```", 1)[0]

class StopCase(unittest.TestCase):
    def assertStop(self, fn, code, ref, step=None):
        with self.assertRaises(bp.StopRun) as cm:
            fn()
        self.assertEqual((cm.exception.code, cm.exception.ref), (code, ref), str(cm.exception))
        self.assertTrue(cm.exception.reason)
        if step is not None:
            self.assertEqual(cm.exception.step, step, str(cm.exception))
        return cm.exception

class Fixtures(StopCase):
    def lines(self, name):
        return [[(l["ya"], l["tax_payable"], l["min_tax"], l["min_tax_binds"]) for l in c["years"]]
                for c in compute(doc(name))["computation"]]

    def test_k99_end_to_end(self):
        """K99 tax payable and minimum tax for P1 and P2 in every YA match hand/full-computation.md; minimum tax never binds."""
        p = [(2023, F(1368560), F(169225, 2), False), (2024, F(2226560), F(129300), False),
             (2025, F(2776640), F(157950), False)]
        self.assertEqual(self.lines(K99), [p, p])

    def test_k98_end_to_end(self):
        """K98 tax payable and minimum tax for P1 and P2 in every YA match hand/full-computation.md."""
        p1 = [(2023, F(972320), F(63975), False), (2024, F(2991200), F(169125), False),
              (2025, F(3490016), F(195105), False)]
        p2 = [(2023, F(793280), F(54650), False), (2024, F(2168000), F(126250), False),
              (2025, F(314368018, 125), F(57728003, 400), False)]
        self.assertEqual(self.lines(K98), [p1, p2])

    def test_k97_end_to_end(self):
        """K97 tax payable and minimum tax for P1, P2, P3 in every YA match hand/full-computation.md as exact fractions."""
        p = [(2023, F(3704500002, 3125), F(2252250001, 30000), False),
             (2024, F(6299500004, 3125), F(1774875001, 15000), False),
             (2025, F(8195500002, 3125), F(4497750001, 30000), False)]
        self.assertEqual(self.lines(K97), [p, p, p])

    def test_partnership_totals(self):
        """Partnership totals per YA (adjusted profit, charges, allowances, other income, total income, tax payable) match hand/full-computation.md."""
        keys = ("adjusted_profit", "charges", "allowances", "other_income", "total_income", "tax_payable")
        expected = {
            K99: {2023: (F(18500000), F(0), F(1577500), F(0), F(16922500), F(2737120)),
                  2024: (F(26400000), F(0), F(540000), F(0), F(25860000), F(4453120)),
                  2025: (F(31750000), F(220000), F(380000), F(0), F(31590000), F(5553280))},
            K98: {2023: (F(12300000), F(0), F(1637500), F(1200000), F(11862500), F(1765600)),
                  2024: (F(28750000), F(0), F(562500), F(1350000), F(29537500), F(5159200)),
                  2025: (F(33100000), F(0), F(582500), F(142500075, 100), F(3394250075, 100), F(750620018, 125))},
            K97: {2023: (F(2400000001, 100), F(0), F(1477500), F(0), F(2252250001, 100), F(11113500006, 3125)),
                  2024: (F(1800000001, 50), F(0), F(502500), F(0), F(1774875001, 50), F(18898500012, 3125)),
                  2025: (F(4500000001, 100), F(320000), F(342500), F(0), F(4497750001, 100), F(24586500006, 3125))},
        }
        for name, years in expected.items():
            totals = compute(doc(name))["totals"]
            for ya, values in years.items():
                with self.subTest(fixture=name, ya=ya):
                    self.assertEqual(tuple(totals[ya][k] for k in keys), values)

    def test_output_money_rounds(self):
        """Report JSON money that really rounds (K97, K98 P2 YA 2025) is shown half up to the kobo (hand/full-computation.md)."""
        code, out, _ = cli(fixture_args(K97, "--assume", "OL-128=agreed-share", "--format", "json"))
        self.assertEqual(code, 0)
        k97 = json.loads(out.decode("utf-8"))
        line = k97["computation"][0]["years"][1]
        self.assertEqual(line["total_income"], {"text": "11,832,500.01", "exact": "1774875001/150"})
        self.assertEqual(line["profit_share"]["text"], "12,000,000.01")
        self.assertEqual(k97["computation"][2]["years"][2]["allowance_share"]["text"], "114,166.67")
        self.assertEqual(k97["totals"]["2024"]["adjusted_profit"], {"text": "36,000,000.02", "exact": "1800000001/50"})
        self.assertEqual(k97["totals"]["2023"]["tax_payable"]["text"], "3,556,320.00")
        code, out, _ = cli(fixture_args(K98, "--assume", "OL-128=agreed-share", "--format", "json"))
        self.assertEqual(code, 0)
        k98 = json.loads(out.decode("utf-8"))
        line = k98["computation"][1]["years"][2]
        self.assertEqual(line["cap_b"]["text"], "9,776,667.17")
        self.assertEqual(line["tax_payable"], {"text": "2,514,944.14", "exact": "314368018/125"})
        self.assertEqual(line["minimum_tax"], {"rate": "1%", "amount": {"text": "144,320.01", "exact": "57728003/400"},
                                               "binds": False})
        self.assertEqual(k98["totals"]["2025"]["tax_payable"]["text"], "6,004,960.14")

    def test_reconciliation_json(self):
        """K97 reconciliation rows in JSON carry the signed differences of hand/full-computation.md; K99 and K98 have none."""
        code, out, _ = cli(fixture_args(K97, "--assume", "OL-128=agreed-share", "--format", "json"))
        rec = json.loads(out.decode("utf-8"))["reconciliation"]
        self.assertEqual(rec["2024"], [
            {"line": "profit_share", "sum_of_rounded_partner_lines": "36,000,000.03", "rounded_total": "36,000,000.02",
             "difference": "-0.01"},
            {"line": "total_income", "sum_of_rounded_partner_lines": "35,497,500.03", "rounded_total": "35,497,500.02",
             "difference": "-0.01"}])
        self.assertEqual([r["difference"] for r in rec["2023"]], ["+0.01", "+0.01"])
        self.assertEqual([(r["line"], r["difference"]) for r in rec["2025"]],
                         [("profit_share", "+0.01"), ("charge_share", "-0.01"), ("allowance_share", "-0.01"),
                          ("total_income", "+0.01")])
        for name in (K99, K98):
            with self.subTest(fixture=name):
                code, out, _ = cli(fixture_args(name, "--assume", "OL-128=agreed-share", "--format", "json"))
                self.assertEqual(json.loads(out.decode("utf-8"))["reconciliation"], {"2023": [], "2024": [], "2025": []})

    def test_provenance(self):
        """Provenance lists every input item by path, supplier and date only: 43 items for K99, every adjusted profit in each fixture (hand/report-expected.md (c))."""
        prov = compute(doc(K99))["provenance"]
        self.assertEqual(len(prov), 43)
        for name in (K99, K98, K97):
            with self.subTest(fixture=name):
                prov = compute(doc(name))["provenance"]
                paths = [p["path"] for p in prov]
                for k in (1, 2, 3):
                    self.assertIn(f"inputs.accounting_periods[{k}].adjusted_profit", paths)
                for p in prov:
                    self.assertEqual(sorted(p), ["date", "path", "supplied_by"])

    def test_class_rows_113_to_115(self):
        """Rates for class rows OL-113 to OL-115 are read from the rows (PITA Fifth Sch. Tables I and II)."""
        expected = {"OL-113": (F(20, 100), F(10, 100)), "OL-114": (F(30, 100), F(15, 100)),
                    "OL-115": (F(25, 100), F(1, 8))}
        for class_row, rates in expected.items():
            with self.subTest(class_row=class_row):
                inp = doc()["inputs"]
                inp["assets"] = [{"id": "X1", "description": "test", "class_row": it(class_row), "cost": it(2000000),
                                  "date_incurred": it("2023-03-10"), "date_first_used": it("2023-03-20"),
                                  "business_use_share": it("1"), "connected_seller": it(False), "disposal": it(None)}]
                a = ca.schedule(inp, ROWS, bp.derive(inp, ROWS))[0]
                self.assertEqual((a["initial_rate"], a["annual_rate"]), rates)

def set_inp(d, key, value):
    d["inputs"][key] = value
    return d

def partner_set(d, j, key, value):
    d["inputs"]["partners"][j][key] = value
    return d

def period_set(d, k, key, value):
    d["inputs"]["accounting_periods"][k][key] = value
    return d

def rename(d, old, new):
    d["inputs"] = {(new if k == old else k): v for k, v in d["inputs"].items()}
    return d

def asset_set(d, i, key, value):
    d["inputs"]["assets"][i][key] = value
    return d

def no_assets_profit(d, profit):
    d["inputs"]["assets"] = []
    for ap in d["inputs"]["accounting_periods"]:
        ap["adjusted_profit"] = it(profit)
    return d

def profit_at(d, k, value):
    # adjusted profit of accounting period k (0-based)
    d["inputs"]["accounting_periods"][k]["adjusted_profit"] = it(value)
    return d

def early_periods(d):
    # commencement 2022-12-31, accounting periods EARLY, no supplied basis periods
    d["inputs"]["commencement_date"] = it("2022-12-31")
    for ap, (s, e) in zip(d["inputs"]["accounting_periods"], EARLY):
        ap["start"], ap["end"] = it(s), it(e)
    return d

def early_supplied(d):
    # as early_periods, plus accountant-supplied basis periods for 2023 to 2025
    early_periods(d)
    d["inputs"]["basis_periods"] = [{"ya": y, "start": it(s), "end": it(e)} for y, (s, e) in zip((2023, 2024, 2025), EARLY)]
    return d

def s26_case(d):
    # one partner, share 1, AP1 profit 2,000,000, other income 600,000 in 2023: A 1,333,333.33 < due 1,577,500 <= B 1,733,333.33
    d["inputs"]["accounting_periods"][0]["adjusted_profit"] = it(2000000)
    p = d["inputs"]["partners"][0]
    p["share"] = it("1")
    del p["no_other_income"]
    p["other_assessable_income"] = {"2023": it(600000), "2024": it(0), "2025": it(0)}
    d["inputs"]["partners"] = [p]
    return d

# Every stop S1 to S27: (code, step, ref, document builder, assume, rows); hand/full-computation.md "Stop order".
STOP_CASES = [
    ("S1", "d", "years_of_assessment", lambda: set_inp(doc(), "years_of_assessment", it([2023, 2024, 2026])), AGREED, ROWS),
    ("S2", "d", "years_of_assessment", lambda: set_inp(doc(), "years_of_assessment", it([2022, 2023])), AGREED, ROWS),
    ("S3", "i", "OL-006", doc, AGREED, rows_with({}, status={"OL-006": "OPEN"})),
    ("S4", "i", "OL-006", doc, AGREED, rows_with({"OL-006": "₦200,000 plus 1% of gross income (higher), or 20% of gross income"})),
    ("S5", "a", "inputs.colour", lambda: set_inp(doc(), "colour", it("blue")), AGREED, ROWS),
    ("S6", "d", "accounting_periods[1].adjusted_profit", lambda: profit_at(doc(), 0, -1), AGREED, ROWS),
    ("S7", "c", "cessation_date", lambda: set_inp(doc(), "cessation_date", it("2025-06-30")), AGREED, ROWS),
    ("S8", "f", "OL-108", lambda: asset_set(doc(), 1, "class_row", it("OL-108")), AGREED, ROWS),
    ("S9", "f", "assets[2].class_row", lambda: asset_set(doc(), 1, "class_row", it("OL-116")), AGREED, ROWS),
    ("S10", "f", "assets[2].connected_seller", lambda: asset_set(doc(), 1, "connected_seller", it(True)), AGREED, ROWS),
    ("S11", "g", "assets[2].business_use_share",
     lambda: asset_set(doc(), 1, "business_use_share", it("3/2")), AGREED, ROWS),
    ("S12", "h", "OL-128", doc, {}, ROWS),
    ("S13", "h", "OL-127", lambda: profit_at(doc(), 0, 1000000), AGREED, ROWS),
    ("S14", "j", "OL-018", lambda: no_assets_profit(doc(), 1), {}, ROWS),
    ("S15", "j", "partners[1].employment_income_at_or_below_minimum_wage",
     lambda: partner_set(doc(), 0, "employment_income_at_or_below_minimum_wage", it(True)), AGREED, ROWS),
    ("S16", "c", "partners[2].life_insurance_premium", lambda: partner_set(doc(), 1, "life_insurance_premium", it(1000)), AGREED, ROWS),
    ("S17", "c", "partner_changes", lambda: set_inp(doc(), "partner_changes", it([])), AGREED, ROWS),
    ("S18", "e", "years_of_assessment", lambda: set_inp(doc(), "years_of_assessment", it([2023, 2025])), AGREED, ROWS),
    ("S19", "b", "entity", lambda: set_inp(doc(), "entity", it("company")), AGREED, ROWS),
    ("S20", "h", "partners", lambda: partner_set(doc(), 1, "share", it("1/3")), AGREED, ROWS),
    ("S21", "h", "partners[1].no_other_income", lambda: partner_set(doc(), 0, "no_other_income", it(False)), AGREED, ROWS),
    ("S22", "h", "partners[2].salary_and_interest_on_capital_nil",
     lambda: partner_set(doc(), 1, "salary_and_interest_on_capital_nil", it(False)), AGREED, ROWS),
    ("S23", "d", "commencement_date", lambda: early_periods(doc()), AGREED, ROWS),
    ("S24", "c", "partners[1].nhf_contribution", lambda: partner_set(doc(), 0, "nhf_contribution", it(1000)), AGREED, ROWS),
    ("S25", "h", "--assume OL-999=x", doc, {"OL-999": "x"}, ROWS),
    ("S26", "h", "OL-125 cap base: partnership assessable profit only", lambda: s26_case(doc()), AGREED, ROWS),
    ("S27", "g", "assets[1].business_use_share", lambda: asset_set(doc(), 0, "business_use_share", it("3/4")), AGREED, ROWS),
]

def assert_no_figures(test, text):
    test.assertIsNone(MONEY.search(text), text)

class Stops(StopCase):
    def test_every_stop_has_a_case(self):
        """The stop loop has a case for every code S1 to S27 and a stop in every step a to j (hand/full-computation.md "Stop order")."""
        self.assertEqual(sorted(c[0] for c in STOP_CASES), sorted(f"S{n}" for n in range(1, 28)))
        self.assertEqual(sorted({c[1] for c in STOP_CASES}), list("abcdefghij"))

    def test_every_stop_code_ref_and_step(self):
        """Each stop S1 to S27 stops with its code, row or input and step, and a reason (hand/full-computation.md "Stop order")."""
        for code, step, ref, build, assume, rows in STOP_CASES:
            with self.subTest(code=code):
                self.assertStop(lambda: compute(build(), assume, rows), code, ref, step)

    def test_every_stop_report_is_incomplete(self):
        """Each stop gives an INCOMPLETE report with a reason, a row or input and no computed figure (hand/report-expected.md (c), (d))."""
        for code, step, ref, build, assume, rows in STOP_CASES:
            with self.subTest(code=code):
                d = build()
                err = self.assertStop(lambda: compute(d, assume, rows), code, ref, step)
                out = rep.build_incomplete_json(d, err, None)
                self.assertEqual(out["status"], "INCOMPLETE")
                self.assertEqual((out["stop"]["code"], out["stop"]["ref"], out["stop"]["step"]), (code, ref, step))
                self.assertTrue(out["stop"]["reason"])
                self.assertEqual(out["message"], "No tax figures are given.")
                md = rep.markdown_incomplete(d, err, None)
                self.assertIn("Status: INCOMPLETE", md)
                self.assertIn(f"- Stop: {code}", md)
                self.assertIn(f"- Row or input: {ref}", md)
                self.assertIn("No tax figures are given.", md)
                self.assertNotIn("Tax payable", md)
                assert_no_figures(self, md)
                assert_no_figures(self, rep.json_text(out))

class OrderAndKeys(StopCase):
    def test_unknown_key_at_every_level(self):
        """An unknown key at every level of the document, and a misspelt key, stops S5 at step a naming its path."""
        def basis(d):
            d["inputs"]["basis_periods"] = [{"ya": 2023, "start": it("2023-03-01"), "end": it("2023-12-31"), "extra": 1}]
            return d
        def disposal(d):
            d["inputs"]["assets"][0]["disposal"]["extra"] = 1
            return d
        cases = [
            ("document", lambda: dict(doc(), extra=1), "extra"),
            ("inputs", lambda: set_inp(doc(), "extra", 1), "inputs.extra"),
            ("accounting period", lambda: period_set(doc(), 0, "extra", 1), "inputs.accounting_periods[1].extra"),
            ("basis period", lambda: basis(doc()), "inputs.basis_periods[1].extra"),
            ("partner", lambda: partner_set(doc(), 1, "extra", 1), "inputs.partners[2].extra"),
            ("asset", lambda: asset_set(doc(), 2, "extra", 1), "inputs.assets[3].extra"),
            ("disposal", lambda: disposal(doc()), "inputs.assets[1].disposal.extra"),
            ("misspelt", lambda: rename(doc(), "commencement_date", "comencement_date"), "inputs.comencement_date"),
        ]
        for case, build, ref in cases:
            with self.subTest(case=case):
                self.assertStop(lambda: compute(build()), "S5", ref, "a")

    def test_years_rule(self):
        """Years must run consecutively from the commencement year (S18 at step e), with its own message for a commencement before 2023."""
        chain = ("brought-forward chain needs the commencement year onward: years_of_assessment must be consecutive "
                 "and start at 2023")
        pre = ("commencement before 2023 is not supported in this build (brought-forward allowances before 2023 "
               "are not computed)")
        cases = [("not from the commencement year", lambda: set_inp(doc(), "years_of_assessment", it([2024, 2025])), chain),
                 ("not consecutive", lambda: set_inp(doc(), "years_of_assessment", it([2023, 2025])), chain),
                 ("commencement before 2023", lambda: early_supplied(doc()), pre)]
        for case, build, reason in cases:
            with self.subTest(case=case):
                err = self.assertStop(lambda: compute(build()), "S18", "years_of_assessment", "e")
                self.assertEqual(err.reason, reason)

    def test_first_stop_wins(self):
        """With two problems in one document the stop from the earlier check wins (hand/full-computation.md "Stop order")."""
        def both(*edits):
            d = doc()
            for edit in edits:
                edit(d)
            return d
        pairs = [
            ("S5 before S19", lambda: both(lambda d: set_inp(d, "extra", 1), lambda d: set_inp(d, "entity", it("company"))),
             AGREED, "S5", "inputs.extra", "a"),
            ("S19 before S7", lambda: both(lambda d: set_inp(d, "entity", it("company")),
                                           lambda d: set_inp(d, "cessation_date", it("2025-06-30"))),
             AGREED, "S19", "entity", "b"),
            ("S7 before S16", lambda: both(lambda d: set_inp(d, "cessation_date", it("2025-06-30")),
                                           lambda d: set_inp(d, "life_insurance_premium", it(1000))),
             AGREED, "S7", "cessation_date", "c"),
            ("S24 before S1", lambda: both(lambda d: set_inp(d, "pension_contribution", it(1000)),
                                           lambda d: set_inp(d, "years_of_assessment", it([2023, 2024, 2026]))),
             AGREED, "S24", "pension_contribution", "c"),
            ("S18 at e before S8", lambda: both(lambda d: set_inp(d, "years_of_assessment", it([2024, 2025])),
                                                lambda d: asset_set(d, 1, "class_row", it("OL-108"))),
             AGREED, "S18", "years_of_assessment", "e"),
            ("S10 before S27", lambda: both(lambda d: asset_set(d, 0, "connected_seller", it(True)),
                                            lambda d: asset_set(d, 0, "business_use_share", it("3/4"))),
             AGREED, "S10", "assets[1].connected_seller", "f"),
            ("S27 before S12", lambda: both(lambda d: asset_set(d, 0, "business_use_share", it("3/4"))),
             {}, "S27", "assets[1].business_use_share", "g"),
            ("S12 before S15", lambda: both(lambda d: partner_set(d, 0, "employment_income_at_or_below_minimum_wage", it(True))),
             {}, "S12", "OL-128", "h"),
        ]
        for case, build, assume, code, ref, step in pairs:
            with self.subTest(case=case):
                self.assertStop(lambda: compute(build(), assume), code, ref, step)

class ReportOutput(unittest.TestCase):
    def test_hand_file_unchanged(self):
        """hand/report-expected.md is the logged version (sha256 in build-log.md), so the blocks below are the hand text."""
        digest = hashlib.sha256((HAND / "report-expected.md").read_bytes()).hexdigest()
        self.assertEqual(digest, REPORT_EXPECTED_SHA256)

    def test_block_a_partner_block(self):
        """The K98 P2 YA 2025 markdown block is byte for byte hand/report-expected.md (a), including 8,826,666.67, 9,776,667.17 and 144,320.01."""
        code, out, _ = cli(fixture_args(K98, "--assume", "OL-128=agreed-share"))
        self.assertEqual(code, 0)
        self.assertIn("\n" + hand_block("a") + "\n", out.decode("utf-8"))

    def test_block_b_reconciliation(self):
        """The K97 reconciliation block is byte for byte hand/report-expected.md (b); K99 and K98 say "No differences."."""
        code, out, _ = cli(fixture_args(K97, "--assume", "OL-128=agreed-share"))
        self.assertEqual(code, 0)
        self.assertIn("\n" + hand_block("b") + "\n", out.decode("utf-8"))
        for name in (K99, K98):
            with self.subTest(fixture=name):
                code, out, _ = cli(fixture_args(name, "--assume", "OL-128=agreed-share"))
                self.assertIn("rounded partner lines; shown only when not zero; nothing is adjusted.\n\nNo differences.\n",
                              out.decode("utf-8"))

    def test_block_c_incomplete(self):
        """K99 without --assume prints exactly hand/report-expected.md (c) and exits 3."""
        code, out, _ = cli(fixture_args(K99))
        self.assertEqual(code, 3)
        self.assertEqual(out.decode("utf-8"), hand_block("c"))

    def test_json_keys(self):
        """JSON top-level, header and INCOMPLETE keys are in the order of hand/report-expected.md (d)."""
        code, out, _ = cli(fixture_args(K97, "--assume", "OL-128=agreed-share", "--format", "json"))
        self.assertEqual(code, 0)
        obj = json.loads(out.decode("utf-8"))
        self.assertEqual(list(obj), ["status", "header", "basis_periods", "allowances", "allocation", "computation",
                                     "totals", "reconciliation", "provenance", "for_the_accountant"])
        self.assertEqual(obj["status"], "COMPLETE")
        self.assertEqual(list(obj["header"]), ["client_code", "client_name", "entity", "years", "regime",
                                               "reference_sha256", "assumptions", "tcc_notes", "notes"])
        self.assertEqual(list(obj["for_the_accountant"]), ["assumptions_applied", "open_rows_relied_on"])
        code, out, _ = cli(fixture_args(K99, "--format", "json"))
        self.assertEqual(code, 3)
        obj = json.loads(out.decode("utf-8"))
        self.assertEqual(list(obj), ["status", "client_code", "client_name", "stop", "message", "provenance"])
        self.assertEqual(obj["status"], "INCOMPLETE")
        self.assertEqual(list(obj["stop"]), ["code", "reason", "ref", "step", "step_name", "passed"])
        self.assertEqual(obj["stop"]["passed"], list("abcdefg"))
        self.assertEqual(len(obj["provenance"]), 43)

    def test_exit_codes(self):
        """Exit 0 complete, 3 INCOMPLETE, 1 for every usage or file error, with nothing on stdout for 1 (hand/report-expected.md (d))."""
        self.assertEqual(cli(fixture_args(K98, "--assume", "OL-128=agreed-share"))[0], 0)
        self.assertEqual(cli(fixture_args(K98))[0], 3)
        with tempfile.TemporaryDirectory() as tmp:
            bad = {"duplicate": '{"client_code": "T", "client_code": "U", "inputs": {}}',
                   "nan": '{"client_code": "T", "inputs": {"x": NaN}}',
                   "invalid": '{"client_code": "T", '}
            for name, text in bad.items():
                Path(tmp, name + ".json").write_text(text, encoding="utf-8")
            cases = [
                ("missing file", [Path(tmp, "none.json"), "--ref-dir", REFS]),
                ("duplicate keys", [Path(tmp, "duplicate.json"), "--ref-dir", REFS]),
                ("NaN", [Path(tmp, "nan.json"), "--ref-dir", REFS]),
                ("invalid JSON", [Path(tmp, "invalid.json"), "--ref-dir", REFS]),
                ("missing reference folder", [INPUTS / K98, "--ref-dir", Path(tmp, "no-refs")]),
                ("no --ref-dir", [INPUTS / K98]),
                ("bad --as-of form", fixture_args(K98, "--as-of", "2026-1-01")),
                ("bad --as-of date", fixture_args(K98, "--as-of", "2026-02-30")),
                ("unknown --format", fixture_args(K98, "--format", "html")),
                ("--assume without =", fixture_args(K98, "--assume", "OL-128")),
                ("--assume twice", fixture_args(K98, "--assume", "OL-128=agreed-share", "--assume", "OL-128=agreed-share")),
            ]
            for case, args in cases:
                with self.subTest(case=case):
                    code, out, err = cli(args)
                    self.assertEqual(code, 1)
                    self.assertEqual(out, b"")
                    self.assertIn("usage or file error", err)

    def test_byte_identical_runs(self):
        """Two runs of each fixture give the same bytes in both formats, with newline line endings only (no carriage return)."""
        for name in (K99, K98, K97):
            for fmt in ("md", "json"):
                with self.subTest(fixture=name, format=fmt):
                    args = fixture_args(name, "--assume", "OL-128=agreed-share", "--format", fmt)
                    first, second = cli(args)[1], cli(args)[1]
                    self.assertEqual(first, second)
                    self.assertNotIn(b"\r", first)

    def test_as_of(self):
        """--as-of is printed once when given and never when absent, in complete and INCOMPLETE output, both formats."""
        for name, extra, code in ((K98, ["--assume", "OL-128=agreed-share"], 0), (K99, [], 3)):
            with self.subTest(fixture=name):
                c, md, _ = cli(fixture_args(name, *extra, "--as-of", "2026-10-23"))
                self.assertEqual(c, code)
                self.assertEqual(md.decode("utf-8").count("As of: 2026-10-23"), 1)
                c, md, _ = cli(fixture_args(name, *extra))
                self.assertNotIn("As of", md.decode("utf-8"))
                c, js, _ = cli(fixture_args(name, *extra, "--format", "json", "--as-of", "2026-10-23"))
                obj = json.loads(js.decode("utf-8"))
                self.assertEqual((obj["header"] if code == 0 else obj)["as_of"], "2026-10-23")
                c, js, _ = cli(fixture_args(name, *extra, "--format", "json"))
                self.assertNotIn("as_of", js.decode("utf-8"))

    def test_cp1252_console(self):
        """With a cp1252 console the report still prints UTF-8 (₦ and ⅔ in the client name) and exits 0."""
        text = (INPUTS / K98).read_text(encoding="utf-8")
        text = text.replace('"client_name": "', '"client_name": "₦ ⅔ ', 1)
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "k98-name.json")
            path.write_text(text, encoding="utf-8")
            code, out, err = cli([path, "--ref-dir", REFS, "--assume", "OL-128=agreed-share"], env=env)
        self.assertEqual(code, 0, err)
        self.assertIn("# Income computation: K98 (₦ ⅔ ", out.decode("utf-8"))

    def test_half_kobo_in_output(self):
        """An exact half kobo in the report is shown half up: K99 with period 1 profit 18,500,000.01 gives 9,250,000.01 and reconciliation -0.01 (hand/half-kobo-output.md)."""
        text = (INPUTS / K99).read_text(encoding="utf-8")
        self.assertEqual(text.count('"value": 18500000,'), 1)
        text = text.replace('"value": 18500000,', '"value": 18500000.01,', 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "k99-half.json")
            path.write_text(text, encoding="utf-8")
            code, out, err = cli([path, "--ref-dir", REFS, "--assume", "OL-128=agreed-share", "--format", "json"])
        self.assertEqual(code, 0, err)
        obj = json.loads(out.decode("utf-8"))
        for j in (0, 1):
            with self.subTest(partner=j + 1):
                line = obj["computation"][j]["years"][0]
                self.assertEqual(line["profit_share"], {"text": "9,250,000.01", "exact": "1850000001/200"})
                self.assertEqual(line["total_income"], {"text": "8,461,250.01", "exact": "1692250001/200"})
                self.assertEqual(line["tax_payable"]["text"], "1,368,560.00")
        self.assertEqual(obj["reconciliation"]["2023"], [
            {"line": "profit_share", "sum_of_rounded_partner_lines": "18,500,000.02", "rounded_total": "18,500,000.01",
             "difference": "-0.01"},
            {"line": "total_income", "sum_of_rounded_partner_lines": "16,922,500.02", "rounded_total": "16,922,500.01",
             "difference": "-0.01"}])

if __name__ == "__main__":
    unittest.main()
