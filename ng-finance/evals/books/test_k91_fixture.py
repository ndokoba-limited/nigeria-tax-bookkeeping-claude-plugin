"""B9 read-back test: the K91 fixture writer (k91_fixture.py) against the hand file's own tables.

Writes the base fixture and variants V13 and V14b to a temporary folder, reads every file back through the
plugin's bank profiles (Moniepoint: python-calamine; Stanbic: openpyxl) and compares every cell with
bridge-expected.md sections 2 and 3 and its addendum A6 and A7 (sha256 pinned). Invented data only.

    python -B test_k91_fixture.py
"""
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
HAND_DIR = PLUGIN / "evals" / "books" / "hand"
HAND_DIR = HAND_DIR if (HAND_DIR / "bridge-expected.md").is_file() else HERE
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(HERE))

import k91_fixture as K  # noqa: E402
from bank_profiles import moniepoint, stanbic  # noqa: E402

HAND = HAND_DIR / "bridge-expected.md"
ADDENDUM = HAND_DIR / "bridge-expected-addendum.md"
HAND_SHA256 = "56924e2f61e4566e71e199ecb1b44b9668f46e57a60ce24aba83a23cf7cc8aa0"
ADDENDUM_SHA256 = "c7297f450dc3a016afe124c60c2dd1f4e1a5d82be67706cec6cc3b024d4f5c3c"
ADDENDUM_2 = HAND_DIR / "bridge-expected-addendum-2.md"
ADDENDUM_2_SHA256 = "cf59395cf459372bf7b3afd5de767db4f7beaa74190a7ce74e21ce912d2867f6"


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def amount(s):
    s = s.replace(",", "").strip()
    return round(float(s), 2) if s else 0.0


def section(text, start, stop=r"^#{2,3} "):
    m = re.search(rf"^#{{2,3}} {re.escape(start)}.*?$(.*?)(?={stop}|\Z)", text, flags=re.M | re.S)
    return m.group(1)


def table(block):
    rows = [cells(l) for l in block.split("\n") if l.startswith("| ")]
    return [r for r in rows[1:] if not set("".join(r)) <= set("-")]


SUMMARY = {"account_no": r"Account Number `([^`]+)`", "currency": r"Currency (\w+)",
           "date_range": r"Date `([^`]+)`", "opening_balance": r"Opening Balance ([\d,]+(?:\.\d{2})?)",
           "closing_balance": r"Closing Balance ([\d,]+(?:\.\d{2})?)",
           "total_debit_stated": r"Total Debit ([\d,]+(?:\.\d{2})?)",
           "total_credit_stated": r"Total Credit ([\d,]+(?:\.\d{2})?)"}


def summary(block, base=None):
    line = next(l for l in block.split("\n") if "Summary" in l and not l.startswith("|"))
    para = line[line.index("Summary"):]
    out = dict(base or {})
    for key, pat in SUMMARY.items():
        m = re.search(pat, para)
        if m:
            out[key] = m.group(1) if key in ("account_no", "currency", "date_range") else amount(m.group(1))
    return out


def moniepoint_rows(block):
    out = []
    for r in table(block):
        key, when, typ, ref, debit, credit, before, after, ben, src, narr = r
        out.append((when, typ, ref, amount(debit), amount(credit), amount(before), amount(after), ben, src, narr))
    return out


class K91Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = HAND.read_text(encoding="utf-8")
        cls.add = ADDENDUM.read_text(encoding="utf-8")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dirs = {}
        for v in ("base", "V13", "V14b"):
            K.write(Path(cls.tmp.name) / v, v)
            cls.dirs[v] = Path(cls.tmp.name) / v

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_hand_files_pinned(self):
        self.assertEqual(hashlib.sha256(HAND.read_bytes()).hexdigest(), HAND_SHA256)
        self.assertEqual(hashlib.sha256(ADDENDUM.read_bytes()).hexdigest(), ADDENDUM_SHA256)

    def check_moniepoint(self, path, block, base=None):
        header, df = moniepoint.parse_file(path)
        want = summary(block, base)
        for key, value in want.items():
            self.assertEqual(header[key], value, (path.name, key))
        got = [(r.trans_date.strftime("%Y-%m-%d %H:%M:%S"), r.transaction_type, r.reference, round(r.debit, 2),
                round(r.credit, 2), round(r.balance_before, 2), round(r.balance, 2), r.beneficiary, r.source,
                r.remarks) for r in df.itertuples()]
        rows = moniepoint_rows(block)
        self.assertEqual(sorted(got), sorted(rows), path.name)
        sheet = moniepoint._rows(path)
        hdr = moniepoint._header_row(sheet)
        refs = [r[6] for r in sheet[hdr + 1:] if r and r[0] not in (None, "")]
        self.assertEqual(refs, [r[2] for r in rows], f"{path.name}: file order")
        self.assertTrue(all(r[3] == "COMPLETED" for r in sheet[hdr + 1:] if r and r[0] not in (None, "")))
        self.assertEqual(header["chain_broken_flags"], [])
        return want

    def test_moniepoint_files(self):
        raw = self.dirs["base"] / "raw" / "moniepoint"
        jan = self.check_moniepoint(raw / "K91-BK1-2024-01.xlsx", section(self.text, "3.1"))
        self.check_moniepoint(raw / "K91-BK1-2024-02.xlsx", section(self.text, "3.2"), jan)
        self.check_moniepoint(raw / "K91-BK2-2024-01.xlsx", section(self.text, "3.3"))
        self.assertEqual(sorted(p.name for p in raw.iterdir()),
                         ["K91-BK1-2024-01.xlsx", "K91-BK1-2024-02.xlsx", "K91-BK2-2024-01.xlsx"])

    def test_stanbic_file(self):
        path = self.dirs["base"] / "raw" / "stanbic" / "K91-BK3-2024-02.xlsx"
        block = section(self.text, "3.4")
        cell = re.search(r"Row 1, one cell: `([^`]+)`", block).group(1)
        import openpyxl
        self.assertEqual(openpyxl.load_workbook(path).active.cell(1, 1).value, cell)
        header, df = stanbic.parse_file(path)
        self.assertEqual((header["account_no"], header["opening_balance"], header["closing_balance"]),
                         ("SYNTH-ST-0003", 0.0, 7450.0))
        want = [(d, desc, amount(debit), amount(credit), amount(bal)) for _, d, _, desc, debit, credit, bal
                in table(block)]
        got = [(r.trans_date.strftime("%Y-%m-%d"), r.remarks, r.debit, r.credit, r.balance) for r in df.itertuples()]
        self.assertEqual(got, want)

    def test_client_file(self):
        client = (self.dirs["base"] / "K91-client.local.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```json\n(.*?)\n```", client, re.S)
        hand_register = json.loads(re.findall(r"```json\n(.*?)\n```", section(self.text, "2."), re.S)[0])
        self.assertEqual(json.loads(blocks[0]), hand_register)
        prof = json.loads(blocks[1])
        self.assertEqual(prof["entity"]["value"], "partnership")
        self.assertEqual(prof["commencement_date"]["value"], "2024-01-01")
        self.assertEqual([(p["start"], p["end"]) for p in prof["periods"]], [("2024-01-01", "2024-12-31")])
        self.assertEqual([(a["code"], a["ledger"], a["name"], a["opened"], a["opening_balance"])
                          for a in prof["accounts"]],
                         [("BK1", "1010", "Moniepoint main (synthetic)", "2024-01-01", 0),
                          ("BK2", "1020", "Moniepoint wallet (synthetic)", "2024-01-01", 0),
                          ("BK3", "1030", "Stanbic current (synthetic)", "2024-01-01", 0)])
        self.assertEqual([(p["code"], p["share"], p["from"], p["to"]) for p in prof["partners"]],
                         [("P1", "1/2", "2024-01-01", None), ("P2", "1/2", "2024-01-01", None)])
        self.assertEqual([(c["code"], c["role"], c.get("drawings_partner")) for c in prof["counterparties"]],
                         [("CUS1", "customer", None), ("SUP1", "supplier", None), ("FAM1", "family", "P1")])
        self.assertEqual((prof["loans"], prof["assets"], prof["adjustments"]), ([], [], []))

        def items(obj):
            if isinstance(obj, dict):
                yield obj
                for v in obj.values():
                    yield from items(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from items(v)
        for key in ("entity", "year_end", "commencement_date"):
            self.assertEqual((prof[key]["supplied_by"], prof[key]["date"]), ("synthetic", "2026-12-01"))
        for key in ("periods", "accounts", "partners", "counterparties"):
            for it in prof[key]:
                self.assertEqual((it["supplied_by"], it["date"]), ("synthetic", "2026-12-01"))

    def test_v13_march_file(self):
        raw = self.dirs["V13"] / "raw" / "moniepoint"
        self.assertEqual(sorted(p.name for p in raw.iterdir()),
                         ["K91-BK1-2024-01.xlsx", "K91-BK1-2024-03.xlsx", "K91-BK2-2024-01.xlsx"])
        jan = summary(section(self.text, "3.1"))
        self.check_moniepoint(raw / "K91-BK1-2024-03.xlsx", section(self.add, "A6"), jan)

    def test_addendum_2_files(self):
        self.assertEqual(hashlib.sha256(ADDENDUM_2.read_bytes()).hexdigest(), ADDENDUM_2_SHA256)
        add2 = ADDENDUM_2.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            for v in ("V15", "V16", "V17", "V18", "V19a", "V19b", "V19c", "V19d"):
                K.write(Path(tmp) / v, v)
            t = Path(tmp)
            header, df = moniepoint.parse_file(t / "V15" / "raw" / "moniepoint" / "K91-BK4-2024.xlsx")
            self.assertTrue(df.empty)
            self.assertEqual({k: header[k] for k in ("account_no", "currency", "date_range", "opening_balance",
                                                     "closing_balance", "total_debit_stated", "total_credit_stated")},
                             {"account_no": "SYNTH-MP-0004", "currency": "NGN", "date_range": "01/01/2024 - 31/12/2024",
                              "opening_balance": 0.0, "closing_balance": 0.0, "total_debit_stated": 0.0,
                              "total_credit_stated": 0.0})
            self.assertIn('{"number": "SYNTH-MP-0004", "name_fragment": "HERON SPARE", "code": "BK4"}', add2)
            self.assertEqual(sorted(p.name for p in (t / "V16" / "raw" / "moniepoint").iterdir()),
                             ["K91-BK1-2024-02.xlsx", "K91-BK1-x-2024-01.xlsx", "K91-BK2-2024-01.xlsx"])
            header, df = moniepoint.parse_file(t / "V17" / "raw" / "moniepoint" / "K91-BK1-2024-02.xlsx")
            r10b = moniepoint_rows(section(add2, "B6"))[0]
            got = [(r.trans_date.strftime("%Y-%m-%d %H:%M:%S"), r.transaction_type, r.reference, round(r.debit, 2),
                    round(r.credit, 2), round(r.balance_before, 2), round(r.balance, 2), r.beneficiary, r.source,
                    r.remarks) for r in df.itertuples()]
            self.assertIn(r10b, got)
            self.assertEqual(got[-1][5:7], (88989.25, 88939.25))
            self.assertEqual((header["total_debit_stated"], header["closing_balance"]), (31050.0, 88939.25))
            header, df = stanbic.parse_file(t / "V17" / "raw" / "stanbic" / "K91-BK3-2024-02.xlsx")
            self.assertEqual([(r.trans_date.strftime("%Y-%m-%d"), r.credit, r.balance) for r in df.itertuples()][1:],
                             [("2024-02-25", 1000.0, 8500.0), ("2024-02-29", 0.0, 8450.0)])
            self.assertEqual(header["closing_balance"], 8450.0)
            sheet = moniepoint._rows(t / "V18" / "raw" / "moniepoint" / "K91-BK2-2024-01.xlsx")
            self.assertEqual(sheet[9][9], "inf")
            self.assertEqual(sorted(p.name for p in (t / "V19a" / "raw").iterdir()),
                             ["K91-BK1-2024-02.xlsx", "moniepoint", "stanbic"])
            self.assertTrue((t / "V19b" / "raw" / "moniepoint" / "old" / "K91-BK1-2024-02.xlsx").is_file())
            self.assertEqual(sorted(p.name for p in (t / "V19c" / "raw" / "moniepoint").iterdir())[:2],
                             ["K91-BK1-2024-01.xlsx", "K91-BK1-2024-02.xlsx"])
            self.assertTrue((t / "V19c" / "raw" / "moniepoint" / "extra.csv").is_file())
            self.assertTrue((t / "V19c" / "raw" / "moniepoint" / "K91-old.xls").is_file())
            self.assertEqual(sorted(p.name for p in (t / "V19d" / "raw").iterdir()),
                             [".DS_Store", ".cache", "desktop.ini", "moniepoint", "stanbic"])

    def test_v14b_february_file(self):
        header, df = moniepoint.parse_file(self.dirs["V14b"] / "raw" / "moniepoint" / "K91-BK1-2024-02.xlsx")
        self.assertEqual((header["total_debit_stated"], header["closing_balance"]), (30100.0, 89889.25))
        got = [(r.trans_date.strftime("%Y-%m-%d %H:%M:%S"), r.reference, r.debit, r.credit, r.balance_before,
                r.balance) for r in df.itertuples()]
        self.assertEqual(got, [
            ("2024-02-02 10:00:00", "HW-0006", 0.0, 15000.0, 64989.25, 79989.25),
            ("2024-02-09 12:00:00", "HW-0007", 10000.0, 0.0, 79989.25, 69989.25),
            ("2024-02-14 08:00:00", "HW-0012", 50.0, 0.0, 69989.25, 69939.25),
            ("2024-02-14 09:00:00", "HW-0008", 0.0, 40000.0, 69939.25, 109939.25),
            ("2024-02-20 15:00:00", "HW-0009", 20000.0, 0.0, 109939.25, 89939.25),
            ("2024-02-29 23:00:00", "HW-0010", 50.0, 0.0, 89939.25, 89889.25)])
        prof = json.loads(re.findall(r"```json\n(.*?)\n```",
                                     (self.dirs["V14b"] / "K91-client.local.md").read_text(encoding="utf-8"),
                                     re.S)[1])
        hand_adj = json.loads(re.search(r"```json\n(\{\"row_id\".*?)\n```", section(self.add, "A7"), re.S).group(1))
        self.assertEqual(prof["adjustments"], [hand_adj])


if __name__ == "__main__":
    unittest.main()
