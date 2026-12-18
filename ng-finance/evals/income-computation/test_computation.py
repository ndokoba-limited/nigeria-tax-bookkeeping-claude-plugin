"""Tests for allocation to partners and the cap (D4), CRA and band tax (D5) and minimum tax (D6a step j).
Expected values come from evals/income-computation/hand/*.md, never from the code.

Run from any folder: python test_computation.py
"""
import copy
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import basis_periods as bp
import ca_disposals as cd
import capital_allowances as ca
import income_computation as ic
import income_report as rep
import money
import partner_allocation as pa
import pit_reliefs_bands as pb
import ref_rows

REFS = SCRIPTS.parent / "references" / "tax"
ROWS = ref_rows.load(REFS)
INPUTS = HERE / "inputs"
K99, K98, K97 = "K99-partnership-equal.json", "K98-partnership-unequal.json", "K97-partnership-thirds.json"
AGREED = {"OL-128": "agreed-share"}
BOTH = {"OL-128": "agreed-share", "OL-127": "carry-forward"}
FULL = [("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")]
BASE_NOTE = "partnership income plus declared other income"
APPLIED_128 = ("Assumption OL-128=agreed-share applied: allowances and charges allocated by the agreed profit share; "
               "for the accountant to confirm")
APPLIED_127 = ("Assumption OL-127=carry-forward applied: allowances above the 66 2/3% cap carried forward (OL-123); "
               "for the accountant to confirm")

def it(v):
    return {"value": v, "supplied_by": "synthetic", "date": "2026-10-22"}

def load(name=K99):
    return copy.deepcopy(money.load_json_file(INPUTS / name)["inputs"])

def rows_with(changes):
    # a copy of the reference rows with some Figure cells replaced: changes = {row_id: new figure text}
    rows = copy.deepcopy(ROWS)
    for row_id, figure in changes.items():
        rows[row_id].cells["Figure"] = figure
    return rows

def partner(code, share, other=None, years=(2023,), flag=False):
    p = {"code": code, "share": it(share)}
    if other is None:
        p["no_other_income"] = it(True)
    else:
        p["other_assessable_income"] = {str(y): it(v) for y, v in zip(years, other)}
    p["salary_and_interest_on_capital_nil"] = it(True)
    p["employment_income_at_or_below_minimum_wage"] = it(flag)
    return p

def synth_input(profits, other=None, exempt=False):
    # one partner P1, share "1", commencement 2023-01-01, calendar-year periods, no assets
    years = list(range(2023, 2023 + len(profits)))
    inp = load()
    inp["commencement_date"] = it("2023-01-01")
    inp["accounting_periods"] = [{"period": k, "start": it(s), "end": it(e), "adjusted_profit": it(v)}
                                 for k, ((s, e), v) in enumerate(zip(FULL, profits), start=1)]
    inp["years_of_assessment"] = it(years)
    inp["agro_allied_or_manufacturing"] = it(exempt)
    inp["assets"] = []
    inp["partners"] = [partner("P1", "1", other, years)]
    return inp

def run_alloc(inp, allowances, charges=None, assume=AGREED, rows=ROWS):
    # allocation with the partnership allowances and charges per YA given directly (not from assets)
    periods = bp.derive(inp, rows)
    charges = charges or [0] * len(allowances)
    totals = {p["ya"]: {"allowances": F(a), "charges": F(c)} for p, a, c in zip(periods, allowances, charges)}
    return pa.allocate(inp, rows, periods, {"totals": totals}, assume)

def fixture_alloc(inp, assume=AGREED):
    periods = bp.derive(inp, ROWS)
    ca_out = cd.apply(inp, ROWS, periods, ca.schedule(inp, ROWS, periods))
    return pa.allocate(inp, ROWS, periods, ca_out, assume)

def min_tax_doc(profit, shares=("1/23", "22/23"), flags=None):
    # K99 dates, no assets, the given adjusted profit in every accounting period, no other income
    inp = load()
    inp["assets"] = []
    for ap in inp["accounting_periods"]:
        ap["adjusted_profit"] = it(profit)
    flags = flags or [False] * len(shares)
    inp["partners"] = [partner(f"P{j}", s, flag=flag) for j, (s, flag) in enumerate(zip(shares, flags), start=1)]
    return {"client_code": "T1", "inputs": inp}

class StopCase(unittest.TestCase):
    def assertStop(self, fn, code, ref):
        with self.assertRaises(bp.StopRun) as cm:
            fn()
        self.assertEqual((cm.exception.code, cm.exception.ref), (code, ref), str(cm.exception))
        self.assertTrue(cm.exception.reason)
        return cm.exception

class FixtureAllocation(StopCase):
    KEYS = ("ya", "profit_share", "allowance_share", "charge_share", "assessable_profit",
            "other_income", "cap_a", "cap_b", "allowances_due", "allowances_deducted",
            "carried_forward", "total_income")

    def check_partner(self, out, j, code, share, lines):
        p = out["partners"][j]
        self.assertEqual(p["code"], code)
        self.assertEqual(p["share"], share)
        for k, expected in enumerate(lines):
            with self.subTest(partner=code, ya=expected[0]):
                line = p["years"][k]
                for key, want in zip(self.KEYS, expected):
                    self.assertEqual(line[key], want, f"partner {code} ya {expected[0]} key {key}")

    def test_k99_allocation(self):
        """K99 P1 and P2 (1/2 each) match hand/allocation.md for every YA (OL-001, OL-122, OL-125, OL-128 assumed)."""
        out = fixture_alloc(load(K99))
        lines = [
            (2023, F(9250000), F(788750), F(0), F(9250000), F(0), F(18500000, 3), F(18500000, 3), F(788750), F(788750), F(0), F(8461250)),
            (2024, F(13200000), F(270000), F(0), F(13200000), F(0), F(8800000), F(8800000), F(270000), F(270000), F(0), F(12930000)),
            (2025, F(15875000), F(190000), F(110000), F(15985000), F(0), F(31970000, 3), F(31970000, 3), F(190000), F(190000), F(0), F(15795000)),
        ]
        for j, code in enumerate(("P1", "P2")):
            self.check_partner(out, j, code, F(1, 2), lines)

    def test_k98_allocation(self):
        """K98 P1 (3/5) and P2 (2/5, with other income) match hand/allocation.md for every YA, including both cap readings A and B."""
        out = fixture_alloc(load(K98))
        p1_lines = [
            (2023, F(7380000), F(982500), F(0), F(7380000), F(0), F(4920000), F(4920000), F(982500), F(982500), F(0), F(6397500)),
            (2024, F(17250000), F(337500), F(0), F(17250000), F(0), F(11500000), F(11500000), F(337500), F(337500), F(0), F(16912500)),
            (2025, F(19860000), F(349500), F(0), F(19860000), F(0), F(13240000), F(13240000), F(349500), F(349500), F(0), F(19510500)),
        ]
        p2_lines = [
            (2023, F(4920000), F(655000), F(0), F(4920000), F(1200000), F(3280000), F(4080000), F(655000), F(655000), F(0), F(5465000)),
            (2024, F(11500000), F(225000), F(0), F(11500000), F(1350000), F(23000000, 3), F(25700000, 3), F(225000), F(225000), F(0), F(12625000)),
            (2025, F(13240000), F(233000), F(0), F(13240000), F(142500075, 100), F(26480000, 3), F(58660003, 6), F(233000), F(233000), F(0), F(57728003, 4)),
        ]
        self.check_partner(out, 0, "P1", F(3, 5), p1_lines)
        self.check_partner(out, 1, "P2", F(2, 5), p2_lines)

    def test_k97_allocation(self):
        """K97 P1, P2, P3 (1/3 each) match hand/allocation.md as exact fractions for every YA."""
        out = fixture_alloc(load(K97))
        lines = [
            (2023, F(2400000001, 300), F(492500), F(0), F(2400000001, 300), F(0), F(2400000001, 450), F(2400000001, 450), F(492500), F(492500), F(0), F(2252250001, 300)),
            (2024, F(1800000001, 150), F(167500), F(0), F(1800000001, 150), F(0), F(1800000001, 225), F(1800000001, 225), F(167500), F(167500), F(0), F(1774875001, 150)),
            (2025, F(4500000001, 300), F(342500, 3), F(320000, 3), F(4532000001, 300), F(0), F(4532000001, 450), F(4532000001, 450), F(342500, 3), F(342500, 3), F(0), F(4497750001, 300)),
        ]
        for j, code in enumerate(("P1", "P2", "P3")):
            self.check_partner(out, j, code, F(1, 3), lines)

    def test_allocation_kobo_text(self):
        """Allocation values that really round are shown half up to the kobo (hand/min-tax-and-rounding.md); truncation would differ."""
        cases = [
            (K97, 0, 1, "profit_share", "12,000,000.01"),
            (K97, 0, 1, "total_income", "11,832,500.01"),
            (K97, 0, 0, "cap_a", "5,333,333.34"),
            (K97, 0, 0, "total_income", "7,507,500.00"),
            (K97, 0, 2, "allowance_share", "114,166.67"),
            (K97, 0, 2, "charge_share", "106,666.67"),
            (K97, 0, 2, "total_income", "14,992,500.00"),
            (K98, 1, 2, "cap_a", "8,826,666.67"),
            (K98, 1, 2, "cap_b", "9,776,667.17"),
            (K98, 1, 2, "total_income", "14,432,000.75"),
        ]
        for name, pi, yi, key, text in cases:
            with self.subTest(fixture=name, partner=pi, ya_index=yi, key=key):
                out = fixture_alloc(load(name))
                value = out["partners"][pi]["years"][yi][key]
                self.assertEqual(rep.money_text(value), text)

class CapAndStops(StopCase):
    def test_cap_at_under_over(self):
        """Cap A = B = 2,000,000 on profit 3,000,000: due 1,999,999 and 2,000,000 run, 2,000,001 stops S13 (OL-125, OL-127)."""
        for due, deducted, total in ((1999999, F(1999999), F(1000001)), (2000000, F(2000000), F(1000000))):
            with self.subTest(due=due):
                line = run_alloc(synth_input([3000000]), [due])["partners"][0]["years"][0]
                self.assertEqual(line["cap_a"], F(2000000))
                self.assertEqual(line["cap_b"], F(2000000))
                self.assertEqual(line["allowances_deducted"], deducted)
                self.assertEqual(line["carried_forward"], F(0))
                self.assertEqual(line["total_income"], total)
        self.assertStop(lambda: run_alloc(synth_input([3000000]), [2000001]), "S13", "OL-127")

    def test_carry_forward_assumed(self):
        """With --assume OL-127=carry-forward, due 2,000,001 deducts the cap 2,000,000 and carries 1 to the next YA (OL-123, OL-127 assumed)."""
        out = run_alloc(synth_input([3000000, 3000000]), [2000001, 0], assume=BOTH)
        line0 = out["partners"][0]["years"][0]
        self.assertEqual(line0["allowances_deducted"], F(2000000))
        self.assertEqual(line0["carried_forward"], F(1))
        self.assertEqual(line0["total_income"], F(1000000))
        self.assertIn("OL-127", line0["rows"])
        line1 = out["partners"][0]["years"][1]
        self.assertEqual(line1["brought_forward"], F(1))
        self.assertEqual(out["assumptions"], [APPLIED_128, APPLIED_127])
        self.assertEqual(out["tcc_notes"], [BASE_NOTE, APPLIED_128, APPLIED_127])

    def test_exempt_carry_forward(self):
        """An agro-allied or manufacturing partner has no cap; the part above assessable income is carried forward (OL-126, OL-123)."""
        out = run_alloc(synth_input([1000000, 3000000], exempt=True), [1500000, 100000])
        line0 = out["partners"][0]["years"][0]
        self.assertEqual(line0["allowances_due"], F(1500000))
        self.assertEqual(line0["allowances_deducted"], F(1000000))
        self.assertEqual(line0["carried_forward"], F(500000))
        self.assertEqual(line0["total_income"], F(0))
        self.assertIsNone(line0["cap_a"])
        self.assertIsNone(line0["cap_b"])
        self.assertIn("OL-126", line0["rows"])
        line1 = out["partners"][0]["years"][1]
        self.assertEqual(line1["brought_forward"], F(500000))
        self.assertEqual(line1["allowances_due"], F(600000))
        self.assertEqual(line1["allowances_deducted"], F(600000))
        self.assertEqual(line1["carried_forward"], F(0))
        self.assertEqual(line1["total_income"], F(2400000))
        self.assertNotIn("OL-127", line0["rows"])
        self.assertNotIn("OL-127", line1["rows"])
        self.assertEqual(out["assumptions"], [APPLIED_128])

    def test_s26_band(self):
        """With other income 600,000 (A 2,000,000, B 2,400,000): 2,000,000 runs, 2,000,001 and 2,400,000 stop S26, 2,400,001 stops S13 (OL-125 cap base)."""
        inp = lambda: synth_input([3000000], other=[600000])
        line = run_alloc(inp(), [2000000])["partners"][0]["years"][0]
        self.assertEqual(line["cap_a"], F(2000000))
        self.assertEqual(line["cap_b"], F(2400000))
        self.assertEqual(line["allowances_deducted"], F(2000000))
        self.assertEqual(line["total_income"], F(1600000))
        for due in (2000001, 2400000):
            with self.subTest(due=due):
                self.assertStop(lambda: run_alloc(inp(), [due]), "S26", "OL-125 cap base: partnership assessable profit only")
        self.assertStop(lambda: run_alloc(inp(), [2400001]), "S13", "OL-127")

    def test_s26_band_with_carry_forward(self):
        """With --assume OL-127=carry-forward, 2,400,001 deducts A and carries 400,001; 2,200,000 still stops S26 (the band check comes first)."""
        line = run_alloc(synth_input([3000000], other=[600000]), [2400001], assume=BOTH)["partners"][0]["years"][0]
        self.assertEqual(line["allowances_deducted"], F(2000000))
        self.assertEqual(line["carried_forward"], F(400001))
        self.assertEqual(line["total_income"], F(1600000))
        self.assertStop(lambda: run_alloc(synth_input([3000000], other=[600000]), [2200000], assume=BOTH),
                        "S26", "OL-125 cap base: partnership assessable profit only")

    def test_cap_fraction_read_from_ol125(self):
        """The cap fraction is read from OL-125's Figure: at 50% due 2,000,000 on profit 3,000,000 stops S13; two rates stop S4."""
        with self.subTest(figure="50% of assessable profits"):
            rows = rows_with({"OL-125": "50% of assessable profits"})
            self.assertStop(lambda: run_alloc(synth_input([3000000]), [2000000], rows=rows), "S13", "OL-127")
        with self.subTest(figure="66⅔% or 50% of assessable profits"):
            rows = rows_with({"OL-125": "66⅔% or 50% of assessable profits"})
            self.assertStop(lambda: run_alloc(synth_input([3000000]), [1000], rows=rows), "S4", "OL-125")

    def test_s12_agreed_share_needed(self):
        """K99 has allowances and a charge to allocate, so without --assume OL-128=agreed-share it stops S12 (OL-128 OPEN)."""
        self.assertStop(lambda: fixture_alloc(load(K99), assume={}), "S12", "OL-128")

    def test_assumption_notes(self):
        """Assumption notes say 'applied' only when needed and only applied ones reach the TCC notes (OL-127, OL-128)."""
        with self.subTest(case="K99 AGREED"):
            out = fixture_alloc(load(K99), AGREED)
            self.assertEqual(out["assumptions"], [APPLIED_128])
            self.assertEqual(out["tcc_notes"], [BASE_NOTE, APPLIED_128])
        with self.subTest(case="K99 BOTH"):
            out = fixture_alloc(load(K99), BOTH)
            self.assertEqual(out["assumptions"], [APPLIED_128, "OL-127=carry-forward supplied, not needed"])
            self.assertEqual(out["tcc_notes"], [BASE_NOTE, APPLIED_128])
        with self.subTest(case="synthetic AGREED"):
            out = run_alloc(synth_input([3000000]), [0], assume=AGREED)
            self.assertEqual(out["assumptions"], ["OL-128=agreed-share supplied, not needed"])
            self.assertEqual(out["tcc_notes"], [BASE_NOTE])
        with self.subTest(case="synthetic none"):
            out = run_alloc(synth_input([3000000]), [0], assume={})
            self.assertEqual(out["assumptions"], [])
            self.assertEqual(out["tcc_notes"], [BASE_NOTE])
            self.assertEqual(out["partners"][0]["years"][0]["total_income"], F(3000000))

    def test_s20_shares(self):
        """Partner shares that do not sum to exactly 1 stop S20 (OL-001)."""
        for shares in (("1/2", "1/3"), ("1/2", "2/3")):
            with self.subTest(shares=shares):
                inp = load(K99)
                inp["partners"][0]["share"] = it(shares[0])
                inp["partners"][1]["share"] = it(shares[1])
                self.assertStop(lambda: fixture_alloc(inp), "S20", "partners")

    def test_s21_other_income_forms(self):
        """Every malformed other-income declaration stops S21 naming the input (hand/allocation.md rules)."""
        with self.subTest(case="both"):
            inp = load(K99)
            p = inp["partners"][0]
            p["other_assessable_income"] = {"2023": it(0), "2024": it(0), "2025": it(0)}
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1]")
        with self.subTest(case="neither"):
            inp = load(K99)
            p = inp["partners"][0]
            del p["no_other_income"]
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1]")
        with self.subTest(case="false"):
            inp = load(K99)
            p = inp["partners"][0]
            p["no_other_income"] = it(False)
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1].no_other_income")
        with self.subTest(case="not keyed by year"):
            inp = load(K99)
            p = inp["partners"][0]
            del p["no_other_income"]
            p["other_assessable_income"] = [it(0)]
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1].other_assessable_income")
        with self.subTest(case="year outside"):
            inp = load(K99)
            p = inp["partners"][0]
            del p["no_other_income"]
            p["other_assessable_income"] = {"2023": it(0), "2026": it(0), "2024": it(0), "2025": it(0)}
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1].other_assessable_income.2026")
        with self.subTest(case="year 2022"):
            inp = load(K99)
            p = inp["partners"][0]
            del p["no_other_income"]
            p["other_assessable_income"] = {"2023": it(0), "2022": it(0), "2024": it(0), "2025": it(0)}
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1].other_assessable_income.2022")
        with self.subTest(case="year missing"):
            inp = load(K99)
            p = inp["partners"][0]
            del p["no_other_income"]
            p["other_assessable_income"] = {"2023": it(0), "2025": it(0)}
            self.assertStop(lambda: fixture_alloc(inp), "S21", "partners[1].other_assessable_income.2024")

    def test_s22_salary_and_interest(self):
        """Salary and interest on capital not declared nil stops S22, partner by partner (OL-001)."""
        with self.subTest(case="P1 key deleted"):
            inp = load(K99)
            del inp["partners"][0]["salary_and_interest_on_capital_nil"]
            self.assertStop(lambda: fixture_alloc(inp), "S22", "partners[1].salary_and_interest_on_capital_nil")
        with self.subTest(case="P1 it(False)"):
            inp = load(K99)
            inp["partners"][0]["salary_and_interest_on_capital_nil"] = it(False)
            self.assertStop(lambda: fixture_alloc(inp), "S22", "partners[1].salary_and_interest_on_capital_nil")
        with self.subTest(case="P2 it(False)"):
            inp = load(K99)
            inp["partners"][1]["salary_and_interest_on_capital_nil"] = it(False)
            self.assertStop(lambda: fixture_alloc(inp), "S22", "partners[2].salary_and_interest_on_capital_nil")

    def test_s25_assume_whitelist(self):
        """Only OL-128=agreed-share and OL-127=carry-forward are accepted; anything else stops S25."""
        for assume, ref in (({"OL-999": "x"}, "--assume OL-999=x"), ({"OL-128": "equal"}, "--assume OL-128=equal"),
                            ({"OL-127": "agreed-share"}, "--assume OL-127=agreed-share")):
            with self.subTest(assume=assume):
                self.assertStop(lambda: fixture_alloc(load(K99), assume), "S25", ref)

def fixture_pit(name):
    inp = load(name)
    return pb.apply(inp, ROWS, fixture_alloc(inp))["partners"]

class CraAndBands(StopCase):
    def test_fixture_cra_and_tax(self):
        """CRA, chargeable income and band tax for every fixture partner and YA match hand/cra-and-bands.md (OL-006, OL-012 to OL-017)."""
        yas = (2023, 2024, 2025)
        keys = ("gross_income", "cra", "chargeable_income", "band_tax")
        k99 = [(F(8461250), F(1892250), F(6569000), F(1368560)),
               (F(12930000), F(2786000), F(10144000), F(2226560)),
               (F(15795000), F(3359000), F(12436000), F(2776640))]
        k98_p0 = [(F(6397500), F(1479500), F(4918000), F(972320)),
                  (F(16912500), F(3582500), F(13330000), F(2991200)),
                  (F(19510500), F(4102100), F(15408400), F(3490016))]
        k98_p1 = [(F(5465000), F(1293000), F(4172000), F(793280)),
                  (F(12625000), F(2725000), F(9900000), F(2168000)),
                  (F(57728003, 4), F(61728003, 20), F(56728003, 5), F(314368018, 125))]
        k97 = [(F(2252250001, 300), F(2552250001, 1500), F(2177250001, 375), F(3704500002, 3125)),
               (F(1774875001, 150), F(1924875001, 750), F(3474750002, 375), F(6299500004, 3125)),
               (F(4497750001, 300), F(4797750001, 1500), F(4422750001, 375), F(8195500002, 3125))]
        for name, j, lines in ((K99, 0, k99), (K99, 1, k99), (K98, 0, k98_p0), (K98, 1, k98_p1),
                               (K97, 0, k97), (K97, 1, k97), (K97, 2, k97)):
            for k, expected in enumerate(lines):
                with self.subTest(fixture=name, partner=j, ya=yas[k]):
                    line = fixture_pit(name)[j]["years"][k]
                    self.assertEqual(line["ya"], yas[k])
                    for key, want in zip(keys, expected):
                        self.assertEqual(line[key], want, f"fixture {name} partner {j} ya {yas[k]} key {key}")

    def test_fixture_kobo_text(self):
        """CRA and tax values that really round are shown half up to the kobo (hand/cra-and-bands.md, hand/min-tax-and-rounding.md)."""
        cases = [(K97, 0, 0, "band_tax", "1,185,440.00"),
                 (K97, 0, 1, "chargeable_income", "9,266,000.01"),
                 (K97, 0, 1, "band_tax", "2,015,840.00"),
                 (K97, 0, 2, "chargeable_income", "11,794,000.00"),
                 (K97, 0, 2, "band_tax", "2,622,560.00"),
                 (K98, 1, 2, "cra", "3,086,400.15"),
                 (K98, 1, 2, "chargeable_income", "11,345,600.60"),
                 (K98, 1, 2, "band_tax", "2,514,944.14")]
        for name, j, k, key, text in cases:
            with self.subTest(fixture=name, partner=j, ya_index=k, key=key):
                value = fixture_pit(name)[j]["years"][k][key]
                self.assertEqual(rep.money_text(value), text)

    def test_all_band_boundaries(self):
        """Band tax at, 1 under and 1 over every threshold, and at 0, matches hand/cra-and-bands.md (OL-012 to OL-017)."""
        cases = [(299999, F(2099993, 100), "20,999.93"),
                 (300000, F(21000), "21,000.00"),
                 (300001, F(2100011, 100), "21,000.11"),
                 (599999, F(5399989, 100), "53,999.89"),
                 (600000, F(54000), "54,000.00"),
                 (600001, F(5400015, 100), "54,000.15"),
                 (1099999, F(12899985, 100), "128,999.85"),
                 (1100000, F(129000), "129,000.00"),
                 (1100001, F(12900019, 100), "129,000.19"),
                 (1599999, F(22399981, 100), "223,999.81"),
                 (1600000, F(224000), "224,000.00"),
                 (1600001, F(22400021, 100), "224,000.21"),
                 (3199999, F(55999979, 100), "559,999.79"),
                 (3200000, F(560000), "560,000.00"),
                 (3200001, F(56000024, 100), "560,000.24"),
                 (0, F(0), "0.00")]
        bands = pb.bands(ROWS, 2023)
        for chargeable, tax, text in cases:
            with self.subTest(ya=2023, chargeable=chargeable):
                got = pb.band_tax(F(chargeable), bands)[1]
                self.assertEqual(got, tax)
                self.assertEqual(rep.money_text(got), text)
        for ya in (2024, 2025):
            bands = pb.bands(ROWS, ya)
            for chargeable, tax, _text in cases:
                with self.subTest(ya=ya, chargeable=chargeable):
                    self.assertEqual(pb.band_tax(F(chargeable), bands)[1], tax)

    def test_floor_at_zero(self):
        """Chargeable income is floored at zero; 250,001 gives chargeable 0.80 and tax 0.056, shown 0.06 (hand/cra-and-bands.md)."""
        for total, cra, chargeable, tax in ((0, F(200000), F(0), F(0)),
                                            (200000, F(240000), F(0), F(0)),
                                            (250000, F(250000), F(0), F(0)),
                                            (250001, F(1250001, 5), F(4, 5), F(7, 125))):
            with self.subTest(total=total):
                out = pb.compute(F(total), ROWS, 2023)
                self.assertEqual(out["cra"], cra)
                self.assertEqual(out["chargeable_income"], chargeable)
                self.assertEqual(out["band_tax"], tax)
        self.assertEqual(rep.money_text(F(7, 125)), "0.06")

    def test_half_kobo_rounds_up(self):
        """Band tax on chargeable 0.50 is 0.035 exactly and is shown 0.04, half up (hand/min-tax-and-rounding.md)."""
        tax = pb.band_tax(F(1, 2), pb.bands(ROWS, 2023))[1]
        self.assertEqual(tax, F(7, 200))
        self.assertEqual(rep.money_text(tax), "0.04")

    def test_s24_reliefs(self):
        """Any OL-010 or OL-011 relief amount, at the top level or on a partner, stops S24."""
        for key in ("pension_contribution", "exempt_deductions", "nhf_contribution", "nhis_contribution",
                    "life_assurance_premium", "national_pension_contribution", "gratuities"):
            with self.subTest(level="top", key=key):
                inp = load(K99); inp[key] = it(1000)
                self.assertStop(lambda: pb.check_reliefs(inp), "S24", key)
            with self.subTest(level="partner", key=key):
                inp = load(K99); inp["partners"][1][key] = it(1000)
                self.assertStop(lambda: pb.check_reliefs(inp), "S24", "partners[2]." + key)

    def test_s4_changed_ol006(self):
        """A changed OL-006 Figure stops S4, including a 'plus' in the wrong place or twice (OL-006)."""
        figures = ("₦200,000 plus 1% of gross income (higher), or 20% of gross income",
                   "₦200,000 or 1% of gross income (higher), plus 20% of gross income plus",
                   "₦200,000 or 1% of gross income (higher) 20% of gross income",
                   "₦200,000 or 1% of gross income (higher), plus 20% plus 5% of gross income",
                   "₦200,000 or of gross income (higher), plus 20% of gross income",
                   "₦200,000 or ₦1,000 or 1% of gross income (higher), plus 20% of gross income",
                   "₦200,000 or 1% of gross income (higher), plus 120% of gross income",
                   "200,000 or 1% of gross income (higher), plus 20% of gross income")
        for figure in figures:
            with self.subTest(figure=figure):
                rows = rows_with({"OL-006": figure})
                self.assertStop(lambda: pb.compute(F(8461250), rows, 2023), "S4", "OL-006")

    def test_ol006_figure_is_read(self):
        """CRA uses OL-006's Figure, not a fixed value: ₦300,000 as the floor gives CRA 1,992,250 on 8,461,250."""
        rows = rows_with({"OL-006": "₦300,000 or 1% of gross income (higher), plus 20% of gross income"})
        self.assertEqual(pb.compute(F(8461250), rows, 2023)["cra"], F(1992250))

    def test_s4_changed_band_figures(self):
        """A changed band Figure stops S4: wrong first word, wrong 'above' threshold, two rates, no ₦ amount, a rate above 100% (OL-012 to OL-017)."""
        cases = (("OL-012", "next ₦300,000 at 7%"), ("OL-017", "above ₦3,000,000 at 24%"), ("OL-013", "next ₦300,000 at 11% and 12%"), ("OL-014", "next 500,000 at 15%"), ("OL-017", "above ₦3,200,000 at 124%"), ("OL-016", "first ₦1,600,000 at 21%"))
        for row, figure in cases:
            with self.subTest(row=row, figure=figure):
                rows = rows_with({row: figure})
                self.assertStop(lambda: pb.bands(rows, 2023), "S4", row)

    def test_band_figure_is_read(self):
        """Band tax uses the band Figures, not fixed values: OL-016 at 22% gives 576,000 on 3,200,000."""
        rows = rows_with({"OL-016": "next ₦1,600,000 at 22%"})
        self.assertEqual(pb.band_tax(F(3200000), pb.bands(rows, 2023))[1], F(576000))

    def test_class_rows_110_to_112(self):
        """Rates for class rows OL-110 and OL-112 are read from the rows (Tables I and II); OL-111 (OPEN) stops S8."""
        def one(class_row):
            inp = load(K99)
            inp["assets"] = [{"id": "X1", "description": "test", "class_row": it(class_row), "cost": it(2000000),
                              "date_incurred": it("2023-03-10"), "date_first_used": it("2023-03-20"),
                              "business_use_share": it("1"), "connected_seller": it(False), "disposal": it(None)}]
            return ca.schedule(inp, ROWS, bp.derive(inp, ROWS))
        for class_row, rates in (("OL-110", (F(25, 100), F(20, 100))), ("OL-112", (F(20, 100), F(1, 3)))):
            with self.subTest(class_row=class_row):
                a = one(class_row)[0]
                self.assertEqual((a["initial_rate"], a["annual_rate"]), rates)
        self.assertStop(lambda: one("OL-111"), "S8", "OL-111")

class MinimumTax(StopCase):
    def test_equal_does_not_stop(self):
        """Minimum tax equal to band tax (adjusted profit 7,000,000, P1 share 1/23) does not stop: the test is strictly above (OL-018)."""
        r = ic.compute(min_tax_doc(7000000), ROWS, {}, REFS)
        for line in r["computation"][0]["years"]:
            with self.subTest(ya=line["ya"]):
                self.assertEqual(line["min_tax"], F(70000, 23))
                self.assertEqual(line["band_tax"], F(70000, 23))
                self.assertIs(line["min_tax_binds"], False)
                self.assertEqual(line["tax_payable"], F(70000, 23))
                self.assertEqual(line["min_tax_rate"], F(1, 100))
        self.assertEqual([line["ya"] for line in r["computation"][0]["years"]], [2023, 2024, 2025])

    def test_one_kobo_above_stops_s14(self):
        """Minimum tax one kobo above band tax (adjusted profit 6,999,995) stops S14 at P1 in YA 2023 (OL-018)."""
        err = self.assertStop(lambda: ic.compute(min_tax_doc(6999995), ROWS, {}, REFS), "S14", "OL-018")
        self.assertEqual(err.step, "j")
        self.assertIn("P1", err.reason)
        self.assertIn("2023", err.reason)

    def test_profit_one_stops_profit_zero_runs(self):
        """Profit 1 (no chargeable income, minimum tax 0.01) stops S14; profit 0 runs with tax 0 (OL-018)."""
        self.assertStop(lambda: ic.compute(min_tax_doc(1, shares=("1",)), ROWS, {}, REFS), "S14", "OL-018")
        r = ic.compute(min_tax_doc(0, shares=("1",)), ROWS, {}, REFS)
        for line in r["computation"][0]["years"]:
            with self.subTest(ya=line["ya"]):
                self.assertEqual(line["total_income"], F(0))
                self.assertEqual(line["min_tax"], F(0))
                self.assertEqual(line["tax_payable"], F(0))

    def test_s15_before_s14(self):
        """The minimum-wage flag stops S15 before minimum tax is tested (OL-019, OL-020; stop order j)."""
        doc = min_tax_doc(1, shares=("1",), flags=[True])
        err = self.assertStop(lambda: ic.compute(doc, ROWS, {}, REFS), "S15", "partners[1].employment_income_at_or_below_minimum_wage")
        self.assertEqual(err.step, "j")
        doc = min_tax_doc(1, shares=("1",), flags=[False])
        self.assertStop(lambda: ic.compute(doc, ROWS, {}, REFS), "S14", "OL-018")

    def test_fixture_minimum_tax(self):
        """K98 P2 YA 2025 minimum tax is 144,320.0075, shown 144,320.01, and does not bind (hand/full-computation.md)."""
        r = ic.compute({"client_code": "K98", "inputs": load(K98)}, ROWS, AGREED, REFS)
        line = r["computation"][1]["years"][2]
        self.assertEqual(line["ya"], 2025)
        self.assertEqual(line["min_tax"], F(57728003, 400))
        self.assertEqual(rep.money_text(line["min_tax"]), "144,320.01")
        self.assertEqual(line["tax_payable"], F(314368018, 125))
        self.assertEqual(rep.money_text(line["tax_payable"]), "2,514,944.14")
        self.assertIs(line["min_tax_binds"], False)

    def test_ol018_rate_is_read(self):
        """The minimum tax rate is read from OL-018: at 2% the equality case stops S14; two rates stop S4."""
        rows = rows_with({"OL-018": "2% of total income"})
        self.assertStop(lambda: ic.compute(min_tax_doc(7000000), rows, {}, REFS), "S14", "OL-018")
        rows = rows_with({"OL-018": "1% or 2% of total income"})
        self.assertStop(lambda: ic.compute(min_tax_doc(7000000), rows, {}, REFS), "S4", "OL-018")

if __name__ == "__main__":
    unittest.main()
