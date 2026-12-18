"""Tests for ref_rows.py and tax_tests.py on synthetic K99 inputs.

Run from this folder with: python test_tax_tests.py
Everything written goes to a temp folder; changed reference files are edited
only in temp copies, never in references/tax.
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import ref_rows
import tax_tests
from ref_rows import RefRowError, get, load, naira, naira_all, require_wording

REFS = SCRIPTS.parent / "references" / "tax"
INPUTS = HERE / "inputs"
DATE = "2026-10-22"
SUPPLIERS = {"gross_turnover": "synthetic-owner",
             "taxable_supplies_calendar_year": "synthetic-accountant",
             "total_fixed_assets": "synthetic-treasurer",
             "professional_services": "synthetic-auditor"}


def make_input(ya=2025, entity="company", turnover=10_000_000, supplies=12_000_000,
               calendar_year=2024, fixed=5_000_000, professional=False):
    return {
        "client_code": "K99",
        "entity": entity,
        "year_of_assessment": ya,
        "inputs": {
            "gross_turnover": {"value": turnover, "supplied_by": SUPPLIERS["gross_turnover"],
                               "date": DATE, "note": "net of equity contributions"},
            "taxable_supplies_calendar_year": {"value": supplies, "calendar_year": calendar_year,
                                               "supplied_by": SUPPLIERS["taxable_supplies_calendar_year"],
                                               "date": DATE,
                                               "note": "capital-asset and business-disposal sales removed"},
            "total_fixed_assets": {"value": fixed, "supplied_by": SUPPLIERS["total_fixed_assets"],
                                   "date": DATE},
            "professional_services": {"value": professional,
                                      "supplied_by": SUPPLIERS["professional_services"],
                                      "date": DATE},
        },
    }


def run(data, ref_dir=REFS, assume=None):
    return tax_tests.run_tests(data, str(ref_dir), assume or {})


def line(result, key):
    return next(item for item in result["lines"] if item["key"] == key)


def copy_refs(tmp):
    dst = Path(tmp)
    for name in ref_rows.FILES:
        shutil.copy(REFS / name, dst / name)
    return dst


def edit_cell(path, row_id, header, value):
    lines = path.read_text(encoding="utf-8").splitlines()
    heads = None
    out = []
    for text in lines:
        if text.startswith("| ID |"):
            heads = [c.strip() for c in text.split("|")[1:-1]]
        parts = text.split("|")
        if heads and text.startswith("| ") and parts[1].strip() == row_id:
            parts[heads.index(header) + 1] = f" {value} "
            text = "|".join(parts)
        out.append(text)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


class TaxTests(unittest.TestCase):

    def test_ref_rows(self):
        rows = load(REFS)
        with self.subTest("VERIFIED row returned"):
            row = get(rows, "OL-048", 2025)
            self.assertEqual(row.status, "VERIFIED")
            self.assertIsNone(row.assumption)
            self.assertIn("25,000,000", row.figure)
        with self.subTest("missing ID refused"):
            with self.assertRaises(RefRowError) as cm:
                get(rows, "OL-999", 2025)
            self.assertIn("OL-999", str(cm.exception))
        with self.subTest("OPEN row refused, accepted with assume"):
            with self.assertRaises(RefRowError) as cm:
                get(rows, "OL-127", 2025)
            self.assertIn("OL-127", str(cm.exception))
            row = get(rows, "OL-127", 2025, {"OL-127": "cap-carried-forward"})
            self.assertEqual(row.assumption, "cap-carried-forward")
        with self.subTest("YA cell 'to 30 Apr' refused, accepted with assume"):
            partial = [r for r in rows.values()
                       if r.file == ref_rows.OLD_LAW and r.status == "VERIFIED"
                       and r.cells.get("YA 2023") == "to 30 Apr"]
            self.assertGreaterEqual(len(partial), 1)
            row_id = partial[0].id
            with self.assertRaises(RefRowError) as cm:
                get(rows, row_id, 2023)
            self.assertIn(row_id, str(cm.exception))
            row = get(rows, row_id, 2023, {row_id: "mid-year split ruled"})
            self.assertEqual(row.assumption, "mid-year split ruled")
        with self.subTest("YA cell '-' refused"):
            with tempfile.TemporaryDirectory() as tmp:
                dst = copy_refs(tmp)
                edit_cell(dst / ref_rows.OLD_LAW, "OL-048", "YA 2025", "-")
                with self.assertRaises(RefRowError):
                    get(load(dst), "OL-048", 2025)
        with self.subTest("old-law row refused for YA 2022 and 2026, no override"):
            for ya in (2022, 2026):
                with self.assertRaises(RefRowError):
                    get(rows, "OL-048", ya, {"OL-048": "x"})
        with self.subTest("NTA row refused for YA 2025, returned for 2026"):
            with self.assertRaises(RefRowError):
                get(rows, "NTA-003", 2025, {"NTA-003": "x"})
            self.assertEqual(get(rows, "NTA-003", 2026).id, "NTA-003")
        with self.subTest("naira one, zero and two amounts"):
            self.assertEqual(naira("₦25,000,000"), 25_000_000)
            with self.assertRaises(RefRowError):
                naira("no amount here")
            with self.assertRaises(RefRowError):
                naira("₦1,000 and ₦2,000")
        with self.subTest("naira_all on OL-049"):
            self.assertEqual(naira_all(get(rows, "OL-049", 2025).figure),
                             [25_000_000, 100_000_000])
        with self.subTest("require_wording failure"):
            row = get(rows, "OL-048", 2025)
            require_wording(row, "or less")
            with self.assertRaises(RefRowError) as cm:
                require_wording(row, "or more")
            self.assertIn("wording changed in OL-048", str(cm.exception))

    def test_boundaries(self):
        cases = [
            ("small_company", 2025, "gross_turnover", 25_000_000,
             {"under": "PASS", "at": "PASS", "over": "FAIL"}),
            ("medium_company", 2025, "gross_turnover", 25_000_000,
             {"under": "FAIL", "at": "FAIL", "over": "PASS"}),
            ("medium_company", 2025, "gross_turnover", 100_000_000,
             {"under": "PASS", "at": "FAIL", "over": "FAIL"}),
            ("large_company", 2025, "gross_turnover", 100_000_000,
             {"under": "FAIL", "at": "PASS", "over": "PASS"}),
            ("min_tax_turnover_floor", 2025, "gross_turnover", 25_000_000,
             {"under": "PASS", "at": "FAIL", "over": "FAIL"}),
            ("small_company_2026", 2026, "gross_turnover", 50_000_000,
             {"under": "PASS", "at": "PASS", "over": "FAIL"}),
            ("small_company_2026", 2026, "total_fixed_assets", 250_000_000,
             {"under": "PASS", "at": "PASS", "over": "FAIL"}),
            ("small_business_vat", 2026, "gross_turnover", 100_000_000,
             {"under": "PASS", "at": "PASS", "over": "FAIL"}),
            ("small_business_vat", 2026, "total_fixed_assets", 250_000_000,
             {"under": "PASS", "at": "PASS", "over": "FAIL"}),
        ]
        points = (("under", -1), ("at", 0), ("over", 1))
        for key, ya, field, amount, expected in cases:
            for name, delta in points:
                with self.subTest(key=key, field=field, point=name):
                    data = make_input(ya=ya)
                    data["inputs"][field]["value"] = amount + delta
                    self.assertEqual(line(run(data), key)["result"], expected[name])
        vat_expected = {"under": "FAIL", "at": "PASS", "over": "PASS"}
        for entity in ("company", "partnership", "individual"):
            for name, delta in points:
                with self.subTest(key="vat_monthly_returns_calendar_year",
                                  entity=entity, point=name):
                    data = make_input(ya=2025, entity=entity, supplies=25_000_000 + delta)
                    self.assertEqual(line(run(data), "vat_monthly_returns_calendar_year")["result"],
                                     vat_expected[name])

    def test_boundary_flag_at_25m(self):
        at = run(make_input(turnover=25_000_000))
        small, floor = line(at, "small_company"), line(at, "min_tax_turnover_floor")
        self.assertEqual(small["result"], "PASS")
        self.assertEqual(floor["result"], "FAIL")
        for item in (small, floor):
            self.assertIn("BOUNDARY", item["flags"])
            self.assertIn("OL-048", item["note"])
            self.assertIn("OL-054", item["note"])
        for value in (24_999_999, 25_000_001):
            with self.subTest(turnover=value):
                other = run(make_input(turnover=value))
                self.assertNotIn("BOUNDARY", line(other, "small_company")["flags"])
                self.assertNotIn("BOUNDARY", line(other, "min_tax_turnover_floor")["flags"])

    def test_negative_amounts_stop(self):
        for ya, key, field in ((2025, "small_company", "gross_turnover"),
                               (2026, "small_company_2026", "gross_turnover"),
                               (2026, "small_company_2026", "total_fixed_assets"),
                               (2026, "small_business_vat", "total_fixed_assets")):
            with self.subTest(ya=ya, key=key, field=field):
                data = make_input(ya=ya)
                data["inputs"][field]["value"] = -1
                stopped = line(run(data), key)
                self.assertEqual(stopped["result"], "STOP")
                self.assertIn(field, stopped["note"])
        zero = make_input(ya=2026, fixed=0)
        self.assertEqual(line(run(zero), "small_business_vat")["result"], "PASS")

    def test_medium_company_comparison_text(self):
        expected = {24_999_999: ("FAIL", "above 25,000,000 and below 100,000,000: no"),
                    100_000_000: ("FAIL", "above 25,000,000 and below 100,000,000: no"),
                    50_000_000: ("PASS", "25,000,000 < 50,000,000 < 100,000,000")}
        for turnover, (result, text) in expected.items():
            with self.subTest(turnover=turnover):
                medium = line(run(make_input(turnover=turnover)), "medium_company")
                self.assertEqual(medium["result"], result)
                self.assertEqual(medium["comparison"], text)

    def test_professional_services(self):
        result = run(make_input(ya=2026, turnover=1_000_000, fixed=1_000_000, professional=True))
        self.assertEqual(line(result, "small_company_2026")["result"], "FAIL")
        self.assertEqual(line(result, "small_business_vat")["result"], "FAIL")

    def test_regime_row_sets(self):
        for item in run(make_input(ya=2025))["lines"]:
            for row_id in item["rows"]:
                self.assertTrue(row_id.startswith("OL-"), row_id)
        for item in run(make_input(ya=2026))["lines"]:
            for row_id in item["rows"]:
                self.assertTrue(row_id.startswith(("NTA-", "NTAA-")), row_id)

    def test_partnership_and_individual(self):
        for entity in ("partnership", "individual"):
            with self.subTest(ya=2025, entity=entity):
                result = run(make_input(ya=2025, entity=entity))
                for key in ("small_company", "medium_company", "large_company",
                            "min_tax_turnover_floor"):
                    self.assertEqual(line(result, key)["result"], "N/A")
                self.assertIn(line(result, "vat_monthly_returns_calendar_year")["result"],
                              ("PASS", "FAIL"))
            with self.subTest(ya=2026, entity=entity):
                result = run(make_input(ya=2026, entity=entity))
                self.assertEqual(line(result, "small_company_2026")["result"], "N/A")
                self.assertIn(line(result, "small_business_vat")["result"], ("PASS", "FAIL"))

    def test_open_row_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = copy_refs(tmp)
            edit_cell(dst / ref_rows.OLD_LAW, "OL-048", "Status", "OPEN")
            result = run(make_input(), ref_dir=dst)
        stopped = line(result, "small_company")
        self.assertEqual(stopped["result"], "STOP")
        self.assertIn("OL-048", stopped["note"])
        other = line(result, "medium_company")
        self.assertIn(other["result"], ("PASS", "FAIL"))
        self.assertTrue(other["rows"])

    def test_wording_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = copy_refs(tmp)
            edit_cell(dst / ref_rows.OLD_LAW, "OL-048", "Figure",
                      "gross turnover ₦25,000,000 or more")
            result = run(make_input(), ref_dir=dst)
        stopped = line(result, "small_company")
        self.assertEqual(stopped["result"], "STOP")
        self.assertIn("wording changed in OL-048", stopped["note"])

    def test_missing_input(self):
        no_key = make_input()
        del no_key["inputs"]["gross_turnover"]
        stopped = line(run(no_key), "small_company")
        self.assertEqual(stopped["result"], "STOP")
        self.assertIn("gross_turnover", stopped["note"])
        no_provenance = make_input()
        del no_provenance["inputs"]["gross_turnover"]["supplied_by"]
        stopped = line(run(no_provenance), "small_company")
        self.assertEqual(stopped["result"], "STOP")
        self.assertIn("gross_turnover", stopped["note"])
        for field, bad in (("gross_turnover", "25m"), ("gross_turnover", True),
                           ("professional_services", "no")):
            with self.subTest(field=field, value=bad):
                data = make_input(ya=2026)
                data["inputs"][field]["value"] = bad
                stopped = line(run(data), "small_company_2026")
                self.assertEqual(stopped["result"], "STOP")
                self.assertIn(field, stopped["note"])
                self.assertEqual(stopped["rows"], ["NTA-003", "NTA-004", "NTA-005", "NTA-006"])

    def test_year_outside(self):
        expect = {2022: ["OL-048", "OL-050", "OL-049", "OL-054", "OL-078", "OL-079"],
                  2027: ["NTA-003", "NTA-004", "NTA-005", "NTA-006",
                         "NTAA-006", "NTAA-007", "NTAA-008", "NTAA-029"]}
        for ya, row_ids in expect.items():
            with self.subTest(ya=ya):
                result = run(make_input(ya=ya))
                self.assertEqual(len(result["lines"]), 1)
                stop = result["lines"][0]
                self.assertEqual(stop["result"], "STOP")
                self.assertIn(f"YA {ya}", stop["note"])
                for row_id in row_ids:
                    self.assertIn(row_id, stop["note"])
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "in.json"
                    path.write_text(json.dumps(make_input(ya=ya)), encoding="utf-8")
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = tax_tests.main(["--input", str(path),
                                               "--out-dir", str(Path(tmp) / "out")])
                    self.assertEqual(code, 2)

    def test_provenance(self):
        data = make_input()
        result = run(data)
        table = {row["input"]: row for row in result["header"]["input_provenance"]}
        md = tax_tests.to_markdown(result)
        for name, item in data["inputs"].items():
            self.assertEqual(table[name]["supplied_by"], item["supplied_by"])
            self.assertEqual(table[name]["date"], item["date"])
            self.assertIn(item["supplied_by"], md)
            self.assertIn(item["date"], md)

    def test_vat_label(self):
        result = run(make_input(calendar_year=2024))
        vat = line(result, "vat_monthly_returns_calendar_year")
        self.assertIn("calendar year", vat["label"])
        self.assertEqual(vat["calendar_year"], 2024)
        md = tax_tests.to_markdown(result)
        self.assertIn("calendar year", md)
        self.assertIn("2024", md)

    def test_cli_end_to_end(self):
        script = SCRIPTS / "tax_tests.py"
        for name in ("K99-company-YA2025.json", "K99-company-YA2026.json"):
            with self.subTest(input=name):
                with tempfile.TemporaryDirectory() as tmp:
                    proc = subprocess.run(
                        [sys.executable, "-X", "utf8", str(script), "--input", str(INPUTS / name),
                         "--out-dir", tmp],
                        capture_output=True, encoding="utf-8")
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    data = json.loads((INPUTS / name).read_text(encoding="utf-8"))
                    stem = f"{data['client_code']}-YA{data['year_of_assessment']}-tax-tests"
                    json_path, md_path = Path(tmp) / f"{stem}.json", Path(tmp) / f"{stem}.md"
                    self.assertTrue(json_path.exists())
                    self.assertTrue(md_path.exists())
                    payload = json.loads(json_path.read_text(encoding="utf-8"))
                    self.assertIn("reference_sha256", payload["header"])
                    self.assertEqual(len(payload["header"]["reference_sha256"]), 3)
                    self.assertIn("sha256", md_path.read_text(encoding="utf-8").lower())

    def test_cli_cp1252_console(self):
        # BOUNDARY note prints ₦; must not crash on a default Windows console encoding
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.json"
            path.write_text(json.dumps(make_input(turnover=25_000_000)), encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
            env["PYTHONIOENCODING"] = "cp1252"
            proc = subprocess.run([sys.executable, str(SCRIPTS / "tax_tests.py"), "--input", str(path),
                                   "--out-dir", str(Path(tmp) / "out")], capture_output=True, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
            self.assertIn("BOUNDARY", proc.stdout.decode("utf-8"))
            self.assertIn("₦25,000,000", proc.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
