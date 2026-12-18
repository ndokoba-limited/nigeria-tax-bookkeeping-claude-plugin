"""Tests for basis periods (D1), capital allowances (D2), part use and disposals (D3), and the number formats,
CRA and band edges added in review. Expected values come from evals/income-computation/hand/*.md, never from the code.

Run from any folder: python test_basis_and_allowances.py
"""
import copy
import sys
import unittest
from datetime import date
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import basis_periods as bp
import ca_disposals as cd
import capital_allowances as ca
import income_report as rep
import money
import pit_reliefs_bands as pb
import ref_rows

REFS = SCRIPTS.parent / "references" / "tax"
ROWS = ref_rows.load(REFS)
INPUTS = HERE / "inputs"
D = date.fromisoformat
K99, K98, K97 = "K99-partnership-equal.json", "K98-partnership-unequal.json", "K97-partnership-thirds.json"

def it(v):
    return {"value": v, "supplied_by": "synthetic", "date": "2026-10-22"}

def load(name=K99):
    return copy.deepcopy(money.load_json_file(INPUTS / name)["inputs"])

def set_periods(inp, commencement, spans, years=None):
    inp["commencement_date"] = it(commencement)
    inp["accounting_periods"] = [{"period": k, "start": it(s), "end": it(e), "adjusted_profit": it(1000000)}
                                 for k, (s, e) in enumerate(spans, start=1)]
    if years is not None:
        inp["years_of_assessment"] = it(years)
    return inp

def supplied(inp, pairs):
    inp["basis_periods"] = [{"ya": y, "start": it(s), "end": it(e)} for y, (s, e) in pairs]
    return inp

def one_asset(inp, class_row="OL-107", cost=2000000, incurred="2023-03-10", first_used="2023-03-20",
              disposal=None, value=100, share="1", connected=False):
    inp["assets"] = [{"id": "X1", "description": "test", "class_row": it(class_row), "cost": it(cost),
                      "date_incurred": it(incurred), "date_first_used": it(first_used),
                      "business_use_share": it(share), "connected_seller": it(connected),
                      "disposal": it(None) if disposal is None else
                      {"disposal_date": it(disposal), "disposal_value": it(value)}}]
    return inp

def schedule(inp):
    return ca.schedule(inp, ROWS, bp.derive(inp, ROWS))

def disposals(inp):
    periods = bp.derive(inp, ROWS)
    return cd.apply(inp, ROWS, periods, ca.schedule(inp, ROWS, periods))

FULL = [("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")]
EARLY = [("2022-12-31", "2023-12-30"), ("2023-12-31", "2024-12-29"), ("2024-12-30", "2025-12-29")]

class StopCase(unittest.TestCase):
    def assertStop(self, fn, code, ref):
        with self.assertRaises(bp.StopRun) as cm:
            fn()
        self.assertEqual((cm.exception.code, cm.exception.ref), (code, ref), str(cm.exception))
        self.assertTrue(cm.exception.reason)

class BasisPeriods(StopCase):
    def test_nine_basis_periods(self):
        """The nine basis periods of K99, K98 and K97 match hand/basis-periods.md (s.24)."""
        expected = {
            K99: [(2023, 1, "s.24(a)", D("2023-03-01"), D("2023-12-31"), 1, F(18500000)),
                  (2024, 2, "s.24(b)", D("2024-01-01"), D("2024-12-31"), 2, F(26400000)),
                  (2025, 3, "s.24(c)", D("2025-01-01"), D("2025-12-31"), 3, F(31750000))],
            K98: [(2023, 1, "s.24(a)", D("2023-07-01"), D("2023-12-31"), 1, F(12300000)),
                  (2024, 2, "s.24(b)", D("2024-01-01"), D("2024-12-31"), 2, F(28750000)),
                  (2025, 3, "s.24(c)", D("2025-01-01"), D("2025-12-31"), 3, F(33100000))],
            K97: [(2023, 1, "s.24(a)", D("2023-05-15"), D("2023-12-31"), 1, F(2400000001, 100)),
                  (2024, 2, "s.24(b)", D("2024-01-01"), D("2024-12-31"), 2, F(3600000002, 100)),
                  (2025, 3, "s.24(c)", D("2025-01-01"), D("2025-12-31"), 3, F(4500000001, 100))],
        }
        for name, want in expected.items():
            with self.subTest(file=name):
                periods = bp.derive(load(name), ROWS)
                got = [(p["ya"], p["year_number"], p["rule"], p["start"], p["end"], p["period"], p["adjusted_profit"])
                       for p in periods]
                self.assertEqual(got, want)
                for p in periods:
                    self.assertEqual(p["rows"], ["OL-004", "OL-091"])

    def test_commencement_1_january_2023_runs(self):
        """Commencement 2023-01-01 with a first period of exactly 12 months runs (S23 boundary; 12-month rule)."""
        periods = bp.derive(set_periods(load(), "2023-01-01", FULL), ROWS)
        self.assertEqual([(p["start"], p["end"]) for p in periods], [(D(s), D(e)) for s, e in FULL])

    def test_commencement_31_december_2022_stops_s23(self):
        """Commencement 2022-12-31 stops S23 without accountant-supplied basis periods."""
        self.assertStop(lambda: bp.derive(set_periods(load(), "2022-12-31", EARLY), ROWS),
                        "S23", "commencement_date")

    def test_supplied_basis_periods_run(self):
        """With accountant-supplied basis periods, commencement 2022-12-31 runs with rule accountant-supplied."""
        periods = bp.derive(supplied(set_periods(load(), "2022-12-31", EARLY), zip((2023, 2024, 2025), EARLY)), ROWS)
        self.assertEqual([p["rule"] for p in periods], ["accountant-supplied"] * 3)
        self.assertEqual([p["period"] for p in periods], [1, 2, 3])

    def test_period_over_twelve_months_stops_s18(self):
        """A first period of 12 months plus one day stops S18 (12-month rule)."""
        spans = [("2023-01-01", "2024-01-01"), ("2024-01-02", "2024-12-31"), ("2025-01-01", "2025-12-31")]
        self.assertStop(lambda: bp.derive(set_periods(load(), "2023-01-01", spans), ROWS),
                        "S18", "accounting_periods[1].end")

    def test_gap_and_overlap_stop_s18(self):
        """A one-day gap and a one-day overlap between accounting periods both stop S18."""
        gap = [("2023-03-01", "2023-12-31"), ("2024-01-02", "2024-12-31"), ("2025-01-01", "2025-12-31")]
        overlap = [("2023-03-01", "2023-12-31"), ("2023-12-31", "2024-12-30"), ("2024-12-31", "2025-12-30")]
        for case, spans in (("gap", gap), ("overlap", overlap)):
            with self.subTest(case=case):
                self.assertStop(lambda: bp.derive(set_periods(load(), "2023-03-01", spans), ROWS),
                                "S18", "accounting_periods[2].start")

    def test_period_1_must_start_on_commencement(self):
        """Period 1 starting a day after commencement stops S18."""
        spans = [("2023-03-02", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")]
        self.assertStop(lambda: bp.derive(set_periods(load(), "2023-03-01", spans), ROWS),
                        "S18", "accounting_periods[1].start")

    def test_period_straddling_1_may_2023_runs(self):
        """A period straddling 1 May 2023 runs (only OL-008/OL-009 change that day)."""
        spans = [("2023-04-15", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")]
        periods = bp.derive(set_periods(load(), "2023-04-15", spans), ROWS)
        self.assertEqual(periods[0]["start"], D("2023-04-15"))
        self.assertEqual(periods[0]["end"], D("2023-12-31"))

    def test_year_before_commencement_stops_s18(self):
        """A YA before the commencement year stops S18."""
        spans = [("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")]
        self.assertStop(lambda: bp.derive(set_periods(load(), "2024-01-01", spans), ROWS),
                        "S18", "years_of_assessment")

    def test_leap_day_start(self):
        """A period starting 29 February may end 28 February next year, not 1 March (12-month rule)."""
        periods = bp.derive(set_periods(load(), "2024-02-29", [("2024-02-29", "2025-02-28")], years=[2024]), ROWS)
        self.assertEqual([(p["start"], p["end"]) for p in periods], [(D("2024-02-29"), D("2025-02-28"))])
        self.assertStop(lambda: bp.derive(set_periods(load(), "2024-02-29", [("2024-02-29", "2025-03-01")], years=[2024]), ROWS),
                        "S18", "accounting_periods[1].end")

    def test_cessation_stops_s7(self):
        """A cessation date stops S7 (OL-005)."""
        inp = load()
        inp["cessation_date"] = it("2025-06-30")
        self.assertStop(lambda: bp.derive(inp, ROWS), "S7", "cessation_date")

    def test_loss_stops_s6_but_zero_runs(self):
        """Adjusted profit -1 stops S6 (s.36 not tabled); 0 is not a loss and runs."""
        loss = set_periods(load(), "2023-01-01", FULL)
        loss["accounting_periods"][0]["adjusted_profit"] = it(money.load_json('{"x": -1}')["x"])
        self.assertStop(lambda: bp.derive(loss, ROWS), "S6", "accounting_periods[1].adjusted_profit")
        zero = set_periods(load(), "2023-01-01", FULL)
        zero["accounting_periods"][0]["adjusted_profit"] = it(0)
        bp.derive(zero, ROWS)

    def test_years_outside_stop(self):
        """YA 2026 stops S1 and YA 2022 stops S2."""
        for yas, code in (([2023, 2024, 2026], "S1"), ([2022, 2023], "S2")):
            with self.subTest(years=yas):
                inp = load()
                inp["years_of_assessment"] = it(yas)
                self.assertStop(lambda: bp.derive(inp, ROWS), code, "years_of_assessment")

    def test_missing_supplied_by_stops_s5(self):
        """An input item without supplied_by stops S5."""
        inp = load()
        del inp["commencement_date"]["supplied_by"]
        self.assertStop(lambda: bp.derive(inp, ROWS), "S5", "commencement_date")

    def test_years_must_be_strictly_ascending(self):
        """Years not strictly ascending stop S5; [2023, 2025] is ascending and runs in D1."""
        for yas in ([2024, 2023], [2023, 2023, 2024], [2023, 2025, 2024]):
            with self.subTest(years=yas):
                inp = load()
                inp["years_of_assessment"] = it(yas)
                self.assertStop(lambda: bp.derive(inp, ROWS), "S5", "years_of_assessment")
        inp = load()
        inp["years_of_assessment"] = it([2023, 2025])
        periods = bp.derive(inp, ROWS)
        self.assertEqual([p["ya"] for p in periods], [2023, 2025])

    def test_supplied_path_checks(self):
        """On the supplied path: the same accounting period twice or overlapping supplied periods stop S18 naming OL-092; a gap or a 12-month-plus period stops S18; a period matching no accounting period stops S18."""
        gap_spans = [("2022-12-31", "2023-12-30"), ("2024-01-01", "2024-12-29"), ("2024-12-30", "2025-12-29")]
        long_spans = [("2022-12-31", "2023-12-31"), ("2024-01-01", "2024-12-30"), ("2024-12-31", "2025-12-30")]
        cases = [
            ("same period twice", EARLY, [(2023, EARLY[0]), (2024, EARLY[0]), (2025, EARLY[2])], "OL-092"),
            ("overlapping supplied", EARLY, [(2023, EARLY[0]), (2024, ("2023-12-15", "2024-12-29")), (2025, EARLY[2])], "OL-092"),
            ("gap", gap_spans, [(2023, gap_spans[0]), (2024, gap_spans[1]), (2025, gap_spans[2])], "accounting_periods[2].start"),
            ("over twelve months", long_spans, [(2023, long_spans[0]), (2024, long_spans[1]), (2025, long_spans[2])], "accounting_periods[1].end"),
            ("no matching period", EARLY, [(2023, ("2022-12-31", "2023-12-29")), (2024, EARLY[1]), (2025, EARLY[2])], "basis_periods"),
        ]
        for case, spans, pairs, ref in cases:
            with self.subTest(case=case):
                self.assertStop(lambda: bp.derive(supplied(set_periods(load(), "2022-12-31", spans), pairs), ROWS),
                                "S18", ref)

class Allowances(StopCase):
    def test_nine_assets(self):
        """All nine assets match hand/capital-allowances.md (OL-096, OL-098, OL-100, OL-101)."""
        expected = {
            "A1": ("OL-107", 2023, [F(400000), F(0), F(0)], [F(160000), F(160000), F(0)],
                   [F(1440000), F(1280000), F(1280000)], 2025, F(1280000)),
            "A2": ("OL-110", 2023, [F(750000), F(0), F(0)], [F(450000)] * 3,
                   [F(1800000), F(1350000), F(900000)], None, None),
            "A3": ("OL-109", 2023, [F(75000), F(0), F(0)], [F(42500)] * 3,
                   [F(382500), F(340000), F(297500)], None, None),
        }
        for name in (K99, K98, K97):
            with self.subTest(file=name):
                by_id = {a["id"]: a for a in schedule(load(name))}
                for aid, want in expected.items():
                    class_row, first_use_ya, initial, annual, residue_end, disposal_ya, residue_at_disposal = want
                    a = by_id[aid]
                    self.assertEqual(a["class_row"], class_row)
                    self.assertEqual(a["first_use_ya"], first_use_ya)
                    self.assertEqual([y["initial"] for y in a["years"]], initial)
                    self.assertEqual([y["annual"] for y in a["years"]], annual)
                    self.assertEqual([y["residue_end"] for y in a["years"]], residue_end)
                    self.assertEqual(a["disposal_ya"], disposal_ya)
                    self.assertEqual(a["residue_at_disposal"], residue_at_disposal)

    def test_pre_trading_spend_deemed_incurred_on_commencement(self):
        """A3, bought before trading, is deemed incurred on the commencement date (OL-094)."""
        for name, commencement in ((K99, "2023-03-01"), (K98, "2023-07-01"), (K97, "2023-05-15")):
            with self.subTest(file=name):
                a3 = {a["id"]: a for a in schedule(load(name))}["A3"]
                self.assertTrue(a3["deemed_incurred"])
                self.assertEqual(a3["incurred"], D(commencement))
                self.assertIn("OL-094", a3["rows"])

    def test_totals(self):
        """Totals per year are 1,877,500 / 652,500 / 492,500 in every file (hand/capital-allowances.md)."""
        for name in (K99, K98, K97):
            with self.subTest(file=name):
                self.assertEqual(ca.totals(schedule(load(name))),
                                 {2023: F(1877500), 2024: F(652500), 2025: F(492500)})

    def test_short_first_period_full_annual_allowance(self):
        """K98's six-month first period gets the full annual allowance (no proration; accountant question)."""
        by_id = {a["id"]: a for a in schedule(load(K98))}
        self.assertEqual(by_id["A2"]["years"][0]["annual"], F(450000))
        self.assertEqual(by_id["A1"]["years"][0]["annual"], F(160000))

    def test_first_use_last_day_and_day_after(self):
        """First use on the last day of a basis period puts the initial allowance in that YA; the day after moves it to the next (OL-096, OL-100)."""
        a = schedule(one_asset(load(), first_used="2023-12-31"))[0]
        self.assertEqual(a["first_use_ya"], 2023)
        self.assertEqual(a["years"][0]["initial"], F(400000))
        self.assertEqual(a["years"][0]["annual"], F(160000))
        a = schedule(one_asset(load(), incurred="2023-12-20", first_used="2024-01-01"))[0]
        self.assertEqual(a["first_use_ya"], 2024)
        self.assertEqual(a["years"][0]["initial"], F(0))
        self.assertEqual(a["years"][0]["annual"], F(0))
        self.assertEqual(a["years"][1]["initial"], F(400000))
        self.assertEqual(a["years"][1]["annual"], F(160000))
        self.assertEqual(a["years"][2]["annual"], F(160000))
        self.assertEqual(a["years"][2]["residue_end"], F(1280000))

    def test_ten_naira_retention(self):
        """The annual allowance is reduced so the residue stays at 10 (OL-099)."""
        for cost, initial, annual, residue_end in (
                (300, [F(60), F(0), F(0)], [F(80), F(80), F(70)], [F(160), F(80), F(10)]),
                (270, None, [F(72), F(72), F(62)], [F(144), F(72), F(10)])):
            with self.subTest(cost=cost):
                a = schedule(one_asset(load(), class_row="OL-112", cost=cost))[0]
                if initial is not None:
                    self.assertEqual([y["initial"] for y in a["years"]], initial)
                self.assertEqual([y["annual"] for y in a["years"]], annual)
                self.assertEqual([y["residue_end"] for y in a["years"]], residue_end)

    def test_disposal_dates(self):
        """A disposal on the basis period end gives no annual allowance for that YA; the day after does; a disposal in the first-use period gives no allowance (OL-100)."""
        a = schedule(one_asset(load(), disposal="2024-12-31"))[0]
        self.assertEqual(a["disposal_ya"], 2024)
        self.assertEqual(a["years"][1]["annual"], F(0))
        self.assertEqual(a["residue_at_disposal"], F(1440000))
        self.assertEqual(a["years"][2]["note"], "disposed of")
        a = schedule(one_asset(load(), disposal="2025-01-01"))[0]
        self.assertEqual(a["disposal_ya"], 2025)
        self.assertEqual(a["years"][1]["annual"], F(160000))
        self.assertEqual(a["years"][2]["annual"], F(0))
        self.assertEqual(a["residue_at_disposal"], F(1280000))
        a = schedule(one_asset(load(), disposal="2023-12-31"))[0]
        self.assertEqual(a["disposal_ya"], 2023)
        self.assertEqual(a["years"][0]["initial"], F(0))
        self.assertEqual(a["years"][0]["annual"], F(0))
        self.assertEqual(a["residue_at_disposal"], F(2000000))

    def test_stops(self):
        """Connected seller S10; OL-108 and OL-111 S8; OL-116 and OL-103 S9; first use before commencement S5; disposal before first use S5; first use outside the computed years S18."""
        cases = [
            ("connected seller", lambda: schedule(one_asset(load(), connected=True)),
             "S10", "assets[1].connected_seller"),
            ("OL-108", lambda: schedule(one_asset(load(), class_row="OL-108")), "S8", "OL-108"),
            ("OL-111", lambda: schedule(one_asset(load(), class_row="OL-111")), "S8", "OL-111"),
            ("OL-116", lambda: schedule(one_asset(load(), class_row="OL-116")), "S9", "assets[1].class_row"),
            ("OL-103", lambda: schedule(one_asset(load(), class_row="OL-103")), "S9", "assets[1].class_row"),
            ("first use before commencement",
             lambda: schedule(one_asset(load(), incurred="2023-02-01", first_used="2023-02-15")),
             "S5", "assets[1].date_first_used"),
            ("disposal before first use",
             lambda: schedule(one_asset(load(), disposal="2023-03-15")),
             "S5", "assets[1].disposal.disposal_date"),
        ]
        for case, fn, code, ref in cases:
            with self.subTest(case=case):
                self.assertStop(fn, code, ref)
        inp = load()
        inp["years_of_assessment"] = it([2024, 2025])
        with self.subTest(case="first use outside the computed years"):
            self.assertStop(lambda: schedule(inp), "S18", "assets[1].date_first_used")

    def test_class_rows_104_to_109(self):
        """Rates for class rows OL-104 to OL-109 are read from the rows (Tables I and II); OL-108 stops S8."""
        expected = {"OL-104": (F(5, 100), F(10, 100)), "OL-105": (F(15, 100), F(10, 100)),
                    "OL-106": (F(20, 100), F(10, 100)), "OL-107": (F(20, 100), F(10, 100)),
                    "OL-109": (F(15, 100), F(10, 100))}
        for class_row, rates in expected.items():
            with self.subTest(class_row=class_row):
                a = schedule(one_asset(load(), class_row=class_row))[0]
                self.assertEqual((a["initial_rate"], a["annual_rate"]), rates)
        self.assertStop(lambda: schedule(one_asset(load(), class_row="OL-108")), "S8", "OL-108")

class PartUseAndDisposals(StopCase):
    def test_three_fixtures_totals(self):
        """Allowances and charges per YA after part use match hand/disposals-and-part-use.md."""
        expected = {
            K99: {2023: (F(1577500), F(0)), 2024: (F(540000), F(0)), 2025: (F(380000), F(220000))},
            K98: {2023: (F(1637500), F(0)), 2024: (F(562500), F(0)), 2025: (F(582500), F(0))},
            K97: {2023: (F(1477500), F(0)), 2024: (F(502500), F(0)), 2025: (F(342500), F(320000))},
        }
        for name, want in expected.items():
            with self.subTest(file=name):
                totals = disposals(load(name))["totals"]
                got = {ya: (t["allowances"], t["charges"]) for ya, t in totals.items()}
                self.assertEqual(got, want)

    def test_motor_vehicle_part_use(self):
        """A2's allowances are multiplied by its business-use share (OL-117)."""
        expected = {K99: (F(562500), F(337500)), K98: (F(600000), F(360000)), K97: (F(500000), F(300000))}
        for name, (initial, annual) in expected.items():
            with self.subTest(file=name):
                a2 = {a["id"]: a for a in disposals(load(name))["assets"]}["A2"]
                self.assertEqual(a2["years"][0]["initial"], initial)
                self.assertEqual([y["annual"] for y in a2["years"]], [annual] * 3)
                self.assertEqual(a2["years"][1]["initial"], F(0))

    def test_plant_balancing_item(self):
        """A1's balancing item in YA 2025 and its 720,000 cap base match the hand file (OL-102)."""
        expected = {K99: (F(0), F(220000)), K98: (F(180000), F(0)), K97: (F(0), F(320000))}
        for name, want in expected.items():
            with self.subTest(file=name):
                a1 = {a["id"]: a for a in disposals(load(name))["assets"]}["A1"]
                self.assertEqual((a1["years"][2]["balancing_allowance"], a1["years"][2]["balancing_charge"]), want)
                self.assertEqual(a1["allowances_made_before_disposal"], F(720000))
                for y in a1["years"][:2]:
                    self.assertEqual((y["balancing_allowance"], y["balancing_charge"]), (F(0), F(0)))
                self.assertEqual(a1["rows"], ["OL-117", "OL-102", "OL-103"])

    def test_assumption_notes(self):
        """Both assumption notes are printed (OL-121; OL-116 and OL-103)."""
        for name in (K99, K98, K97):
            with self.subTest(file=name):
                notes = disposals(load(name))["notes"]
                self.assertEqual(len(notes), 2)
                self.assertIn("OL-121", notes[0])
                self.assertIn("OL-116", notes[1])
                self.assertIn("OL-103", notes[1])

    def test_charge_cap_cases(self):
        """The balancing charge is capped at allowances made: 2,000,000 gives 720,000; 2,000,001 and 2,500,000 are capped at 720,000; 1,999,999 gives 719,999 (OL-102)."""
        for value, ba, bc in ((2000000, F(0), F(720000)), (2000001, F(0), F(720000)),
                              (1999999, F(0), F(719999)), (2500000, F(0), F(720000))):
            with self.subTest(value=value):
                out = disposals(one_asset(load(), disposal="2025-06-30", value=value))
                y = out["assets"][0]["years"][2]
                self.assertEqual((y["balancing_allowance"], y["balancing_charge"]), (ba, bc))
                self.assertEqual(out["totals"][2025], {"allowances": ba, "charges": bc})

    def test_value_equal_to_residue_and_zero(self):
        """A value equal to the residue gives no item; a value of zero gives a balancing allowance of 1,280,000."""
        for value, ba, bc in ((1280000, F(0), F(0)), (0, F(1280000), F(0))):
            with self.subTest(value=value):
                y = disposals(one_asset(load(), disposal="2025-06-30", value=value))["assets"][0]["years"][2]
                self.assertEqual((y["balancing_allowance"], y["balancing_charge"]), (ba, bc))

    def test_part_use_without_disposal_and_share_zero(self):
        """A part-use asset with no disposal gets its share of each allowance; a share of 0 gives nil allowances."""
        a = disposals(one_asset(load(), share="3/4"))["assets"][0]
        self.assertEqual([(y["initial"], y["annual"], y["balancing_allowance"], y["balancing_charge"]) for y in a["years"]],
                         [(F(300000), F(120000), F(0), F(0)), (F(0), F(120000), F(0), F(0)), (F(0), F(120000), F(0), F(0))])
        self.assertEqual(a["rows"], ["OL-117"])
        a = disposals(one_asset(load(), share="0"))["assets"][0]
        for y in a["years"]:
            self.assertEqual((y["initial"], y["annual"]), (F(0), F(0)))

    def test_stops(self):
        """Partner changes S17; a missing or bad business-use share S11; a bad disposal value S5; a disposed part-use asset S27."""
        inp = load()
        inp["partner_changes"] = it([])
        self.assertStop(lambda: disposals(inp), "S17", "partner_changes")
        inp = load()
        del inp["assets"][0]["business_use_share"]
        self.assertStop(lambda: disposals(inp), "S11", "assets[1].business_use_share")
        for share in ("3/2", "1.5", "10001/10000", "-1/2", "1 /2", "0.5"):
            with self.subTest(share=share):
                inp = load()
                inp["assets"][0]["business_use_share"] = it(share)
                self.assertStop(lambda: disposals(inp), "S11", "assets[1].business_use_share")
        for value in (money.load_json('{"x": -1}')["x"], "1500000", True, None):
            with self.subTest(value=value):
                inp = load()
                inp["assets"][0]["disposal"]["disposal_value"] = it(value)
                self.assertStop(lambda: disposals(inp), "S5", "assets[1].disposal.disposal_value")
        for share in ("3/4", "0"):
            with self.subTest(share=share):
                self.assertStop(lambda: disposals(one_asset(load(), disposal="2025-06-30", value=1500000, share=share)),
                                "S27", "assets[1].business_use_share")

    def test_disposal_after_the_run_note(self):
        """A disposal after the last YA gets the note and no balancing item; one on the last day of the last YA gets no note."""
        inp = load()
        inp["years_of_assessment"] = it([2023, 2024])
        out = disposals(inp)
        self.assertIn("disposal of A1 falls after YA 2024: balancing item not computed in this run (OL-102)",
                      "\n".join(out["notes"]))
        a1 = {a["id"]: a for a in out["assets"]}["A1"]
        for y in a1["years"]:
            self.assertEqual((y["balancing_allowance"], y["balancing_charge"]), (F(0), F(0)))
        self.assertEqual(out["totals"][2024]["charges"], F(0))
        self.assertEqual(out["totals"][2024]["allowances"], F(540000))
        out = disposals(one_asset(load(), disposal="2025-12-31", value=1500000))
        self.assertEqual(len(out["notes"]), 2)
        self.assertEqual(out["assets"][0]["years"][2]["balancing_charge"], F(220000))

class FormatsAndEdges(unittest.TestCase):
    def test_rate_text_fractional_rates(self):
        """Fractional rates print with their glyph: 66⅔%, 33⅓%, 12½% (rows OL-125, OL-112, OL-115)."""
        self.assertEqual(rep.rate_text(F(2, 3)), "66⅔%")
        self.assertEqual(rep.rate_text(F(1, 3)), "33⅓%")
        self.assertEqual(rep.rate_text(F(1, 8)), "12½%")
        self.assertEqual(rep.rate_text(F(7, 100)), "7%")

    def test_rate_text_refuses_one_seventh(self):
        """A rate with no printable glyph (1/7) is refused, not rounded."""
        self.assertRaises(ValueError, rep.rate_text, F(1, 7))

    def test_cra_boundary(self):
        """At gross income 20,000,000 the 1% branch equals 200,000; below it 200,000 applies, above it 1% applies (OL-006; hand/cra-and-bands.md)."""
        for gi, cra, chargeable in ((19999999, F(419999980, 100), F(1579999920, 100)),
                                    (20000000, F(4200000), F(15800000)),
                                    (20000001, F(420000021, 100), F(1580000079, 100))):
            with self.subTest(gross_income=gi):
                out = pb.compute(F(gi), ROWS, 2024)
                self.assertEqual((out["cra"], out["chargeable_income"]), (cra, chargeable))

    def test_band_edges(self):
        """Band tax at the 300,000 and 3,200,000 edges matches hand/cra-and-bands.md (OL-012 to OL-017)."""
        bands = pb.bands(ROWS, 2023)
        for c, tax, text in ((299999, F(2099993, 100), "20,999.93"),
                             (300000, F(21000), "21,000.00"),
                             (300001, F(2100011, 100), "21,000.11"),
                             (3200000, F(560000), "560,000.00"),
                             (3200001, F(56000024, 100), "560,000.24")):
            with self.subTest(chargeable=c):
                got = pb.band_tax(F(c), bands)[1]
                self.assertEqual(got, tax)
                self.assertEqual(rep.money_text(got), text)

    def test_money_text_rounds_half_up(self):
        """Displayed money is rounded half up (halves away from zero) to the kobo from its own exact value (hand/report-expected.md block (a); spec-D0)."""
        for value, text in ((F(26480000, 3), "8,826,666.67"),
                            (F(2933000150, 300), "9,776,667.17"),
                            (F(1443200075, 10000), "144,320.01"),
                            (F(1954944144, 1000), "1,954,944.14"),
                            (F(5, 1000), "0.01"),
                            (F(25, 1000), "0.03"),
                            (F(-5, 1000), "-0.01"),
                            (F(2400000001, 300), "8,000,000.00")):
            with self.subTest(value=value):
                self.assertEqual(rep.money_text(value), text)

if __name__ == "__main__":
    unittest.main()
