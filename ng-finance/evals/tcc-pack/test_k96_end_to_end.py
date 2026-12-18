"""K96 end-to-end regression test (Step 5f, step 3 draft).

Runs income_report.py (--assume OL-128=agreed-share --as-of 2026-10-27) and
then tcc_summary.py on the two K96 inputs, and matches the structured JSON to
evals/tcc-pack/hand/k96-expected.md (sha256 4b5f8841...).  The five exact tax
fractions are pinned exactly; every other line is compared at the kobo.

Also covers the UTF-8 BOM case, the "OL-093 to OL-101" open point and the
OL-094 citation.  It reads nothing from work/step5f: the intermediate report
is written to a temporary folder and deleted.

Run from any folder: python test_k96_end_to_end.py
Set NG_FINANCE_PLUGIN_ROOT to point at another checkout (used by the mutation
check).  When copied to evals/tcc-pack/, the plugin is found on its own.
"""
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

HAND_SHA = "4b5f8841c2e90693a14697f28a577bc7e660b1f1b77d2dba68251073f8731c25"
INCOME_SHA = "e0e49227243713e1968d5cf339558a05b018e9d9ebe38759af7ad5a5bc474989"
TCC_SHA = "12ebc4a8b1d6ef3c32a9be97b79b3c78404de38af4f7017347d270580644e548"

AS_OF = "2026-10-27"
ASSUME = "OL-128=agreed-share"

# k96-expected.md section 4 and 6: the five exact tax fractions (P1 2024 is an integer)
EXACT_TAX = {
    ("P1", 2023): "2036962963/3125",
    ("P1", 2025): "1470800021/625",
    ("P2", 2023): "2546962963/3125",
    ("P2", 2024): "1254200048/625",
    ("P2", 2025): "1627400021/625",
}

# section 1
BASIS = {
    2023: ("2023-05-31", "2023-12-31", 1, "9,876,543.21"),
    2024: ("2024-01-01", "2024-12-31", 2, "21,450,000.00"),
    2025: ("2025-01-01", "2025-12-31", 3, "27,300,000.35"),
}

# section 2: initial, annual, residue at year end
ALLOW = {
    2023: ("300,000.00", "120,000.00", "1,080,000.00"),
    2024: ("0.00", "120,000.00", "960,000.00"),
    2025: ("0.00", "120,000.00", "840,000.00"),
}
ALLOW_ROWS = ["OL-107", "OL-096", "OL-098", "OL-100", "OL-101", "OL-094", "OL-117"]

# section 3: profit share, allowance share, other income, total income
ALLOC = {
    ("P1", 2023): ("4,938,271.61", "210,000.00", "0.00", "4,728,271.61"),
    ("P1", 2024): ("10,725,000.00", "60,000.00", "0.00", "10,665,000.00"),
    ("P1", 2025): ("13,650,000.18", "60,000.00", "0.00", "13,590,000.18"),
    ("P2", 2023): ("4,938,271.61", "210,000.00", "850,000.00", "5,578,271.61"),
    ("P2", 2024): ("10,725,000.00", "60,000.00", "1,120,000.40", "11,785,000.40"),
    ("P2", 2025): ("13,650,000.18", "60,000.00", "1,305,000.00", "14,895,000.18"),
}

# sections 3 and 4: cap A, cap B, CRA, chargeable, tax payable, minimum tax
COMP = {
    ("P1", 2023): ("3,292,181.07", "3,292,181.07", "1,145,654.32", "3,582,617.28", "651,828.15", "47,282.72"),
    ("P1", 2024): ("7,150,000.00", "7,150,000.00", "2,333,000.00", "8,332,000.00", "1,791,680.00", "106,650.00"),
    ("P1", 2025): ("9,100,000.12", "9,100,000.12", "2,918,000.04", "10,672,000.14", "2,353,280.03", "135,900.00"),
    ("P2", 2023): ("3,292,181.07", "3,858,847.74", "1,315,654.32", "4,262,617.28", "815,028.15", "55,782.72"),
    ("P2", 2024): ("7,150,000.00", "7,896,666.93", "2,557,000.08", "9,228,000.32", "2,006,720.08", "117,850.00"),
    ("P2", 2025): ("9,100,000.12", "9,970,000.12", "3,179,000.04", "11,716,000.14", "2,603,840.03", "148,950.00"),
}

# section 4: the 24% line (amount taxed, tax).  The first five bands are fixed.
BAND_24 = {
    ("P1", 2023): ("382,617.28", "91,828.15"),
    ("P1", 2024): ("5,132,000.00", "1,231,680.00"),
    ("P1", 2025): ("7,472,000.14", "1,793,280.03"),
    ("P2", 2023): ("1,062,617.28", "255,028.15"),
    ("P2", 2024): ("6,028,000.32", "1,446,720.08"),
    ("P2", 2025): ("8,516,000.14", "2,043,840.03"),
}
FIXED_BANDS = [("OL-012", "300,000.00", "21,000.00"), ("OL-013", "300,000.00", "33,000.00"),
               ("OL-014", "500,000.00", "75,000.00"), ("OL-015", "500,000.00", "95,000.00"),
               ("OL-016", "1,600,000.00", "336,000.00")]

# section 5: adjusted profit, charges, allowances, other income, total income, tax payable
TOTALS = {
    2023: ("9,876,543.21", "0.00", "420,000.00", "850,000.00", "10,306,543.21", "1,466,856.30"),
    2024: ("21,450,000.00", "0.00", "120,000.00", "1,120,000.40", "22,450,000.40", "3,798,400.08"),
    2025: ("27,300,000.35", "0.00", "120,000.00", "1,305,000.00", "28,485,000.35", "4,957,120.07"),
}

# section 5: line, sum of rounded partner lines, rounded total, difference
RECON = {
    2023: [("profit_share", "9,876,543.22", "9,876,543.21", "-0.01"),
           ("total_income", "10,306,543.22", "10,306,543.21", "-0.01")],
    2024: [],
    2025: [("profit_share", "27,300,000.36", "27,300,000.35", "-0.01"),
           ("total_income", "28,485,000.36", "28,485,000.35", "-0.01"),
           ("tax_payable", "4,957,120.06", "4,957,120.07", "+0.01")],
}

# section 6: chargeable income, tax payable, paid, outstanding, total profits, overpaid
TCC_ROWS = {
    ("P1", 2023): ("3,582,617.28", "651,828.15", "651,828.15", "0.00", "4,728,271.61", "0.00"),
    ("P1", 2024): ("8,332,000.00", "1,791,680.00", "1,800,000.00", "0.00", "10,665,000.00", "8,320.00"),
    ("P1", 2025): ("10,672,000.14", "2,353,280.03", "0.00", "2,353,280.03", "13,590,000.18", "0.00"),
    ("P2", 2023): ("4,262,617.28", "815,028.15", "815,028.15", "0.00", "5,578,271.61", "0.00"),
    ("P2", 2024): ("9,228,000.32", "2,006,720.08", "1,956,000.40", "50,719.68", "11,785,000.40", "0.00"),
    ("P2", 2025): ("11,716,000.14", "2,603,840.03", "2,603,840.03", "0.00", "14,895,000.18", "0.00"),
}

# section 6 annex: adjusted profit, total income, partnership payable, sum of partners, paid, outstanding, overpaid
ANNEX = {
    2023: ("9,876,543.21", "10,306,543.21", "1,466,856.30", "1,466,856.30", "1,466,856.30", "0.00", "0.00"),
    2024: ("21,450,000.00", "22,450,000.40", "3,798,400.08", "3,798,400.08", "3,756,000.40", "50,719.68", "8,320.00"),
    2025: ("27,300,000.35", "28,485,000.35", "4,957,120.07", "4,957,120.06", "2,603,840.03", "2,353,280.03", "0.00"),
}

ASSUMPTION_TEXT = ("Assumption OL-128=agreed-share applied: allowances and charges allocated by the agreed profit share; "
                   "for the accountant to confirm")


def plugin_root():
    env = os.environ.get("NG_FINANCE_PLUGIN_ROOT")
    if env:
        p = Path(env).resolve()
        if (p / "scripts" / "income_report.py").is_file():
            return p
        raise RuntimeError(f"NG_FINANCE_PLUGIN_ROOT does not hold the plugin: {p}")
    here = Path(__file__).resolve().parent
    for base in (here, *here.parents):
        for cand in (base, base / "ng-finance"):
            if ((cand / "scripts" / "income_report.py").is_file()
                    and (cand / "evals" / "income-computation" / "inputs" /
                         "K96-partnership-short-first.json").is_file()):
                return cand
    raise RuntimeError("cannot find the ng-finance plugin from " + str(here))


def run(script, args, cwd):
    return subprocess.run([sys.executable, str(script), *map(str, args)],
                          capture_output=True, cwd=str(cwd))


def money(text):
    return Fraction(str(text).replace(",", ""))


def kobo(exact):
    scaled = Fraction(str(exact)) * 100
    return Fraction(math.floor(scaled + Fraction(1, 2)), 100)


class K96EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = plugin_root()
        cls.income_input = cls.plugin / "evals" / "income-computation" / "inputs" / "K96-partnership-short-first.json"
        cls.tcc_input = cls.plugin / "evals" / "tcc-pack" / "inputs" / "K96-tcc.json"
        cls.hand = cls.plugin / "evals" / "tcc-pack" / "hand" / "k96-expected.md"
        cls.refs = cls.plugin / "references" / "tax"
        cls.income_tool = cls.plugin / "scripts" / "income_report.py"
        cls.tcc_tool = cls.plugin / "scripts" / "tcc_summary.py"

        assert hashlib.sha256(cls.hand.read_bytes()).hexdigest() == HAND_SHA, "hand file is not 4b5f8841"
        assert hashlib.sha256(cls.income_input.read_bytes()).hexdigest() == INCOME_SHA, "K96 income input changed"
        assert hashlib.sha256(cls.tcc_input.read_bytes()).hexdigest() == TCC_SHA, "K96 TCC input changed"

        cls.tmp = tempfile.mkdtemp(prefix="k96-")
        r = run(cls.income_tool, [cls.income_input, "--ref-dir", cls.refs, "--assume", ASSUME,
                                  "--format", "json", "--as-of", AS_OF], cls.tmp)
        assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
        assert not r.stdout.startswith(b"\xef\xbb\xbf"), "income report has a BOM"
        cls.report_bytes = r.stdout
        cls.report = json.loads(r.stdout.decode("utf-8"))

        cls.report_path = Path(cls.tmp, "K96-income-report.json")
        cls.report_path.write_bytes(cls.report_bytes)
        r2 = run(cls.tcc_tool, [cls.report_path, cls.tcc_input, "--ref-dir", cls.refs,
                                "--format", "json", "--as-of", AS_OF], cls.tmp)
        assert r2.returncode == 0, r2.stderr.decode("utf-8", "replace")
        cls.tcc = json.loads(r2.stdout.decode("utf-8"))

        cls.comp = {c["code"]: {y["ya"]: y for y in c["years"]} for c in cls.report["computation"]}
        cls.alloc = {c["code"]: {y["ya"]: y for y in c["years"]} for c in cls.report["allocation"]}
        cls.tcc_partners = {p["code"]: {y["ya"]: y for y in p["years"]} for p in cls.tcc["partners"]}
        cls.annex = {y["ya"]: y for y in cls.tcc["annex"]["years"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def kobo_is(self, actual_exact, expected, label):
        self.assertEqual(kobo(actual_exact), money(expected), label)

    def test_status_and_header(self):
        self.assertEqual(self.report["status"], "COMPLETE")
        self.assertEqual(self.tcc["status"], "COMPLETE")
        self.assertEqual(self.report["header"]["entity"], "partnership")
        self.assertEqual(self.report["header"]["years"], [2023, 2024, 2025])
        self.assertEqual(self.report["header"]["regime"], "old law (PITA)")
        self.assertEqual(self.tcc["header"]["application_year"], 2026)
        self.assertEqual(self.tcc["header"]["years"], [2023, 2024, 2025])
        self.assertIn(ASSUMPTION_TEXT, self.report["header"]["assumptions"])
        self.assertIn(ASSUMPTION_TEXT, self.tcc["carried"]["assumptions"])
        self.assertEqual(self.tcc["header"]["report_sha256"],
                         hashlib.sha256(self.report_bytes).hexdigest())

    def test_basis_periods(self):
        rows = {b["ya"]: b for b in self.report["basis_periods"]}
        self.assertEqual(sorted(rows), [2023, 2024, 2025])
        for ya, (start, end, period, profit) in BASIS.items():
            self.assertEqual(rows[ya]["start"], start, f"YA {ya} start")
            self.assertEqual(rows[ya]["end"], end, f"YA {ya} end")
            self.assertEqual(rows[ya]["period"], period, f"YA {ya} period")
            self.kobo_is(rows[ya]["adjusted_profit"]["exact"], profit, f"YA {ya} adjusted profit")

    def test_allowances_and_ol094_citation(self):
        self.assertEqual(len(self.report["allowances"]), 1)
        a1 = self.report["allowances"][0]
        self.assertEqual(a1["class_row"], "OL-107")
        self.assertEqual(a1["rows"], ALLOW_ROWS, "rule rows relied on")
        self.assertIn("OL-094", a1["rows"], "OL-094 (pre-trading expenditure) must be cited")
        years = {y["ya"]: y for y in a1["years"]}
        for ya, (initial, annual, residue) in ALLOW.items():
            self.kobo_is(years[ya]["initial"]["exact"], initial, f"YA {ya} initial")
            self.kobo_is(years[ya]["annual"]["exact"], annual, f"YA {ya} annual")
            self.kobo_is(years[ya]["balancing_allowance"]["exact"], "0.00", f"YA {ya} balancing allowance")
            self.kobo_is(years[ya]["balancing_charge"]["exact"], "0.00", f"YA {ya} balancing charge")
            self.kobo_is(years[ya]["residue_end"]["exact"], residue, f"YA {ya} residue")

    def test_allocation(self):
        for (code, ya), (profit, allow, other, total) in ALLOC.items():
            y = self.alloc[code][ya]
            self.kobo_is(y["profit_share"]["exact"], profit, f"{code} {ya} profit share")
            self.kobo_is(y["allowance_share"]["exact"], allow, f"{code} {ya} allowance share")
            self.kobo_is(y["charge_share"]["exact"], "0.00", f"{code} {ya} charge share")
            self.kobo_is(y["other_income"]["exact"], other, f"{code} {ya} other income")
            self.kobo_is(y["allowances_deducted"]["exact"], allow, f"{code} {ya} allowances deducted")
            self.kobo_is(y["carried_forward"]["exact"], "0.00", f"{code} {ya} carried forward")
            self.kobo_is(y["total_income"]["exact"], total, f"{code} {ya} total income")

    def test_computation(self):
        for (code, ya), (cap_a, cap_b, cra, chargeable, tax, minimum) in COMP.items():
            y = self.comp[code][ya]
            self.kobo_is(y["cap_a"]["exact"], cap_a, f"{code} {ya} cap A")
            self.kobo_is(y["cap_b"]["exact"], cap_b, f"{code} {ya} cap B")
            self.kobo_is(y["cra"]["exact"], cra, f"{code} {ya} CRA")
            self.kobo_is(y["chargeable_income"]["exact"], chargeable, f"{code} {ya} chargeable")
            self.kobo_is(y["tax_payable"]["exact"], tax, f"{code} {ya} tax payable")
            self.kobo_is(y["minimum_tax"]["amount"]["exact"], minimum, f"{code} {ya} minimum tax")
            self.assertFalse(y["minimum_tax"]["binds"], f"{code} {ya} minimum tax must not bind")
            bands = [b["row"] for b in y["bands"]]
            self.assertEqual(bands, [b[0] for b in FIXED_BANDS] + ["OL-017"], f"{code} {ya} band rows")

    def test_bands(self):
        for (code, ya), (amount, tax) in BAND_24.items():
            bands = self.comp[code][ya]["bands"]
            for (row, exp_amount, exp_tax), got in zip(FIXED_BANDS, bands):
                self.assertEqual(got["row"], row)
                self.kobo_is(got["amount_taxed"]["exact"], exp_amount, f"{code} {ya} {row} amount")
                self.kobo_is(got["tax"]["exact"], exp_tax, f"{code} {ya} {row} tax")
            self.assertEqual(bands[-1]["row"], "OL-017")
            self.kobo_is(bands[-1]["amount_taxed"]["exact"], amount, f"{code} {ya} OL-017 amount")
            self.kobo_is(bands[-1]["tax"]["exact"], tax, f"{code} {ya} OL-017 tax")

    def test_five_exact_tax_fractions(self):
        for (code, ya), fraction in EXACT_TAX.items():
            self.assertEqual(Fraction(self.comp[code][ya]["tax_payable"]["exact"]), Fraction(fraction),
                             f"{code} {ya} income report exact tax")
            y = self.tcc_partners[code][ya]
            self.assertEqual(Fraction(y["pita_s85_3"]["tax_payable"]["exact"]), Fraction(fraction),
                             f"{code} {ya} PITA exact tax")
            self.assertEqual(Fraction(y["ntaa_s72_3"]["tax_payable"]["exact"]), Fraction(fraction),
                             f"{code} {ya} NTAA exact tax")

    def test_partnership_totals(self):
        for ya, (profit, charges, allowances, other, total, tax) in TOTALS.items():
            y = self.report["totals"][str(ya)]
            self.kobo_is(y["adjusted_profit"]["exact"], profit, f"total {ya} adjusted profit")
            self.kobo_is(y["charges"]["exact"], charges, f"total {ya} charges")
            self.kobo_is(y["allowances"]["exact"], allowances, f"total {ya} allowances")
            self.kobo_is(y["other_income"]["exact"], other, f"total {ya} other income")
            self.kobo_is(y["total_income"]["exact"], total, f"total {ya} total income")
            self.kobo_is(y["tax_payable"]["exact"], tax, f"total {ya} tax payable")

    def test_reconciliation_lines(self):
        for ya, expected in RECON.items():
            got = self.report["reconciliation"][str(ya)]
            self.assertEqual(len(got), len(expected), f"YA {ya} reconciliation line count")
            for i, (line, summed, total, diff) in enumerate(expected):
                self.assertEqual(got[i]["line"], line, f"YA {ya} line {i}")
                self.assertEqual(got[i]["sum_of_rounded_partner_lines"], summed, f"YA {ya} line {i} sum")
                self.assertEqual(got[i]["rounded_total"], total, f"YA {ya} line {i} total")
                self.assertEqual(got[i]["difference"], diff, f"YA {ya} line {i} difference")

    def test_tcc_both_column_sets(self):
        for (code, ya), (chargeable, payable, paid, outstanding, profits, overpaid) in TCC_ROWS.items():
            y = self.tcc_partners[code][ya]
            for col in ("pita_s85_3", "ntaa_s72_3"):
                self.kobo_is(y[col]["chargeable_income"]["exact"], chargeable, f"{code} {ya} {col} chargeable")
                self.kobo_is(y[col]["tax_payable"]["exact"], payable, f"{code} {ya} {col} payable")
                self.kobo_is(y[col]["tax_paid"]["exact"], paid, f"{code} {ya} {col} paid")
                self.kobo_is(y[col]["tax_outstanding"]["exact"], outstanding, f"{code} {ya} {col} outstanding")
            self.kobo_is(y["ntaa_s72_3"]["total_profits"]["exact"], profits, f"{code} {ya} total profits")
            self.kobo_is(y["overpaid"]["exact"], overpaid, f"{code} {ya} overpaid")
            self.assertEqual(y["pita_s85_3"]["tin"], "SYNTH-TIN-0008" if code == "P1" else "SYNTH-TIN-0009")

    def test_annex_and_check_line(self):
        for ya, (profit, total, tax_total, summed, paid, outstanding, overpaid) in ANNEX.items():
            y = self.annex[ya]
            self.kobo_is(y["adjusted_profit"]["exact"], profit, f"annex {ya} adjusted profit")
            self.kobo_is(y["total_income"]["exact"], total, f"annex {ya} total income")
            self.kobo_is(y["tax_payable_total"]["exact"], tax_total, f"annex {ya} tax payable total")
            self.kobo_is(y["sum_of_partners_tax_payable"]["exact"], summed, f"annex {ya} sum of partners")
            self.kobo_is(y["tax_paid"]["exact"], paid, f"annex {ya} paid")
            self.kobo_is(y["tax_outstanding"]["exact"], outstanding, f"annex {ya} outstanding")
            self.kobo_is(y["overpaid"]["exact"], overpaid, f"annex {ya} overpaid")
            self.assertEqual(money(paid) + money(outstanding) - money(overpaid), money(summed),
                             f"annex {ya} check line")

    def test_open_points(self):
        points = {o["id"]: o for o in self.tcc["open_points"]}
        self.assertEqual(points["OL-093 to OL-101"]["status"], "relied on")
        self.assertIn("no time proration", points["OL-093 to OL-101"]["text"])
        self.assertEqual(points["OL-128"]["status"], "relied on")
        self.assertEqual(points["OL-127"]["status"], "not relied on")
        self.assertIn("OL-128", [o["row"] for o in self.tcc["carried"]["for_the_accountant"]["open_rows_relied_on"]])
        self.assertIn("OL-128", [o["row"] for o in self.report["for_the_accountant"]["open_rows_relied_on"]])

    def test_bom_case(self):
        self.assertFalse(self.report_bytes.startswith(b"\xef\xbb\xbf"))
        bom_path = Path(self.tmp, "K96-income-report-bom.json")
        bom_path.write_bytes(b"\xef\xbb\xbf" + self.report_bytes)
        r = run(self.tcc_tool, [bom_path, self.tcc_input, "--ref-dir", self.refs,
                                "--format", "json", "--as-of", AS_OF], self.tmp)
        self.assertEqual(r.returncode, 1, "a BOM in the income report must be rejected")
        self.assertEqual(r.stdout, b"", "no partial output on a BOM error")
        self.assertIn("BOM", r.stderr.decode("utf-8", "replace").upper())


if __name__ == "__main__":
    unittest.main(verbosity=2)
