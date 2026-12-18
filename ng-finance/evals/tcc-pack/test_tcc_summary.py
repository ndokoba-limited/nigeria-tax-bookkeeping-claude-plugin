"""Tests for the TCC working table (tcc_summary.py, 5e): the three fixtures against hand/tcc-expected.md to the kobo, the
annex, the kobo cases, every stop T1 to T11 with its step and the checks passed before it, the stop order, nested report
keys, no tcc-input value in a stop, the exact texts of hand/tcc-report-expected.md, the CLI and its exit codes.
Expected values are typed from evals/tcc-pack/hand/*.md, never taken from the code.

Run from any folder: python test_tcc_summary.py
"""
import copy
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import tokenize
import unittest
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import money
import tcc_summary as ts

REFS = SCRIPTS.parent / "references" / "tax"
INPUTS = HERE / "inputs"
HAND = HERE / "hand"
TOOL = SCRIPTS / "tcc_summary.py"
NOTICE = ("Draft working table for the accountant. It is not a TCC, not a TCC application, and not a statement that a TCC "
          "will be issued.")
MONEY = re.compile(r"[0-9]\.[0-9]{2}\b|₦")          # digits, a point and two digits, or a naira sign: a figure
FORBID = re.compile(r"\b(granted|due|eligible)\b|no\s+TCC", re.I)
DEL = object()

def it(v):
    return {"value": v, "supplied_by": "synthetic", "date": "2026-10-23"}

def load(name):
    return copy.deepcopy(money.load_json_file(INPUTS / name))

def report(k):
    return load(f"{k}-income-report.json")

def tcc(k):
    return load(f"{k}-tcc.json")

def dumps(doc):
    # JSON text with every Decimal (from money.load_json) written back as the same JSON number, never as a float
    text = json.dumps(doc, ensure_ascii=False, indent=2, default=lambda d: f"@DEC@{d}@DEC@")
    return re.sub(r'"@DEC@([^@]*)@DEC@"', r"\1", text)

def write(tmp, name, doc):
    path = Path(tmp, name)
    path.write_text(dumps(doc) if not isinstance(doc, str) else doc, encoding="utf-8")
    return path

def cli(args, env=None):
    # runs tcc_summary.py from the temp folder; returns (exit code, stdout bytes, stderr text)
    r = subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in args], capture_output=True, env=env,
                       cwd=tempfile.gettempdir())
    return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")

def fixture(k, *extra):
    return [INPUTS / f"{k}-income-report.json", INPUTS / f"{k}-tcc.json", "--ref-dir", REFS] + list(extra)

def hand_block(letter, n=0):
    # the n-th fenced block under the heading "## (<letter>)" in hand/tcc-report-expected.md
    section = (HAND / "tcc-report-expected.md").read_text(encoding="utf-8").split(f"## ({letter})", 1)[1]
    return section.split("```\n")[2 * n + 1].split("```", 1)[0]

def set_at(doc, path, value):
    for p in path[:-1]: doc = doc[p]
    if value is DEL: del doc[path[-1]]
    else: doc[path[-1]] = value

def run_docs(rep, tc):
    # summarise() on two documents written to a temp folder
    with tempfile.TemporaryDirectory() as tmp:
        return ts.summarise(write(tmp, "r.json", rep), write(tmp, "t.json", tc), REFS)

# hand/tcc-expected.md, typed: per partner (TIN, rows of YA, total profits, chargeable income, tax payable, paid,
# outstanding, overpaid); per fixture the annex rows (YA, adjusted profit, total income, partnership total payable,
# sum of partners' payable, paid, outstanding, overpaid)
ORACLE = {
    "K99": {"P1": ("SYNTH-TIN-0001", [(2023, "8,461,250.00", "6,569,000.00", "1,368,560.00", "1,368,560.00", "nil", "nil"),
                                      (2024, "12,930,000.00", "10,144,000.00", "2,226,560.00", "2,000,000.00", "226,560.00", "nil"),
                                      (2025, "15,795,000.00", "12,436,000.00", "2,776,640.00", "0.00", "2,776,640.00", "nil")]),
            "P2": ("SYNTH-TIN-0002", [(2023, "8,461,250.00", "6,569,000.00", "1,368,560.00", "1,368,560.00", "nil", "nil"),
                                      (2024, "12,930,000.00", "10,144,000.00", "2,226,560.00", "2,300,000.00", "nil", "73,440.00"),
                                      (2025, "15,795,000.00", "12,436,000.00", "2,776,640.00", "2,776,640.00", "nil", "nil")])},
    "K98": {"P1": ("SYNTH-TIN-0003", [(2023, "6,397,500.00", "4,918,000.00", "972,320.00", "972,320.00", "nil", "nil"),
                                      (2024, "16,912,500.00", "13,330,000.00", "2,991,200.00", "2,991,200.00", "nil", "nil"),
                                      (2025, "19,510,500.00", "15,408,400.00", "3,490,016.00", "3,000,000.00", "490,016.00", "nil")]),
            "P2": ("SYNTH-TIN-0004", [(2023, "5,465,000.00", "4,172,000.00", "793,280.00", "0.00", "793,280.00", "nil"),
                                      (2024, "12,625,000.00", "9,900,000.00", "2,168,000.00", "2,168,000.00", "nil", "nil"),
                                      (2025, "14,432,000.75", "11,345,600.60", "2,514,944.14", "2,514,944.14", "nil", "nil")])},
    "K97": {"P1": ("SYNTH-TIN-0005", [(2023, "7,507,500.00", "5,806,000.00", "1,185,440.00", "1,185,440.00", "nil", "nil"),
                                      (2024, "11,832,500.01", "9,266,000.01", "2,015,840.00", "2,015,840.01", "nil", "0.01"),
                                      (2025, "14,992,500.00", "11,794,000.00", "2,622,560.00", "0.00", "2,622,560.00", "nil")]),
            "P2": ("SYNTH-TIN-0006", [(2023, "7,507,500.00", "5,806,000.00", "1,185,440.00", "1,185,439.99", "0.01", "nil"),
                                      (2024, "11,832,500.01", "9,266,000.01", "2,015,840.00", "2,015,840.00", "nil", "nil"),
                                      (2025, "14,992,500.00", "11,794,000.00", "2,622,560.00", "2,622,560.00", "nil", "nil")]),
            "P3": ("SYNTH-TIN-0007", [(2023, "7,507,500.00", "5,806,000.00", "1,185,440.00", "0.00", "1,185,440.00", "nil"),
                                      (2024, "11,832,500.01", "9,266,000.01", "2,015,840.00", "0.00", "2,015,840.00", "nil"),
                                      (2025, "14,992,500.00", "11,794,000.00", "2,622,560.00", "0.00", "2,622,560.00", "nil")])}}
ANNEX = {
    "K99": [(2023, "18,500,000.00", "16,922,500.00", "2,737,120.00", "2,737,120.00", "2,737,120.00", "nil", "nil"),
            (2024, "26,400,000.00", "25,860,000.00", "4,453,120.00", "4,453,120.00", "4,300,000.00", "226,560.00", "73,440.00"),
            (2025, "31,750,000.00", "31,590,000.00", "5,553,280.00", "5,553,280.00", "2,776,640.00", "2,776,640.00", "nil")],
    "K98": [(2023, "12,300,000.00", "11,862,500.00", "1,765,600.00", "1,765,600.00", "972,320.00", "793,280.00", "nil"),
            (2024, "28,750,000.00", "29,537,500.00", "5,159,200.00", "5,159,200.00", "5,159,200.00", "nil", "nil"),
            (2025, "33,100,000.00", "33,942,500.75", "6,004,960.14", "6,004,960.14", "5,514,944.14", "490,016.00", "nil")],
    "K97": [(2023, "24,000,000.01", "22,522,500.01", "3,556,320.00", "3,556,320.00", "2,370,879.99", "1,185,440.01", "nil"),
            (2024, "36,000,000.02", "35,497,500.02", "6,047,520.00", "6,047,520.00", "4,031,680.01", "2,015,840.00", "0.01"),
            (2025, "45,000,000.01", "44,977,500.01", "7,867,680.00", "7,867,680.00", "2,622,560.00", "5,245,120.00", "nil")]}
# payments per partner and YA as (kind, amount, credit note); hand/tcc-expected.md payment tables
PAYMENTS = {
    "K99": {("P1", 2023): [("direct", "1,368,560.00", None)], ("P1", 2024): [("direct", "2,000,000.00", None)],
            ("P2", 2023): [("deducted_at_source", "100,000.00", "SYNTH-CN-9901"), ("direct", "1,268,560.00", None)],
            ("P2", 2024): [("direct", "2,300,000.00", None)], ("P2", 2025): [("direct", "2,776,640.00", None)]},
    "K98": {("P1", 2023): [("direct", "972,320.00", None)], ("P1", 2024): [("direct", "2,991,200.00", None)],
            ("P1", 2025): [("direct", "3,000,000.00", None)],
            ("P2", 2024): [("deducted_at_source", "50,000.50", "SYNTH-CN-9801"), ("direct", "2,117,999.50", None)],
            ("P2", 2025): [("direct", "2,514,944.14", None)]},
    "K97": {("P1", 2023): [("direct", "1,185,440.00", None)], ("P1", 2024): [("direct", "2,015,840.01", None)],
            ("P2", 2023): [("direct", "1,185,439.99", None)], ("P2", 2024): [("direct", "2,015,840.00", None)],
            ("P2", 2025): [("deducted_at_source", "22,560.00", "SYNTH-CN-9701"), ("direct", "2,600,000.00", None)]}}
SHARES = {"K99": ["1/2", "1/2"], "K98": ["3/5", "2/5"], "K97": ["1/3", "1/3", "1/3"]}

def md_table(md, heading, start=0):
    # the body rows of the first table after the line `heading`, at or after position start
    lines = md[md.index(heading, start):].split("\n")
    first = next(k for k, l in enumerate(lines) if l.startswith("|"))
    rows = []
    for l in lines[first + 2:]:
        if not l.startswith("|"): break
        rows.append([c.strip() for c in l.strip("|").split("|")])
    return rows

class Oracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = {k: cli(fixture(k))[1].decode("utf-8") for k in ORACLE}
        cls.js = {k: json.loads(cli(fixture(k, "--format", "json"))[1]) for k in ORACLE}

    def test_partner_lines_json(self):
        """Per partner per YA, both column sets, to the kobo (hand/tcc-expected.md tables); both sets agree; TIN per OL-044."""
        for k, partners in ORACLE.items():
            got = self.js[k]["partners"]
            self.assertEqual([(p["code"], p["share"], p["tin"]) for p in got],
                             [(c, s, partners[c][0]) for c, s in zip(partners, SHARES[k])])
            for p in got:
                for y, row in zip(p["years"], partners[p["code"]][1]):
                    with self.subTest(fixture=k, partner=p["code"], ya=row[0]):
                        a, b = y["pita_s85_3"], y["ntaa_s72_3"]
                        line = (y["ya"], b["total_profits"]["text"], a["chargeable_income"]["text"], a["tax_payable"]["text"],
                               a["tax_paid"]["text"], a["tax_outstanding"]["text"], y["overpaid"]["text"])
                        self.assertEqual(line, row)
                        self.assertEqual((a["row"], b["row"], a["tin"]), ("OL-044", "NTAA-054", partners[p["code"]][0]))
                        for key in ("chargeable_income", "tax_payable", "tax_paid", "tax_outstanding"):
                            self.assertEqual(a[key], b[key])

    def test_partner_lines_md(self):
        """The markdown has both column-set tables per partner with the same figures, the TIN in each PITA row."""
        for k, partners in ORACLE.items():
            md = self.md[k]
            for (code, (tin, rows)), share in zip(partners.items(), SHARES[k]):
                with self.subTest(fixture=k, partner=code):
                    at = md.index(f"## Partner {code} (share {share})\n\n- TIN (OL-044): {tin}\n")
                    self.assertEqual(md_table(md, "PITA s.85(3) column set (OL-044):", at),
                                     [[str(r[0]), r[2], r[3], r[4], r[5], tin] for r in rows])
                    self.assertEqual(md_table(md, "NTAA s.72(3) column set (NTAA-054):", at), [[str(r[0]), *r[1:6]] for r in rows])
                    over = "; ".join(f"{r[0]} {r[6]}" for r in rows)
                    self.assertIn(f"Overpaid (in neither column set; refund or credit is for the accountant): {over}\n", md[at:])

    def test_payments(self):
        """Payments per partner and YA, tax deducted at source with its credit note (OL-046), years with no payment listed."""
        for k, expected in PAYMENTS.items():
            for p in self.js[k]["partners"]:
                for y in p["years"]:
                    with self.subTest(fixture=k, partner=p["code"], ya=y["ya"]):
                        got = [(x["kind"], x["amount"]["text"], x["credit_note_ref"]) for x in y["payments"]]
                        self.assertEqual(got, expected.get((p["code"], y["ya"]), []))
        self.assertIn("| 2024 | deducted at source | 50,000.50 | 2024-06-30 | SYNTH-RCPT-9804 | SYNTH-CN-9801 |\n", self.md["K98"])
        self.assertIn("Payments: none\n\nYears with no payment: 2023, 2024, 2025\n", self.md["K97"])

    def test_annex(self):
        """The annex per YA, labelled "not a TCC figure", in both formats (hand/tcc-expected.md annex tables)."""
        for k, rows in ANNEX.items():
            with self.subTest(fixture=k):
                annex = self.js[k]["annex"]
                self.assertEqual(annex["label"], "not a TCC figure")
                self.assertEqual([(y["ya"], y["adjusted_profit"]["text"], y["total_income"]["text"], y["tax_payable_total"]["text"],
                                   y["sum_of_partners_tax_payable"]["text"], y["tax_paid"]["text"], y["tax_outstanding"]["text"],
                                   y["overpaid"]["text"]) for y in annex["years"]], rows)
                self.assertEqual(md_table(self.md[k], "## Partnership annex: not a TCC figure"), [[str(r[0]), *r[1:]] for r in rows])

    def test_annex_identity(self):
        """In every fixture and year: paid + outstanding - overpaid = sum of the partners' tax payable (exact values)."""
        for k in ORACLE:
            for y in self.js[k]["annex"]["years"]:
                with self.subTest(fixture=k, ya=y["ya"]):
                    keys = ("tax_paid", "tax_outstanding", "overpaid", "sum_of_partners_tax_payable")
                    ex = {key: F(y[key]["exact"]) for key in keys}
                    self.assertEqual(ex["tax_paid"] + ex["tax_outstanding"] - ex["overpaid"], ex["sum_of_partners_tax_payable"])

    def test_never_netted(self):
        """Outstanding and overpaid are summed per partner, never netted: K99 YA 2024 shows both, and every annex year is the sum."""
        y = self.js["K99"]["annex"]["years"][1]
        self.assertEqual((y["tax_outstanding"]["text"], y["overpaid"]["text"]), ("226,560.00", "73,440.00"))
        for k in ORACLE:
            for n, y in enumerate(self.js[k]["annex"]["years"]):
                lines = [p["years"][n] for p in self.js[k]["partners"]]
                with self.subTest(fixture=k, ya=y["ya"]):
                    owed = sum(F(l["pita_s85_3"]["tax_outstanding"]["exact"]) for l in lines)
                    self.assertEqual(F(y["tax_outstanding"]["exact"]), owed)
                    self.assertEqual(F(y["overpaid"]["exact"]), sum(F(l["overpaid"]["exact"]) for l in lines))

    def test_nil_only_for_zero(self):
        """"nil" is printed for a zero kobo difference only, as {"text": "nil", "exact": "0"}; paid of zero prints 0.00."""
        for k in ORACLE:
            objs = [o for p in self.js[k]["partners"] for y in p["years"] for o in (y["pita_s85_3"]["tax_outstanding"], y["overpaid"])]
            objs += [o for y in self.js[k]["annex"]["years"] for o in (y["tax_outstanding"], y["overpaid"])]
            for o in objs:
                with self.subTest(fixture=k, obj=o):
                    self.assertEqual(o["text"] == "nil", F(o["exact"]) == 0)
                    if o["text"] == "nil": self.assertEqual(o, {"text": "nil", "exact": "0"})
        self.assertEqual(self.js["K98"]["partners"][1]["years"][0]["pita_s85_3"]["tax_paid"], {"text": "0.00", "exact": "0"})

    def test_exact_fields(self):
        """JSON exact fields from hand/tcc-report-expected.md (d): K98 P2 YA 2025 and the K97 one-kobo lines."""
        y = self.js["K98"]["partners"][1]["years"][2]
        self.assertEqual(y["pita_s85_3"]["chargeable_income"], {"text": "11,345,600.60", "exact": "56728003/5"})
        self.assertEqual(y["pita_s85_3"]["tax_payable"], {"text": "2,514,944.14", "exact": "314368018/125"})
        self.assertEqual(y["pita_s85_3"]["tax_paid"], {"text": "2,514,944.14", "exact": "125747207/50"})
        self.assertEqual(y["ntaa_s72_3"]["total_profits"], {"text": "14,432,000.75", "exact": "57728003/4"})
        self.assertEqual(self.js["K97"]["partners"][0]["years"][1]["overpaid"], {"text": "0.01", "exact": "1/100"})
        owed = self.js["K97"]["partners"][1]["years"][0]["pita_s85_3"]["tax_outstanding"]
        self.assertEqual(owed, {"text": "0.01", "exact": "1/100"})
        self.assertEqual([y["tax_payable_total"]["exact"] for y in self.js["K97"]["annex"]["years"]],
                         ["11113500006/3125", "18898500012/3125", "24586500006/3125"])

    def test_blocks_a_and_b(self):
        """Block (a), the K98 P2 partner block, and block (b), the K97 annex, are in the markdown as exact text."""
        self.assertIn("\n\n" + hand_block("a") + "\n## Partnership annex", self.md["K98"])
        self.assertIn("\n\n" + hand_block("b") + "\n## Carried from the income report", self.md["K97"])

    def test_header_and_sections(self):
        """First line, title, report sha256, section order and JSON key order (hand/tcc-report-expected.md (d), (f))."""
        for k, sha in (("K99", PINS["evals/tcc-pack/inputs/K99-income-report.json"]),
                       ("K98", PINS["evals/tcc-pack/inputs/K98-income-report.json"])):
            md, js = self.md[k], self.js[k]
            with self.subTest(fixture=k):
                self.assertTrue(md.startswith(NOTICE + "\n\n# TCC working table: " + k + " ("))
                self.assertIn(f"\n- Income report (sha256): {sha}\n", md)
                self.assertEqual([l for l in md.split("\n") if l.startswith("## ")],
                                 ["## Header"] + [f"## Partner {c} (share {s})" for c, s in zip(ORACLE[k], SHARES[k])] +
                                 ["## Partnership annex: not a TCC figure", "## Carried from the income report (word for word)",
                                  "## Open points for the accountant", "## Evidence index (references only; no document is copied)"])
                self.assertEqual(list(js), ["notice", "status", "header", "partners", "annex", "carried", "open_points", "evidence"])
                self.assertEqual((js["notice"], js["status"], js["header"]["report_sha256"]), (NOTICE, "COMPLETE", sha))
                self.assertEqual(list(js["header"]), ["client_code", "client_name", "application_year", "years", "regime",
                                                      "report_sha256", "reference_sha256"])
                self.assertEqual(len(js["open_points"]), 17)

class KoboCases(unittest.TestCase):
    def kobo_run(self, field, value):
        r = report("K99")
        r["computation"][0]["years"][0]["tax_payable"][field] = value
        with tempfile.TemporaryDirectory() as tmp:
            args = [write(tmp, "r.json", r), INPUTS / "K99-tcc.json", "--ref-dir", REFS]
            code, js, err = cli(args + ["--format", "json"])
            md = cli(args)[1].decode("utf-8")
        self.assertEqual((code, err), (0, ""))
        y = json.loads(js)["partners"][0]["years"][0]
        return (y["pita_s85_3"]["tax_payable"]["text"], y["pita_s85_3"]["tax_outstanding"]["text"], y["overpaid"]["text"]), md

    def test_case_1_half_kobo_rounds_up(self):
        """hand/tcc-kobo-cases.md case 1: exact 1,368,560.005 gives payable 1,368,560.01 and outstanding 0.01."""
        got, md = self.kobo_run("exact", "1368560005/1000")
        self.assertEqual(got, ("1,368,560.01", "0.01", "nil"))
        self.assertIn("| 2023 | 6,569,000.00 | 1,368,560.01 | 1,368,560.00 | 0.01 | SYNTH-TIN-0001 |\n", md)

    def test_case_2_text_never_read(self):
        """hand/tcc-kobo-cases.md case 2: the text field set to 0.00 changes nothing; payable comes from the exact field."""
        got, md = self.kobo_run("text", "0.00")
        self.assertEqual(got, ("1,368,560.00", "nil", "nil"))

# stop builders: each changes copies of the K99 report r and tcc input t and returns them
def ch(*edits):
    # edits: ("r" or "t", path, value); value DEL deletes the key
    def build(r, t):
        for which, path, value in edits:
            set_at(r if which == "r" else t, path, value)
        return r, t
    return build

def incomplete_report(r, t):
    return load("K99-income-report-incomplete.json"), t

def year_2026(r, t):
    r["header"]["years"] = [2023, 2024, 2026]
    for c in r["computation"]: c["years"][2]["ya"] = 2026
    r["totals"]["2026"] = r["totals"].pop("2025")
    return r, t

def two_years(r, t):
    r["header"]["years"] = [2024, 2025]
    for c in r["computation"]: del c["years"][0]
    del r["totals"]["2023"]
    return r, t

def extra_partner(code):
    def build(r, t):
        t["partners"].append({"code": code, "tin": it("SYNTH-TIN-0099"), "withheld_not_remitted": it(False)})
        return r, t
    return build

PAY1, CN = ["payments", 0], ["payments", 2, "credit_note_ref"]
# (code, step, ref, reason, builder): hand/tcc-stop-order.md steps and refs; reasons as the approved fixed wording
STOP_CASES = [
    ("T5", "a", "zz", "unknown key 'zz'", ch(("t", ["zz"], 1))),
    ("T5", "a", "payments[1].zz", "unknown key 'zz'", ch(("t", PAY1 + ["zz"], 1))),
    ("T5", "a", "payments", "missing", ch(("t", ["payments"], DEL))),
    ("T5", "a", "payments[1].amount", "payments[1].amount is not a valid amount", ch(("t", PAY1 + ["amount"], it("1,234.56")))),
    ("T5", "a", "payments[1].amount", "amount must be above zero", ch(("t", PAY1 + ["amount"], it(0)))),
    ("T5", "a", "payments[1].amount", "amount must be a whole number of kobo",
     ch(("t", PAY1 + ["amount"], it(money.load_json("100.005"))))),
    ("T5", "a", "payments[1].kind", "kind must be direct or deducted_at_source", ch(("t", PAY1 + ["kind"], it("cash")))),
    ("T5", "a", "payments[1].date_paid", "date is not a real date", ch(("t", PAY1 + ["date_paid"], it("2024-02-30")))),
    ("T5", "a", "payments[1].amount", "supplied_by must be non-empty text", ch(("t", PAY1 + ["amount", "supplied_by"], " "))),
    ("T5", "a", "payments[1].credit_note_ref", "a credit note reference is only for tax deducted at source",
     ch(("t", PAY1 + ["credit_note_ref"], it("SYNTH-CN-9901")))),
    ("T5", "a", "partners[2].code", "code must be unique text", ch(("t", ["partners", 1, "code"], "P1"))),
    ("T5", "a", "evidence[2].ref", "ref must be unique text", ch(("t", ["evidence", 1, "ref"], "SYNTH-RCPT-9901"))),
    ("T5", "a", "client_code", "client_code differs from the report's client code", ch(("t", ["client_code"], "K98"))),
    ("T5", "a", "application_year", "must be a whole number", ch(("t", ["application_year"], it("2026")))),
    ("T5", "a", "partners[1].withheld_not_remitted", "must be true or false",
     ch(("t", ["partners", 0, "withheld_not_remitted"], it("no")))),
    ("T1", "b", "status", "the income-computation report is not COMPLETE: it has no figures to use", incomplete_report),
    ("T1", "b", "computation", "not a complete income report", ch(("r", ["computation"], DEL))),
    ("T2", "c", "header.regime", "regime 'new' is not old law (PITA)", ch(("r", ["header", "regime"], "new"))),
    ("T2", "c", "header.years", "2026 regime not implemented", year_2026),
    ("T2", "c", "application_year", "application year 2027 needs YA 2026: 2026 regime not implemented",
     ch(("t", ["application_year", "value"], 2027))),
    ("T3", "d", "header.reference_sha256", "reference files changed since the report was made: run the income computation again",
     ch(("r", ["header", "reference_sha256", "nta-2025.md"], "0" * 64))),
    ("T4", "e", "application_year",
     "the report must cover the 3 years immediately before the application year (only 2026 works in this build)",
     ch(("t", ["application_year", "value"], 2025))),
    ("T4", "e", "application_year",
     "the report must cover the 3 years immediately before the application year (only 2026 works in this build)", two_years),
    ("T6", "f", "partners", "no TIN for partner P2", ch(("t", ["partners", 1], DEL))),
    ("T6", "f", "partners[1].tin", "no TIN for partner P1", ch(("t", ["partners", 0, "tin"], DEL))),
    ("T6", "f", "partners[1].tin", "no TIN for partner P1", ch(("t", ["partners", 0, "tin"], it("  ")))),
    ("T8", "g", "partners[3].code", "a partner in the tcc input is not in the report", extra_partner("PX")),
    ("T8", "g", "payments[1]", "a payment's partner or year is not in the report", ch(("t", PAY1 + ["partner"], "PZ"))),
    ("T8", "g", "payments[2]", "a payment's partner or year is not in the report", ch(("t", ["payments", 1, "ya"], 2022))),
    ("T7", "h", "payments[1].evidence_ref", "payment has no evidence reference in the evidence list",
     ch(("t", PAY1 + ["evidence_ref"], DEL))),
    ("T7", "h", "payments[1].evidence_ref", "payment has no evidence reference in the evidence list",
     ch(("t", PAY1 + ["evidence_ref"], it("SYNTH-NONE")))),
    ("T7", "h", "payments[3].credit_note_ref", "tax deducted at source needs a credit note reference in the evidence list",
     ch(("t", CN, DEL))),
    ("T7", "h", "payments[3].credit_note_ref", "tax deducted at source needs a credit note reference in the evidence list",
     ch(("t", CN, it("SYNTH-NONE")))),
    ("T10", "i", "payments[2].evidence_ref", "evidence reference used on more than one payment",
     ch(("t", ["payments", 1, "evidence_ref"], it("SYNTH-RCPT-9901")))),
    ("T9", "j", "partners[2].withheld_not_remitted", "tax deducted and not remitted (OL-045)",
     ch(("t", ["partners", 1, "withheld_not_remitted", "value"], True))),
    ("T11", "k", "computation[1].years[2].minimum_tax", "minimum tax binds on a report line",
     ch(("r", ["computation", 0, "years", 1, "minimum_tax", "binds"], True))),
]
STEP_NAMES = {"a": "tcc input structure", "b": "report status", "c": "regime and years", "d": "reference files",
              "e": "application year", "f": "TIN per partner", "g": "payments match the report", "h": "payment evidence",
              "i": "evidence used once", "j": "tax withheld and not remitted", "k": "minimum tax"}

def stop_of(build):
    # (TccStop, the tcc document) for a builder, or (None, tcc) when no stop is raised
    r, t = build(report("K99"), tcc("K99"))
    try: run_docs(r, t)
    except ts.TccStop as err: return err, t
    return None, t

class Stops(unittest.TestCase):
    def test_every_code_and_step_has_a_case(self):
        """The cases cover T1 to T11 and every step a to k, each code at its own step (hand/tcc-stop-order.md)."""
        self.assertEqual(sorted({c[0] for c in STOP_CASES}, key=lambda s: int(s[1:])), [f"T{n}" for n in range(1, 12)])
        self.assertEqual(sorted({c[1] for c in STOP_CASES}), list("abcdefghijk"))
        self.assertEqual(len({(c[0], c[1]) for c in STOP_CASES}), 11)

    def test_each_stop(self):
        """Each case stops with its code, exact reason, ref and step."""
        for code, step, ref, reason, build in STOP_CASES:
            with self.subTest(code=code, ref=ref):
                err, _ = stop_of(build)
                self.assertIsNotNone(err)
                self.assertEqual((err.code, err.reason, err.ref, err.step), (code, reason, ref, step))

    def test_stop_output(self):
        """The stop output names the checks passed before it, says "No table figures are given." and holds no figure."""
        for code, step, ref, reason, build in STOP_CASES:
            with self.subTest(code=code, ref=ref):
                err, t = stop_of(build)
                passed = list("abcdefghijk"[:"abcdefghijk".index(step)])
                obj = json.loads(ts.render_stop_json(t, err))
                self.assertEqual(obj["stop"], {"code": code, "reason": reason, "ref": ref, "step": step,
                                               "step_name": STEP_NAMES[step], "passed": passed})
                self.assertEqual((obj["notice"], obj["status"], obj["message"]), (NOTICE, "INCOMPLETE", "No table figures are given."))
                md = ts.render_stop_md(t, err)
                done = ", ".join(f"{s} ({STEP_NAMES[s]})" for s in passed) or "none"
                self.assertTrue(md.endswith(f"- Stop: {code}\n- Reason: {reason}\n- Row or input: {ref}\n- Stopped at step: {step} "
                                            f"({STEP_NAMES[step]})\n- Checks passed before the stop: {done}\n\n"
                                            "No table figures are given.\n"), md)
                for text in (md, json.dumps(obj, ensure_ascii=False)):
                    self.assertIsNone(MONEY.search(text))
                    self.assertIsNone(FORBID.search(text))

def both(*builders):
    def build(r, t):
        for b in builders: r, t = b(r, t)
        return r, t
    return build

class StopOrder(unittest.TestCase):
    def test_first_stop_wins(self):
        """Two faults at once report the earlier step: the four pairs of hand/tcc-stop-order.md, and two more."""
        app_2025 = ch(("t", ["application_year", "value"], 2025))
        pairs = [("T5", "zz", both(ch(("t", ["zz"], 1)), incomplete_report)),
                 ("T1", "status", both(incomplete_report, app_2025)),
                 ("T3", "header.reference_sha256", both(ch(("r", ["header", "reference_sha256", "nta-2025.md"], "0" * 64)), app_2025)),
                 ("T6", "partners[1].tin", both(ch(("t", ["partners", 0, "tin"], DEL)), ch(("t", PAY1 + ["partner"], "PZ")))),
                 ("T7", "payments[1].evidence_ref",
                  both(ch(("t", PAY1 + ["evidence_ref"], it("SYNTH-NONE"))),
                       ch(("t", ["payments", 2, "evidence_ref"], it("SYNTH-RCPT-9902"))))),
                 ("T9", "partners[1].withheld_not_remitted",
                  both(ch(("t", ["partners", 0, "withheld_not_remitted", "value"], True)),
                       ch(("r", ["computation", 0, "years", 0, "minimum_tax", "binds"], True))))]
        for code, ref, build in pairs:
            with self.subTest(code=code):
                err, _ = stop_of(build)
                self.assertEqual((err.code, err.ref), (code, ref))

    def test_step_map(self):
        """Each code belongs to one step, in the order of hand/tcc-stop-order.md."""
        self.assertEqual([s for s, _ in ts.STEPS], list("abcdefghijk"))
        self.assertEqual(ts.STEP_OF, {"T5": "a", "T1": "b", "T2": "c", "T3": "d", "T4": "e", "T6": "f", "T8": "g", "T7": "h",
                                      "T10": "i", "T9": "j", "T11": "k"})

def swap_years(r, t):
    ys = r["computation"][0]["years"]
    ys[0]["ya"], ys[1]["ya"] = ys[1]["ya"], ys[0]["ya"]
    return r, t

def r_set(path, value):
    return ch(("r", path, value))

Y, A, B, FA = ["computation", 0, "years", 0], ["allowances", 0, "years"], ["basis_periods"], ["for_the_accountant"]
OPEN = FA + ["open_rows_relied_on", 0]
# fix 1 (build-log "E3 fix 1"): a missing or wrong-typed nested report key stops T1 at step b with its 1-based path
NESTED = [
    ("computation[1].code", r_set(["computation", 0, "code"], DEL)), ("computation[1].code", r_set(["computation", 0, "code"], 1)),
    ("computation[1].code", r_set(["computation", 0], "x")), ("computation[2].share", r_set(["computation", 1, "share"], DEL)),
    ("computation[2].share", r_set(["computation", 1, "share"], 5)), ("computation[1].years", r_set(["computation", 0, "years"], DEL)),
    ("computation[2].years", r_set(["computation", 1, "years"], "x")), ("computation[1].years", swap_years),
    ("computation[1].years", r_set(["computation", 0, "years", 2], DEL)),
    ("computation[1].years[1].ya", r_set(Y + ["ya"], DEL)), ("computation[1].years[1].ya", r_set(Y + ["ya"], True)),
    ("computation[1].years[1].ya", r_set(["computation", 0, "years", 0], "x")),
    ("computation[1].years[1].total_income", r_set(Y + ["total_income"], DEL)),
    ("computation[2].years[3].chargeable_income", r_set(["computation", 1, "years", 2, "chargeable_income"], "1,000.00")),
    ("computation[1].years[2].tax_payable", r_set(["computation", 0, "years", 1, "tax_payable"], DEL)),
    ("computation[1].years[1].tax_payable.exact", r_set(Y + ["tax_payable", "exact"], DEL)),
    ("computation[1].years[1].tax_payable.exact", r_set(Y + ["tax_payable", "exact"], "abc")),
    ("computation[1].years[1].tax_payable.exact", r_set(Y + ["tax_payable", "exact"], "1/0")),
    ("computation[1].years[1].tax_payable.exact", r_set(Y + ["tax_payable", "exact"], 5)),
    ("computation[1].years[1].tax_payable.exact", r_set(Y + ["tax_payable", "exact"], " 5")),
    ("computation[1].years[1].total_income.exact", r_set(Y + ["total_income", "exact"], "1.5")),
    ("computation[1].years[1].minimum_tax", r_set(Y + ["minimum_tax"], DEL)),
    ("computation[1].years[1].minimum_tax.binds", r_set(Y + ["minimum_tax", "binds"], DEL)),
    ("computation[1].years[1].minimum_tax.binds", r_set(Y + ["minimum_tax", "binds"], "no")),
    ("computation[1].years[1].cap_a", r_set(Y + ["cap_a"], DEL)), ("computation[1].years[1].cap_a", r_set(Y + ["cap_a"], "x")),
    ("totals.2024", r_set(["totals", "2024"], DEL)), ("totals.2025", r_set(["totals", "2025"], "x")),
    ("totals.2023.adjusted_profit", r_set(["totals", "2023", "adjusted_profit"], DEL)),
    ("totals.2025.total_income.exact", r_set(["totals", "2025", "total_income", "exact"], "x/2")),
    ("totals.2023.tax_payable", r_set(["totals", "2023", "tax_payable"], "2,737,120.00")),
    ("basis_periods[1].ya", r_set(B + [0, "ya"], DEL)), ("basis_periods[2].start", r_set(B + [1, "start"], DEL)),
    ("basis_periods[3].end", r_set(B + [2, "end"], "2025-13-01")), ("basis_periods[1].start", r_set(B + [0, "start"], "20230301")),
    ("basis_periods[1].rule", r_set(B + [0, "rule"], 1)), ("basis_periods[2].ya", r_set(B + [1], "x")),
    ("allowances[1].years", r_set(["allowances", 0, "years"], DEL)), ("allowances[1].years[1].ya", r_set(A + [0, "ya"], DEL)),
    ("allowances[1].years[2].initial", r_set(A + [1, "initial"], DEL)),
    ("allowances[1].years[1].annual.exact", r_set(A + [0, "annual", "exact"], "bad")),
    ("allowances[2].years", r_set(["allowances", 1], "x")),
    ("for_the_accountant.assumptions_applied", r_set(FA + ["assumptions_applied"], DEL)),
    ("for_the_accountant.assumptions_applied", r_set(FA + ["assumptions_applied"], "x")),
    ("for_the_accountant.assumptions_applied[1]", r_set(FA + ["assumptions_applied", 0], 1)),
    ("for_the_accountant.open_rows_relied_on", r_set(FA + ["open_rows_relied_on"], DEL)),
    ("for_the_accountant.open_rows_relied_on[1].row", r_set(OPEN + ["row"], DEL)),
    ("for_the_accountant.open_rows_relied_on[1].status", r_set(OPEN + ["status"], 1)),
    ("for_the_accountant.open_rows_relied_on[1].rule", r_set(OPEN + ["rule"], DEL)),
    ("for_the_accountant", r_set(FA + ["extra"], 1)), ("for_the_accountant.open_rows_relied_on[1]", r_set(OPEN + ["extra"], 1)),
    ("header.years[1]", r_set(["header", "years", 0], "2023")), ("header.assumptions[1]", r_set(["header", "assumptions", 0], 1)),
    ("header.tcc_notes[2]", r_set(["header", "tcc_notes", 1], None)), ("header.notes[1]", r_set(["header", "notes", 0], 1)),
]

class NestedKeys(unittest.TestCase):
    def test_nested_keys_stop_t1(self):
        """55 nested cases (build-log "E3 fix 1") each stop T1 "not a complete income report" at step b with the key path."""
        self.assertEqual(len(NESTED), 55)
        for ref, build in NESTED:
            with self.subTest(ref=ref):
                err, _ = stop_of(build)
                self.assertIsNotNone(err)
                self.assertEqual((err.code, err.reason, err.ref, err.step), ("T1", "not a complete income report", ref, "b"))

    def test_nested_key_cli(self):
        """Through the command line a nested-key stop exits 3 with nothing on stderr (no traceback)."""
        r = report("K99")
        del r["totals"]["2024"]
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = cli([write(tmp, "r.json", r), INPUTS / "K99-tcc.json", "--ref-dir", REFS])
        self.assertEqual((code, err), (3, ""))
        self.assertIn("- Stop: T1\n- Reason: not a complete income report\n- Row or input: totals.2024\n", out.decode("utf-8"))

# planted values typed into the tcc input; none may come back in the stop output (build-log "E3 fix 2" and "fix 2b")
PLANTED = [
    ("T5", ["1,234.56"], ch(("t", PAY1 + ["amount"], it("1,234.56")))),
    ("T5", ["abcQZ"], ch(("t", PAY1 + ["amount"], it("abcQZ")))),
    ("T5", ["5,000", "₦"], ch(("t", PAY1 + ["amount"], it("₦5,000.00")))),
    ("T5", ["2024-02-30"], ch(("t", PAY1 + ["date_paid"], it("2024-02-30")))),
    ("T5", ["cashQZ"], ch(("t", PAY1 + ["kind"], it("cashQZ")))),
    ("T5", ["1,234.56"], ch(("t", PAY1 + ["zz"], "1,234.56"))),
    ("T5", ["K98QZ"], ch(("t", ["client_code"], "K98QZ"))),
    ("T8", ["1,234.56"], extra_partner("1,234.56")),
    ("T8", ["9,999.99"], ch(("t", PAY1 + ["partner"], "9,999.99"))),
    ("T8", ["2017"], ch(("t", ["payments", 1, "ya"], 2017))),
]

class NoEcho(unittest.TestCase):
    def test_no_tcc_value_in_stop(self):
        """A T5 or T8 stop output never repeats a value typed into the tcc input, outside the title (the client code)."""
        for code, planted, build in PLANTED:
            with self.subTest(code=code, planted=planted):
                err, t = stop_of(build)
                self.assertEqual(err.code, code)
                md = "\n".join(l for l in ts.render_stop_md(t, err).split("\n") if not l.startswith("# "))
                stop = json.dumps(json.loads(ts.render_stop_json(t, err))["stop"], ensure_ascii=False)
                for text in (md, stop):
                    self.assertIsNone(MONEY.search(text))
                    for value in planted:
                        self.assertNotIn(value, text)

    def test_no_echo_cli(self):
        """Through the command line, both formats: the planted amount does not come back."""
        t = tcc("K99")
        t["payments"][0]["amount"] = it("1,234.56")
        with tempfile.TemporaryDirectory() as tmp:
            args = [INPUTS / "K99-income-report.json", write(tmp, "t.json", t), "--ref-dir", REFS]
            for fmt in ("md", "json"):
                code, out, err = cli(args + ["--format", fmt])
                with self.subTest(format=fmt):
                    self.assertEqual((code, err), (3, ""))
                    self.assertNotIn("1,234.56", out.decode("utf-8"))
                    self.assertIsNone(MONEY.search(out.decode("utf-8")))

# the E4 step 1 gap checks (build-log "E4 step 1"): each stops T1 "not a complete income report" at step b with its key
# path; planted is a typed value that may not come back outside the ref (None where it is too short to search for)
SH, SH2, AL = ["computation", 0, "share"], ["computation", 1, "share"], ["allowances", 0, "years", 0]
TOT, TP = ["totals", "2023"], Y + ["tax_payable", "exact"]

def extra_totals_year(r, t):
    r["totals"]["2099"] = copy.deepcopy(r["totals"]["2025"])
    return r, t

GAPS = [
    ("computation[1].share", None, r_set(SH, "x")), ("computation[1].share", "3/2", r_set(SH, "3/2")),
    ("computation[1].share", None, r_set(SH, "0")), ("computation[1].share", "1/0", r_set(SH, "1/0")),
    ("computation", "1/4", ch(("r", SH, "1/4"), ("r", SH2, "1/4"))), ("computation", None, r_set(SH2, "1")),
    ("computation[1].years[1].tax_payable.exact", "-1368560", r_set(TP, "-1368560")),
    ("computation[1].years[1].total_income.exact", "-8461250", r_set(Y + ["total_income", "exact"], "-8461250")),
    ("computation[1].years[1].chargeable_income.exact", "-6569000", r_set(Y + ["chargeable_income", "exact"], "-6569000")),
    ("totals.2023.tax_payable.exact", "-2737120", r_set(TOT + ["tax_payable", "exact"], "-2737120")),
    ("totals.2023.total_income.exact", "-16922500", r_set(TOT + ["total_income", "exact"], "-16922500")),
    ("totals.2023.adjusted_profit.exact", "-18500000", r_set(TOT + ["adjusted_profit", "exact"], "-18500000")),
    ("allowances[1].years[1].initial.exact", "-400000", r_set(AL + ["initial", "exact"], "-400000")),
    ("allowances[1].years[1].annual.exact", "-160000", r_set(AL + ["annual", "exact"], "-160000")),
    ("computation[1].years[1].tax_payable.exact", None, r_set(TP, " 5")),
    ("computation[1].years[1].tax_payable.exact", None, r_set(TP, "+5")),
    ("computation[1].years[1].tax_payable.exact", "5/0", r_set(TP, "5/0")),
    ("computation[1].years[1].tax_payable.exact", "1e3", r_set(TP, "1e3")),
    ("totals.2099", "2099", extra_totals_year),
]

def zero_tax(r, t):
    # every tax payable at zero, on the report lines and in the totals; the K99 payments stay as they are
    for obj in [l for c in r["computation"] for l in c["years"]] + list(r["totals"].values()):
        obj["tax_payable"] = {"text": "0.00", "exact": "0"}
    return r, t

def both_formats(build):
    # [(exit code, stdout text, stderr)] for markdown and JSON, from a builder on the K99 files
    r, t = build(report("K99"), tcc("K99"))
    with tempfile.TemporaryDirectory() as tmp:
        args = [write(tmp, "r.json", r), write(tmp, "t.json", t), "--ref-dir", REFS]
        return [(c, out.decode("utf-8"), err) for c, out, err in (cli(args + ["--format", f]) for f in ("md", "json"))]

def t1_shape_text(ref, n):
    # the whole expected output: hand/tcc-report-expected.md (c) (n 0 markdown, 1 JSON), K99 tcc input, with the reason
    # and ref of a step b shape stop in place of the status stop
    old = ["- Reason: the income-computation report is not COMPLETE: it has no figures to use\n- Row or input: status\n",
           '"reason": "the income-computation report is not COMPLETE: it has no figures to use",\n    "ref": "status",'][n]
    new = [f"- Reason: not a complete income report\n- Row or input: {ref}\n",
           f'"reason": "not a complete income report",\n    "ref": "{ref}",'][n]
    text = hand_block("c", n)
    if text.count(old) != 1: raise AssertionError("hand/tcc-report-expected.md (c) is not the logged text")
    return text.replace(old, new)

class Gaps(unittest.TestCase):
    def test_gap_stops(self):
        """The 19 gap cases, both formats: exit 3, empty stderr, the whole output equal to block (c) with T1 "not a
        complete income report" at step b, the key path as the ref and passed ["a"]; no figure, no planted value."""
        self.assertEqual(len(GAPS), 19)
        for ref, planted, build in GAPS:
            with self.subTest(ref=ref, planted=planted):
                (code, md, err), (jcode, js, jerr) = both_formats(build)
                self.assertEqual((code, err, jcode, jerr), (3, "", 3, ""))
                self.assertEqual(md, t1_shape_text(ref, 0))
                self.assertEqual(js, t1_shape_text(ref, 1))
                self.assertIn(f"\n- Stop: T1\n- Reason: not a complete income report\n- Row or input: {ref}\n- Stopped at "
                              "step: b (report status)\n- Checks passed before the stop: a (tcc input structure)\n", md)
                self.assertEqual(json.loads(js)["stop"], {"code": "T1", "reason": "not a complete income report", "ref": ref,
                                                          "step": "b", "step_name": "report status", "passed": ["a"]})
                for text in (md, js):
                    self.assertIsNone(MONEY.search(text))
                    if planted: self.assertNotIn(planted, text.replace(ref, ""))

    def test_zero_tax(self):
        """All tax payable at zero gives no stop, both formats: 0.00 payable, nil outstanding, and overpaid shown where a
        partner has paid (Anthony's E4 ruling). Other figures are the K99 rows of hand/tcc-expected.md."""
        (code, md, err), (jcode, js, jerr) = both_formats(zero_tax)
        self.assertEqual((code, err, jcode, jerr), (0, "", 0, ""))
        js = json.loads(js)
        for p, (pc, (tin, rows)) in zip(js["partners"], ORACLE["K99"].items()):
            for y, row in zip(p["years"], rows):
                with self.subTest(partner=pc, ya=row[0]):
                    for cs in ("pita_s85_3", "ntaa_s72_3"):
                        self.assertEqual(y[cs]["tax_payable"], {"text": "0.00", "exact": "0"})
                        self.assertEqual(y[cs]["tax_paid"]["text"], row[4])
                        self.assertEqual(y[cs]["tax_outstanding"], {"text": "nil", "exact": "0"})
                    self.assertEqual(y["overpaid"]["text"], "nil" if row[4] == "0.00" else row[4])
            with self.subTest(partner=pc, format="md"):
                at = md.index(f"## Partner {pc} (share 1/2)\n")
                self.assertEqual(md_table(md, "PITA s.85(3) column set (OL-044):", at),
                                 [[str(r[0]), r[2], "0.00", r[4], "nil", tin] for r in rows])
                self.assertEqual(md_table(md, "NTAA s.72(3) column set (NTAA-054):", at),
                                 [[str(r[0]), r[1], r[2], "0.00", r[4], "nil"] for r in rows])
                over = "; ".join(f"{r[0]} {'nil' if r[4] == '0.00' else r[4]}" for r in rows)
                self.assertIn(f"Overpaid (in neither column set; refund or credit is for the accountant): {over}\n", md[at:])
        annex = [[str(r[0]), r[1], r[2], "0.00", "0.00", r[5], "nil", r[5]] for r in ANNEX["K99"]]
        self.assertEqual(md_table(md, "## Partnership annex: not a TCC figure"), annex)
        self.assertEqual([[str(y["ya"]), y["adjusted_profit"]["text"], y["total_income"]["text"], y["tax_payable_total"]["text"],
                           y["sum_of_partners_tax_payable"]["text"], y["tax_paid"]["text"], y["tax_outstanding"]["text"],
                           y["overpaid"]["text"]] for y in js["annex"]["years"]], annex)

# tests for the E4 step 3 survivors (#16, #62, #63, #91, #94, #96): header value types, the open points, the carried
# section, the JSON key order and the evidence index; typed from the hand files and the logged inputs
HEADER_TYPES = [("T5", "a", "client_code", "client_code differs from the report's client code", "client_code", 99),
                ("T1", "b", "header.regime", "not a complete income report", "regime", 5),
                ("T1", "b", "header.client_name", "not a complete income report", "client_name", 5),
                ("T1", "b", "header.years", "not a complete income report", "years", "2023"),
                ("T1", "b", "header.reference_sha256", "not a complete income report", "reference_sha256", [])]

def stop_text(code, reason, ref, step, n):
    # the whole expected stop output: hand/tcc-report-expected.md (c) (n 0 markdown, 1 JSON), K99 tcc input, with this
    # stop in place of the status stop; JSON written as (c) says: json.dumps(indent=2, ensure_ascii=False) plus "\n"
    passed = list("abcdefghijk"[:"abcdefghijk".index(step)])
    if n == 1:
        obj = json.loads(hand_block("c", 1))
        obj["stop"] = {"code": code, "reason": reason, "ref": ref, "step": step, "step_name": STEP_NAMES[step], "passed": passed}
        return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    old = ("- Stop: T1\n- Reason: the income-computation report is not COMPLETE: it has no figures to use\n"
           "- Row or input: status\n- Stopped at step: b (report status)\n- Checks passed before the stop: a (tcc input structure)\n")
    done = ", ".join(f"{s} ({STEP_NAMES[s]})" for s in passed) or "none"
    new = (f"- Stop: {code}\n- Reason: {reason}\n- Row or input: {ref}\n- Stopped at step: {step} ({STEP_NAMES[step]})\n"
           f"- Checks passed before the stop: {done}\n")
    text = hand_block("c", 0)
    if text.count(old) != 1: raise AssertionError("hand/tcc-report-expected.md (c) is not the logged text")
    return text.replace(old, new)

REL, NOT, STOPPED = "relied on", "not relied on", "would have stopped the computation"
# the 17 standing open points (plan section 6, E2 wording) with the status each logged report gives (the same in K99,
# K98 and K97): OL-128 applied in the header, no OL-127 assumption, rule s.24(c) for YA 2025, cap_a on every line,
# YA 2023 a short first basis period with allowances, allowances present
OPEN_POINTS = [
    ("OL-128", "allocation of allowances and charges by the agreed profit share (assumption)", REL),
    ("OL-127", "carry-forward of allowances above the 66⅔% cap (assumption)", NOT),
    ("OL-108, OL-111", "no Table II annual rate for these asset classes (stop S8)", STOPPED),
    ("OL-048, OL-054", "the ₦25m boundary between small company and the minimum-tax turnover floor (companies only)", NOT),
    ("PITA s.36(2)", "loss relief is not built (stop S6)", STOPPED),
    ("OL-007, OL-010, OL-011", "CRA base: gross income for CRA taken as total income", REL),
    ("PITA s.24", "basis periods for a trade that began before 2023 are not built (stop S23 or S18)", STOPPED),
    ("PITA s.24(c)", "year 3 taken as accounting period 3 (s.24(c) gives a start date and no end date)", REL),
    ("OL-125", "para 27(7) cap base (partnership profit only) and the cap applied to a balancing allowance", REL),
    ("OL-093 to OL-101", "no time proration of allowances in a short first basis period", REL),
    ("OL-121", "allowances treated as claimed in every year", REL),
    ("OL-116, OL-103", "asset costs are capital expenditure not deducted under s.20; disposal value as supplied", REL),
    ("OL-117, OL-102", "business-use share on a balancing adjustment for a part-use asset (stop S27)", STOPPED),
    ("OL-018", "minimum tax base: 1% of total income, and how other income enters it", REL),
    ("OL-021", "national minimum wage amount (stop S15)", STOPPED),
    ("OL-044, NTAA-054", "which law governs a 2026 TCC for YA 2023 to 2025 (both column sets shown)", REL),
    ("NTAA-054", "\"total profits\" read as total income (PITA s.36(1))", REL),
]

# the K97 carried items, word for word from the logged inputs/K97-income-report.json
OL128 = ("Assumption OL-128=agreed-share applied: allowances and charges allocated by the agreed profit share; for the "
         "accountant to confirm")
NOTE1 = "Assumption (OL-121): allowances are treated as claimed in every year."
NOTE2 = ("Assumption (OL-116, OL-103): asset costs are capital expenditure not deducted under PITA s.20; disposal_value is "
         "net proceeds or the open-market value as supplied.")
RULE = "Partnership allowances and charges allocated to the partners by the agreed profit share"
K97_CARRIED = {"tcc_notes": ["partnership income plus declared other income", OL128], "assumptions": [OL128],
               "notes": [NOTE1, NOTE2], "for_the_accountant": {"assumptions_applied": [OL128],
                                                               "open_rows_relied_on": [{"row": "OL-128", "status": "OPEN",
                                                                                        "rule": RULE}]}}
K97_CARRIED_MD = ("## Carried from the income report (word for word)\n\n"
                  "- TCC notes:\n  - partnership income plus declared other income\n  - " + OL128 + "\n"
                  "- Assumptions:\n  - " + OL128 + "\n"
                  "- Notes:\n  - " + NOTE1 + "\n  - " + NOTE2 + "\n"
                  "- Assumptions applied:\n  - " + OL128 + "\n"
                  "- Open rows relied on:\n  - OL-128 (OPEN): " + RULE + "\n\n## Open points for the accountant\n")
# the K97 evidence list, from the logged inputs/K97-tcc.json, in input order: (ref, type, period); held by the accountant
K97_EVIDENCE = [("SYNTH-RCPT-9701", "payment receipt", "YA 2023"), ("SYNTH-RCPT-9702", "payment receipt", "YA 2024"),
                ("SYNTH-RCPT-9703", "payment receipt", "YA 2023"), ("SYNTH-RCPT-9704", "payment receipt", "YA 2024"),
                ("SYNTH-RCPT-9705", "deduction receipt", "YA 2025"), ("SYNTH-CN-9701", "credit note", "YA 2025"),
                ("SYNTH-RCPT-9706", "payment receipt", "YA 2025")]

class Survivors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = {k: cli(fixture(k))[1].decode("utf-8") for k in ORACLE}
        cls.js = {k: json.loads(cli(fixture(k, "--format", "json"))[1]) for k in ORACLE}

    def test_header_value_types(self):
        """A header value of the wrong type (#16), both formats: exit 3, empty stderr, the whole output equal to block (c)
        with this stop. client_code a number stops T5 at step a (it differs from the tcc client code); the others T1 at b."""
        for code, step, ref, reason, key, value in HEADER_TYPES:
            with self.subTest(key=key):
                (c, md, err), (jc, js, jerr) = both_formats(r_set(["header", key], value))
                self.assertEqual((c, err, jc, jerr), (3, "", 3, ""))
                self.assertEqual(md, stop_text(code, reason, ref, step, 0))
                self.assertEqual(js, stop_text(code, reason, ref, step, 1))

    def test_open_points(self):
        """The 17 open points with id, text and status (#62), for K99, K98 and K97, in JSON and in the markdown section."""
        for k in ORACLE:
            with self.subTest(fixture=k):
                self.assertEqual([(o["id"], o["text"], o["status"]) for o in self.js[k]["open_points"]], OPEN_POINTS)
                self.assertEqual([list(o) for o in self.js[k]["open_points"]], [["id", "text", "status"]] * 17)
                lines = "".join(f"- {i}: {t} ({s})\n" for i, t, s in OPEN_POINTS)
                self.assertIn("\n## Open points for the accountant\n\n" + lines + "\n## Evidence index", self.md[k])

    def test_carried_k97(self):
        """The K97 carried section word for word (#63, #96): the markdown lines and the JSON "carried" object."""
        self.assertIn("\n\n" + K97_CARRIED_MD, self.md["K97"])
        self.assertEqual(self.js["K97"]["carried"], K97_CARRIED)
        self.assertEqual(list(self.js["K97"]["carried"]), ["tcc_notes", "assumptions", "notes", "for_the_accountant"])

    def test_json_key_order(self):
        """JSON key order per hand/tcc-report-expected.md (d) for every partner, year, payment and annex year (#91)."""
        for k in ORACLE:
            js = self.js[k]
            with self.subTest(fixture=k):
                for p in js["partners"]:
                    self.assertEqual(list(p), ["code", "share", "tin", "years"])
                    for y in p["years"]:
                        self.assertEqual(list(y), ["ya", "pita_s85_3", "ntaa_s72_3", "overpaid", "payments"])
                        self.assertEqual(list(y["pita_s85_3"]), ["row", "chargeable_income", "tax_payable", "tax_paid",
                                                                 "tax_outstanding", "tin"])
                        self.assertEqual(list(y["ntaa_s72_3"]), ["row", "total_profits", "chargeable_income", "tax_payable",
                                                                 "tax_paid", "tax_outstanding"])
                        for pay in y["payments"]:
                            self.assertEqual(list(pay), ["kind", "amount", "date_paid", "evidence_ref", "credit_note_ref"])
                self.assertEqual(list(js["annex"]), ["label", "years"])
                for y in js["annex"]["years"]:
                    self.assertEqual(list(y), ["ya", "adjusted_profit", "total_income", "tax_payable_total",
                                               "sum_of_partners_tax_payable", "tax_paid", "tax_outstanding", "overpaid"])

    def test_evidence_k97(self):
        """The K97 evidence index (#94): the markdown table and the JSON list, in tcc input order."""
        self.assertEqual(md_table(self.md["K97"], "## Evidence index (references only; no document is copied)"),
                         [[r, t, p, "accountant"] for r, t, p in K97_EVIDENCE])
        self.assertEqual(self.js["K97"]["evidence"],
                         [{"ref": r, "type": t, "period": p, "held_by": "accountant"} for r, t, p in K97_EVIDENCE])

class Cli(unittest.TestCase):
    def test_block_c(self):
        """Both stop texts of hand/tcc-report-expected.md (c): T1 on an INCOMPLETE income report, exit 3, empty stderr."""
        args = [INPUTS / "K99-income-report-incomplete.json", INPUTS / "K99-tcc.json", "--ref-dir", REFS]
        self.assertEqual(cli(args), (3, hand_block("c", 0).encode("utf-8"), ""))
        self.assertEqual(cli(args + ["--format", "json"]), (3, hand_block("c", 1).encode("utf-8"), ""))

    def test_exit_codes(self):
        """Exit 0 and 3 write nothing on stderr; every usage or file error exits 1 with one stderr line and an empty stdout."""
        for args, expected in ((fixture("K98"), 0), (fixture("K98", "--format", "json"), 0),
                               ([INPUTS / "K99-income-report-incomplete.json", INPUTS / "K99-tcc.json", "--ref-dir", REFS], 3)):
            code, out, err = cli(args)
            self.assertEqual((code, err), (expected, ""))
            self.assertTrue(out)
        R, T = INPUTS / "K99-income-report.json", INPUTS / "K99-tcc.json"
        with tempfile.TemporaryDirectory() as tmp:
            bad = {"invalid": '{"client_code": ', "duplicate": '{"a": 1, "a": 2}', "nan": '{"a": NaN}'}
            for name, text in bad.items(): write(tmp, name + ".json", text)
            Path(tmp, "latin.json").write_bytes(b'{"a": "\xe9"}')
            Path(tmp, "refs").mkdir()
            cases = [
                ("no arguments", []), ("one argument", [R]), ("no --ref-dir", [R, T]),
                ("extra argument", [R, T, T, "--ref-dir", REFS]), ("unknown flag", [R, T, "--ref-dir", REFS, "--table", "partner"]),
                ("bad --format", [R, T, "--ref-dir", REFS, "--format", "html"]),
                ("--as-of form", [R, T, "--ref-dir", REFS, "--as-of", "2026-1-01"]),
                ("--as-of basic form", [R, T, "--ref-dir", REFS, "--as-of", "20261031"]),
                ("--as-of impossible", [R, T, "--ref-dir", REFS, "--as-of", "2026-02-30"]),
                ("--ref-dir missing", [R, T, "--ref-dir", Path(tmp, "none")]),
                ("--ref-dir without the files", [R, T, "--ref-dir", Path(tmp, "refs")]),
                ("report missing", [Path(tmp, "none.json"), T, "--ref-dir", REFS]),
                ("tcc missing", [R, Path(tmp, "none.json"), "--ref-dir", REFS]),
                ("invalid JSON report", [Path(tmp, "invalid.json"), T, "--ref-dir", REFS]),
                ("invalid JSON tcc", [R, Path(tmp, "invalid.json"), "--ref-dir", REFS]),
                ("duplicate key", [R, Path(tmp, "duplicate.json"), "--ref-dir", REFS]),
                ("non-finite number", [Path(tmp, "nan.json"), T, "--ref-dir", REFS]),
                ("non-UTF-8 report", [Path(tmp, "latin.json"), T, "--ref-dir", REFS]),
                ("non-UTF-8 tcc", [R, Path(tmp, "latin.json"), "--ref-dir", REFS]),
            ]
            for case, args in cases:
                with self.subTest(case=case):
                    code, out, err = cli(args)
                    self.assertEqual((code, out), (1, b""))
                    self.assertTrue(err.startswith("usage or file error: "), err)
                    self.assertEqual(err.count("\n"), 1, err)
        self.assertIn("reference folder not found", cli([R, T, "--ref-dir", HERE / "no-such-folder"])[2])
        self.assertIn("--as-of must be YYYY-MM-DD", cli([R, T, "--ref-dir", REFS, "--as-of", "20261031"])[2])

    def test_byte_identical_runs(self):
        """Two runs of each fixture give the same bytes in both formats."""
        for k in ORACLE:
            for fmt in ("md", "json"):
                with self.subTest(fixture=k, format=fmt):
                    args = fixture(k, "--format", fmt)
                    self.assertEqual(cli(args)[1], cli(args)[1])

    def test_as_of(self):
        """--as-of prints once in the header when given (markdown under Status; JSON last header key, or after client_name
        in a stop) and never when absent (hand/tcc-report-expected.md rules)."""
        stop = [INPUTS / "K99-income-report-incomplete.json", INPUTS / "K99-tcc.json", "--ref-dir", REFS]
        md = cli(fixture("K98", "--as-of", "2026-10-31"))[1].decode("utf-8")
        self.assertIn("\n\nStatus: COMPLETE\nAs of: 2026-10-31\n\n## Header\n", md)
        self.assertEqual(md.count("2026-10-31"), 1)
        js = json.loads(cli(fixture("K98", "--format", "json", "--as-of", "2026-10-31"))[1])
        self.assertEqual(list(js["header"])[-1], "as_of")
        self.assertEqual(js["header"]["as_of"], "2026-10-31")
        md = cli(stop + ["--as-of", "2026-10-31"])[1].decode("utf-8")
        self.assertIn("\n\nStatus: INCOMPLETE\nAs of: 2026-10-31\n\n- Stop: T1\n", md)
        js = json.loads(cli(stop + ["--format", "json", "--as-of", "2026-10-31"])[1])
        self.assertEqual(list(js), ["notice", "status", "client_code", "client_name", "as_of", "stop", "message"])
        for args in (fixture("K98"), fixture("K98", "--format", "json"), stop, stop + ["--format", "json"]):
            out = cli(args)[1].decode("utf-8")
            self.assertNotIn("As of", out)
            self.assertNotIn("as_of", out)

    def test_text_rules(self):
        """Every output: the notice first, UTF-8 with newline line endings, no em or en dash, no time of day, no run date,
        and no "granted", "due", "eligible" or "no TCC"."""
        stop = [INPUTS / "K99-income-report-incomplete.json", INPUTS / "K99-tcc.json", "--ref-dir", REFS]
        today = datetime.date.today().isoformat()
        for args in [fixture(k, "--format", f) for k in ORACLE for f in ("md", "json")] + [stop, stop + ["--format", "json"]]:
            with self.subTest(args=[str(a)[-30:] for a in args]):
                raw = cli(args)[1]
                text = raw.decode("utf-8")
                self.assertTrue(text.startswith(NOTICE) or json.loads(text)["notice"] == NOTICE)
                self.assertNotIn(b"\r", raw)
                self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))
                self.assertNotIn("\u2014", text)
                self.assertNotIn("\u2013", text)
                self.assertIsNone(re.search(r"[0-9]{2}:[0-9]{2}", text))
                self.assertNotIn(today, text)
                self.assertIsNone(FORBID.search(text), text[FORBID.search(text).start() - 40:][:80] if FORBID.search(text) else "")

    def test_cp1252_console(self):
        """With a cp1252 console the table still prints UTF-8 (the ⅔ and ₦ of the open points) and exits 0."""
        code, out, err = cli(fixture("K98"), env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("66⅔% cap", out.decode("utf-8"))
        self.assertIn("₦25m", out.decode("utf-8"))

    def test_runs_from_any_folder(self):
        """Plain python from the plugin root and from the scripts folder, no -I."""
        for cwd in (SCRIPTS.parent, SCRIPTS):
            r = subprocess.run([sys.executable, str(TOOL)] + [str(a) for a in fixture("K99")], capture_output=True, cwd=cwd)
            self.assertEqual(r.returncode, 0)
            self.assertTrue(r.stdout.startswith(NOTICE.encode("utf-8")))

# sha256 of the hand files, the inputs and the 5d files these tests rely on (build-log "E3 fix 3"; Anthony's pins 2026-10-25)
PINS = {
    "evals/tcc-pack/hand/tcc-expected.md": "cb33609e212d3ff507bca98911b0352c28a667a2b259704c179b5e0d76b4a08b",
    "evals/tcc-pack/hand/tcc-kobo-cases.md": "36d83035fd1e89a987c8a31b3b6b866d620f5b19abc067f996dcd1aad64125f0",
    "evals/tcc-pack/hand/tcc-report-expected.md": "cdac060bba933c7a8aa90e87887d8edbcd03a2f0020a5d7d4d0748fbec314b41",
    "evals/tcc-pack/hand/tcc-stop-order.md": "4da84b53228c9273c866e74222a0d8c45a7dadcc7c6bc9f7e99829dead8a599b",
    "evals/tcc-pack/inputs/K99-tcc.json": "424f2f83682408fb44d323df30bdd0fcceabe7473010d827c2288b5fb55971db",
    "evals/tcc-pack/inputs/K98-tcc.json": "0a84303f38bbdea16de6645040cd2bf9abb7b49a682219c32a9ce4d120490c7f",
    "evals/tcc-pack/inputs/K97-tcc.json": "9ef0113b72f33333596110bf97e3bb67b55e85ca552f70c4598f5b91b93e8cd8",
    "evals/tcc-pack/inputs/K99-income-report.json": "27326b50cc8c12e74883ccc8022b818b4d556b7f6e24a4a9c5404d0da99a129d",
    "evals/tcc-pack/inputs/K98-income-report.json": "1bb92c08bd382c1dfe0c402371bbd761ca4a4933ea5b46fac589b4307fa8b967",
    "evals/tcc-pack/inputs/K97-income-report.json": "fb04fd470c7bb801c6d501664d85c296ab3de9f8ab12f9d7aa5fed27d96875d9",
    "evals/tcc-pack/inputs/K99-income-report-incomplete.json": "7cc47ac03e25a6d5e9149d9f1257196620d2f64fa362c806b9e17bc9ac546e35",
    "scripts/basis_periods.py": "a77f84108489a655c3afb1ddcf55429a21ef2dde61e6bbf0a77d5b25a2185037",
    "scripts/capital_allowances.py": "0fef8bf3bd26e865406c2a0b648c8817fa85488188f741086a0782f81ab35fc0",
    "scripts/ca_disposals.py": "0503880976302da8174d67bd7210f9103427bd71c9503168e8997a834c6755a9",
    "scripts/partner_allocation.py": "6de39f1802a3d14115d4e9cbd97ba57cea65360c4f97d48c1f0263ead34615c8",
    "scripts/pit_reliefs_bands.py": "28ee7162c8e43eabc0fa8539b689d922e6eb45bf2daa6d32339c0dcd4cbf067c",
    "scripts/income_computation.py": "4d88dd9227b1a25bc1e6e88aa6757a5a0d109a670322ff82b174a4e2fb0e269b",
    "scripts/income_report.py": "f447645c67163aceba4b7552dcce0a38ea17135f0ea2959184910019091c4a5b",
    "scripts/money.py": "fff35e0640bda152ba247d5b4cb4bac44ff49f2be0c686a2ba935e8187a4716d",
    "scripts/ref_rows.py": "99f7bbe0b5a511f55fad822f404b9460b74377fd9738ca90c3ff7e01e94b3760",
    "skills/income-computation/SKILL.md": "432e651a4e8ec66d0fb429120bccace50c45ede16b3e2455649e7880f8a19869",
}

class Pins(unittest.TestCase):
    def test_pinned_files_unchanged(self):
        """The hand files, the inputs and the 5d files are the logged versions (tcc_summary.py itself is not pinned)."""
        for rel, digest in PINS.items():
            with self.subTest(file=rel):
                self.assertEqual(hashlib.sha256((SCRIPTS.parent / rel).read_bytes()).hexdigest(), digest)

    def test_no_float_literal(self):
        """tcc_summary.py has no float literal (exact money only)."""
        source = TOOL.read_text(encoding="utf-8")
        numbers = [t.string for t in tokenize.generate_tokens(io.StringIO(source).readline) if t.type == tokenize.NUMBER]
        self.assertEqual([n for n in numbers if "." in n or "e" in n.lower() or "j" in n.lower()], [])

if __name__ == "__main__":
    unittest.main()
