"""B9 tests: books_input.py (the E7 bridge) on the invented K91 fixture.

Expected values come from bridge-expected.md (sections 1.6, 5, 6) and its addendum (A2, A3, A5, A6, A7), sha256
pinned in test_k91_fixture.py and here. Other cases test the stop rules of 1.6 and the coverage rules of A4 on
small changes to the fixture. The bridge runs in this process through its main(); books.py and
statement_of_accounts.py run as the plugin's own scripts. Invented data only; writes only to temporary folders.

    python -B test_books_input.py
    BRIDGE_DIR=<folder with books_input.py> CATEGORIZE_DIR=<folder with categorize.py> python -B test_books_input.py
"""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
SCRIPTS = PLUGIN / "scripts"
DEFAULT = HERE if (HERE / "books_input.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BRIDGE_DIR", DEFAULT)).resolve()
CAT_DIR = Path(os.environ.get("CATEGORIZE_DIR", HERE if (HERE / "categorize.py").is_file() else SCRIPTS)).resolve()
HAND_DIR = PLUGIN / "evals" / "books" / "hand"
HAND_DIR = HAND_DIR if (HAND_DIR / "bridge-expected.md").is_file() else HERE
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(CAT_DIR))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(TARGET))

import books_input as B  # noqa: E402
import k91_fixture as K  # noqa: E402
from books import REASONS as BOOKS_REASONS, STATUS_LINE  # noqa: E402

HAND = (HAND_DIR / "bridge-expected.md").read_text(encoding="utf-8")
ADD = (HAND_DIR / "bridge-expected-addendum.md").read_text(encoding="utf-8")
assert hashlib.sha256(HAND.encode("utf-8")).hexdigest() == \
    "56924e2f61e4566e71e199ecb1b44b9668f46e57a60ce24aba83a23cf7cc8aa0", "bridge-expected.md changed"
assert hashlib.sha256(ADD.encode("utf-8")).hexdigest() == \
    "c7297f450dc3a016afe124c60c2dd1f4e1a5d82be67706cec6cc3b024d4f5c3c", "bridge-expected-addendum.md changed"
ADD2 = (HAND_DIR / "bridge-expected-addendum-2.md").read_text(encoding="utf-8")
assert hashlib.sha256(ADD2.encode("utf-8")).hexdigest() == \
    "cf59395cf459372bf7b3afd5de767db4f7beaa74190a7ce74e21ce912d2867f6", "bridge-expected-addendum-2.md changed"
CODE, NAME = "K91", "Heron Weaves (synthetic)"


def cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def section(text, start):
    return re.search(rf"^#{{2,3}} {re.escape(start)}.*?$(.*?)(?=^#{{2,3}} |\Z)", text, flags=re.M | re.S).group(1)


def table(block):
    rows = [cells(l) for l in block.split("\n") if l.startswith("| ")]
    return [r for r in rows[1:] if not set("".join(r)) <= set("-")]


def fenced(block, n=0):
    """The n-th fenced block with no language tag (blocks paired fence to fence)."""
    return [body for lang, body in re.findall(r"```(\w*)\n(.*?)\n```", block, re.S) if not lang][n]


ADD4 = (HAND_DIR / "bridge-expected-addendum-4.md").read_text(encoding="utf-8")
assert hashlib.sha256(ADD4.encode("utf-8")).hexdigest() == \
    "fb37dc76b98549e52218f15e91f1a293251978cf941d8e6c400a35ddf7ad40e0", "bridge-expected-addendum-4.md changed"
OLD_FIRST, NEW_FIRST = fenced(section(ADD4, "D2"), 0), fenced(section(ADD4, "D2"), 1)


def d4(text):
    """Addendum 4 D3: an expected stdout with its first line replaced by the new one."""
    assert text.startswith(OLD_FIRST + "\n"), text[:120]
    return NEW_FIRST + text[len(OLD_FIRST):]


def run_bridge(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = B.main(argv)
    return code, out.getvalue(), err.getvalue()


def args(d, out=None):
    return ["--client", str(d / "K91-client.local.md"), "--raw", str(d / "raw"), "--code", CODE, "--name", NAME,
            "--out", str(out or d / "out.json")]


def stop_block(stdout):
    lines = stdout.split("\n")
    return {k: v for k, _, v in (l.partition(": ") for l in lines if l)}


FAKE = None


def stand_in_plugin(root):
    """A folder in the test's temporary area that stands in for the plugin folder, so that no run (and no mutant
    that drops the plugin check) can write into the real plugin."""
    fake = root / "stand-in-plugin"
    (fake / "evals").mkdir(parents=True, exist_ok=True)
    return fake.resolve()


IDS = dict(table(section(ADD, "A3")))
LEAKS = ["SYNTH-MP-0001", "SYNTH-MP-0002", "SYNTH-ST-0003", "CUST ONE SYNTH", "SUPPLY ONE SYNTH", "FAMILY ONE SYNTH",
         "PARTNER ONE SYNTH", "UNKNOWN SYNTH", "HERON", "synthetic)", "SMS alert", "Value added tax", "POS purchase",
         "Yarn", "Dye", "TRF FROM"]


TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    Base.root = Path(TMP.name)


def tearDownModule():
    TMP.cleanup()


class Base(unittest.TestCase):
    root = None
    runs = {}

    @classmethod
    def variant(cls, name, edit=None):
        """Writes a variant (optionally edited: edit(raw, reg, prof, extra)) and runs the bridge once."""
        key = name if edit is None else f"{name}-{edit.__name__}"
        if key not in Base.runs:
            d = cls.root / key
            if edit is None:
                K.write(d, name)
            else:
                orig = K.variant_data

                def patched(n="base"):
                    data = orig(n)
                    edit(*data)
                    return data
                with mock.patch.object(K, "variant_data", patched):
                    K.write(d, name)
            Base.runs[key] = (d,) + run_bridge(args(d))
        return Base.runs[key]


class HandBase(Base):
    def test_stdout_exact(self):
        d, code, out, err = self.variant("base")
        want = d4(fenced(section(ADD, "A5"))).replace("Wrote <out>", f"Wrote {d / 'out.json'}") + "\n"
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, want)

    def test_first_line_and_help(self):
        self.assertEqual(B.FIRST_LINE, NEW_FIRST)
        code, out, err = run_bridge(["--help"])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("(categories from the client's register and four default rules; no row edited).",
                      " ".join(out.split()))

    def test_rows_exact(self):
        d, *_ = self.variant("base")
        data = json.loads((d / "out.json").read_text(encoding="utf-8"))
        self.assertEqual(list(data), ["client_code", "client_name", "rows"])
        self.assertEqual((data["client_code"], data["client_name"]), (CODE, NAME))
        want = []
        for r in table(section(HAND, "5.")):
            row = dict(zip(B.ROW_KEYS, r))
            row["id"] = IDS[row["id"]]
            for k in ("debit", "credit", "balance"):
                row[k] = json.loads(row[k])
            for k in ("counterparty", "transfer_pair"):
                row[k] = None if row[k] == "null" else row[k]
            want.append(row)
        self.assertEqual(len(want), 15)
        self.assertEqual([list(r) for r in data["rows"]], [list(B.ROW_KEYS)] * 15)
        self.assertEqual(data["rows"], want)

    def test_json_text_form(self):
        d, *_ = self.variant("base")
        raw = (d / "out.json").read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"}\n"))
        text = raw.decode("utf-8")
        self.assertIn('"debit": 10.75,', text)
        self.assertIn('"credit": 120000,', text)
        self.assertIn('"balance": 89989.25,', text)
        self.assertTrue(text.startswith('{\n "client_code": "K91",\n "client_name": "Heron Weaves (synthetic)",\n'
                                        ' "rows": [\n  {\n   "id": "BK1-20240103-01-79e3935b",\n'))
        self.assertEqual(json.loads(text), json.loads(json.dumps(json.loads(text), ensure_ascii=False, indent=1)))
        self.assertEqual(text, json.dumps(json.loads(text), ensure_ascii=False, indent=1) + "\n")

    def test_two_runs_identical(self):
        d, *_ = self.variant("base")
        code, _, _ = run_bridge(args(d, d / "again.json"))
        self.assertEqual(code, 0)
        self.assertEqual((d / "out.json").read_bytes(), (d / "again.json").read_bytes())

    def test_hashes_from_hand_strings(self):
        for row, string, h in table(section(ADD, "A2")):
            s = string.strip("`")
            self.assertEqual(hashlib.sha256(s.encode("utf-8")).hexdigest()[:8], h, row)
            when, debit, credit, balance, ref, remarks = s.split("|")
            from decimal import Decimal
            self.assertEqual(B.row_text(when, Decimal(debit), Decimal(credit), Decimal(balance), ref, remarks), s)

    def test_no_narration_or_number_in_stdout(self):
        for name in ("base", "V1", "V6", "V9", "V13"):
            _, _, out, _ = self.variant(name)
            body = "\n".join(l for l in out.split("\n") if not l.startswith("Wrote "))
            for leak in LEAKS:
                self.assertNotIn(leak, body, (name, leak))

    def test_books_downstream(self):
        d, *_ = self.variant("base")
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(d / "out.json"), "--profile",
                            str(d / "K91-client.local.md")], capture_output=True)
        self.assertEqual(p.returncode, 0, p.stdout[:500])
        tie = json.loads(p.stdout.decode("utf-8"))["tie_out"]
        self.assertEqual(len(tie), 36)
        self.assertTrue(all(t["ledger"] == t["statement"] for t in tie))
        s = subprocess.run([sys.executable, "-B", str(SCRIPTS / "statement_of_accounts.py"), str(d / "out.json"),
                            "--profile", str(d / "K91-client.local.md"), "--period", "2024", "--out",
                            str(d / "soa")], capture_output=True)
        self.assertEqual(s.returncode, 3)
        self.assertEqual(s.stdout.decode("utf-8").split("\n")[1], "Stop: A1")

    def test_cli_subprocess(self):
        d, *_ = self.variant("base")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(CAT_DIR), str(SCRIPTS)])}
        p = subprocess.run([sys.executable, "-B", str(TARGET / "books_input.py")] + args(d, d / "cli.json"),
                           capture_output=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual((d / "cli.json").read_bytes(), (d / "out.json").read_bytes())
        self.assertNotIn(b"\r\n", p.stdout)


class HandVariants(Base):
    def test_section_6(self):
        v1_id = re.search(r"Variant V1 \(section 6\) names `([^`]+)`", ADD).group(1)
        for variant, _, exit_code, stop, ref, detail in table(section(HAND, "6.")):
            with self.subTest(variant=variant):
                if variant == "V10":
                    d, *_ = self.variant("base")
                    fake = stand_in_plugin(self.root)
                    with mock.patch.object(B, "PLUGIN_ROOT", fake):
                        code, out, err = run_bridge(args(d, fake / "evals" / "v10.json"))
                    self.assertEqual((code, out, err), (1, "", detail.strip("`") + "\n"))
                    self.assertFalse((fake / "evals" / "v10.json").exists())
                    continue
                _, code, out, err = self.variant(variant)
                self.assertEqual((code, err), (int(exit_code), ""))
                self.assertEqual(out.split("\n")[:4],
                                 [f"Stop: {stop}", f"Reason: {B.REASONS[stop]}",
                                  f"Row or input: {v1_id if variant == 'V1' else ref}", f"Detail: {detail}"])
                self.assertEqual(out.count("\n"), 4)

    def test_v13_exact(self):
        d, code, out, err = self.variant("V13")
        want = d4(fenced(section(ADD, "A6"))).replace("Wrote <out>", f"Wrote {d / 'out.json'}") + "\n"
        self.assertEqual((code, out, err), (0, want, ""))
        rows = json.loads((d / "out.json").read_text(encoding="utf-8"))["rows"]
        self.assertEqual([(r["id"], r["category"]) for r in rows if r["trans_date"].startswith("2024-03")],
                         [("BK1-20240329-01-8019a0e6", "bank_fee")])

    def test_v14(self):
        d, code, out, err = self.variant("V14a")
        base_d, _, base_out, _ = self.variant("base")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((d / "out.json").read_bytes(), (base_d / "out.json").read_bytes())
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(d / "out.json"), "--profile",
                            str(d / "K91-client.local.md")], capture_output=True)
        self.assertEqual(p.returncode, 0)
        books = json.loads(p.stdout.decode("utf-8"))
        entry = [e for per in books["periods"] for e in per["journal"] if e["rows"] == ["BK1-20240214-01-1fc182d7"]]
        self.assertEqual([[l["account"] for l in e["lines"]] for e in entry], [["1010", "4000"]])

        d, code, out, err = self.variant("V14b")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Accounts: 3. Rows: 16.\nBK1: 12 rows, 2 files", out)
        self.assertIn("Categories: bank_fee 4, customer_income 1,", out)
        rows = json.loads((d / "out.json").read_text(encoding="utf-8"))["rows"]
        a7 = section(ADD, "A7")
        want = re.findall(r"`(BK1-2024\d{4}-\d{2}-[0-9a-f]{8})`", a7.split("V14b")[1].split("```")[0])
        self.assertEqual([r["id"] for r in rows if r["id"] >= "BK1-20240214" and r["account"] == "BK1"], want)
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(d / "out.json"), "--profile",
                            str(d / "K91-client.local.md")], capture_output=True)
        lines = fenced(a7).split("\n")
        lines[2] = f"Reason: {BOOKS_REASONS['B4']}"
        self.assertEqual(lines[0], STATUS_LINE)
        self.assertEqual((p.returncode, p.stdout.decode("utf-8")), (3, "\n".join(lines) + "\n"))


# ---------- stop rules of 1.6 beyond section 6 ----------

def first_lines(out):
    b = stop_block(out)
    return b.get("Stop"), b.get("Row or input"), b.get("Detail")


class Stops(Base):
    def check(self, name, edit, want, variant="base"):
        _, code, out, err = self.variant(variant, edit)
        self.assertEqual((code, err), (3, ""), (name, out))
        self.assertEqual(first_lines(out), want, name)
        self.assertEqual(stop_block(out)["Reason"],
                         BOOKS_REASONS[want[0]] if want[0].startswith("B") else B.REASONS[want[0]])

    def test_profile_stop_passes_through(self):
        def unknown_key(raw, reg, prof, extra):
            prof["invoices"] = []
        _, code, out, _ = self.variant("base", unknown_key)
        self.assertEqual(code, 3)
        self.assertEqual(stop_block(out)["Stop"], "B1")
        self.assertEqual(stop_block(out)["Reason"], BOOKS_REASONS["B1"])

    def test_i1(self):
        def no_own(raw, reg, prof, extra):
            del reg["own_accounts"]

        def no_pattern(raw, reg, prof, extra):
            reg["transfer_pattern"] = " "

        def no_code(raw, reg, prof, extra):
            del reg["own_accounts"][1]["code"]

        def no_fragment(raw, reg, prof, extra):
            reg["own_accounts"][0]["name_fragment"] = ""

        def dup_number(raw, reg, prof, extra):
            reg["own_accounts"][2]["number"] = "SYNTH-MP-0001"

        def dup_code(raw, reg, prof, extra):
            reg["own_accounts"][2]["code"] = "BK1"

        def not_object(raw, reg, prof, extra):
            reg["own_accounts"][1] = "BK2"
        self.check("no own", no_own, ("I1", "register", "no own_accounts list"))
        self.check("no pattern", no_pattern, ("I1", "register", "no transfer_pattern"))
        self.check("no code", no_code, ("I1", "own_accounts item 2", "missing code"))
        self.check("no fragment", no_fragment, ("I1", "own_accounts item 1", "missing name_fragment"))
        self.check("dup number", dup_number, ("I1", "own_accounts item 3", "number used twice"))
        self.check("dup code", dup_code, ("I1", "own_accounts item 3", "code used twice"))
        self.check("not object", not_object, ("I1", "own_accounts item 2", "not an object"))

    def test_i1_no_register_block(self):
        d = self.root / "noreg"
        K.write(d, "base")
        c = d / "K91-client.local.md"
        c.write_text(c.read_text(encoding="utf-8").replace("## Categorise register", "## Register"),
                     encoding="utf-8")
        code, out, _ = run_bridge(args(d))
        self.assertEqual((code, first_lines(out)), (3, ("I1", "register", "no Categorise register block")))

    def test_i2_empty_folder(self):
        d = self.root / "empty"
        K.write(d, "base")
        (d / "raw" / "gtb").mkdir()
        code, out, _ = run_bridge(args(d))
        self.assertEqual((code, first_lines(out)), (3, ("I2", "raw/gtb", "no *.pdf file")))

    def test_i3(self):
        def extra_own(raw, reg, prof, extra):
            reg["own_accounts"].append({"number": "SYNTH-XX-0009", "name_fragment": "NINE", "code": "BK9"})

        def two_statements(raw, reg, prof, extra):
            raw["stanbic"]["K91-BK3-2024-03.xlsx"] = {"cell": raw["stanbic"]["K91-BK3-2024-02.xlsx"]["cell"],
                                                      "rows": list(K.BK3_FEB)}
        self.check("extra own", extra_own, ("I3", "BK9", "the own_accounts code is not a books profile account"))
        self.check("two statements", two_statements, ("I3", "BK3", "two statements map to this account"))

    def test_i4_flags(self):
        def broken(raw, reg, prof, extra):
            rows = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]["rows"]
            rows[1] = rows[1][:6] + (24000.00,) + rows[1][7:]

        def negative(raw, reg, prof, extra):
            f = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]
            r = f["rows"][1]
            f["rows"][1] = r[:4] + (-6500.00,) + r[5:]
        self.check("broken", broken, ("I4", "BK2 chain broken (1)", "no row starts at the running balance"))
        self.check("negative", negative, ("I4", "BK2 negative amount (1)", "a settlement amount is negative"))

    def test_i4_flag_order(self):
        def gap_and_status(raw, reg, prof, extra):
            raw["moniepoint"]["K91-BK1-2024-02.xlsx"]["opening"] = 64989.00
            raw["moniepoint"]["K91-BK1-2024-02.xlsx"]["status"] = {"r11": "FAILED"}

        def status_and_negative(raw, reg, prof, extra):
            f = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]
            r = f["rows"][1]
            f["rows"][1] = r[:4] + (-6500.00,) + r[5:]
            f["status"] = {"w2": "PENDING"}
        self.check("gap first", gap_and_status, ("I4", "BK1 chunk gap (1)",
                                                 "the closing balance of one file is not the opening balance of the next"))
        self.check("status before sign", status_and_negative,
                   ("I4", "BK2 status not COMPLETED (1)", "a row's status is not COMPLETED"))

    def test_i5_kobo(self):
        def half_kobo(raw, reg, prof, extra):
            f = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]
            r = f["rows"][1]
            f["rows"][1] = r[:4] + (6500.005,) + r[5:7] + (18499.995,) + r[8:]
            f.update(debit=6500.005, closing=18499.995)
        self.check("half kobo", half_kobo, ("I5", "BK2", "an amount is not a whole number of kobo"))

    def test_i5_before_i6(self):
        def usd_and_dup(raw, reg, prof, extra):
            f = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]
            f["currency"] = "USD"
            r = f["rows"][1]
            f["rows"][1] = r[:3] + ("HW-1001",) + r[4:]
        self.check("usd first", usd_and_dup, ("I5", "BK2", "currency USD, not NGN"))

    def test_i6_balance(self):
        def closing(raw, reg, prof, extra):
            raw["moniepoint"]["K91-BK2-2024-01.xlsx"]["closing"] = 18000.00
        self.check("closing", closing, ("I6", "BK2 check balance_reconciliation", "the check did not pass"))

    def test_i7_order_by_profile(self):
        def both(raw, reg, prof, extra):
            prof["accounts"][1]["opening_balance"] = 5
            prof["accounts"][2]["opening_balance"] = 7
        self.check("BK2 first", both, ("I7", "BK2: statement 0.00, profile 5.00",
                                       "the first statement's opening balance differs from the books profile"))

    def test_i8_narration(self):
        def pattern(raw, reg, prof, extra):
            reg["transfer_pattern"] = "zzz nothing"
        self.check("pattern", pattern, ("I8", "BK1-20240115-01-4b7eaaa9",
                                        "the narrations do not match transfer_pattern"))

    def test_i8_two_pairs(self):
        accounts = [("BK1", [{"id": "a1"}, {"id": "a2"}]), ("BK2", [{"id": "b1"}])]
        reg = {"own_accounts": [{"code": "BK1"}, {"code": "BK2"}], "transfer_pattern": "x"}
        frames = {"BK1": pd.DataFrame({"id": ["a1", "a2"]}), "BK2": pd.DataFrame({"id": ["b1"]})}
        calls = iter([([{"row_a": 0, "row_b": 0}, {"row_a": 1, "row_b": 0}], [])])
        with mock.patch.object(B, "frame", lambda rows: frames["BK1" if len(rows) == 2 else "BK2"]), \
                mock.patch.object(B, "find_internal_transfers", lambda *a: next(calls, ([], []))):
            with self.assertRaises(B.Stop) as cm:
                B.transfer_pairs(accounts, reg)
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.detail),
                         ("I8", "b1", "the row is in two pairs"))

    def test_i8_seen_from_one_side_only(self):
        def one_side(raw, reg, prof, extra):
            f = raw["moniepoint"]["K91-BK2-2024-01.xlsx"]
            f["rows"].append(("w3", "2024-02-05 08:30:00", "TRANSFER", "HW-1003", 18000.00, 0, 18500.00, 500.00,
                              "", "", "Transfer out (synthetic)"))
            f.update(closing=500.00, debit=24500.00, range="01/01/2024 - 29/02/2024")
            s = raw["stanbic"]["K91-BK3-2024-02.xlsx"]
            s["rows"] = [("s0", "2024-02-05", "Own transfer from HERON WALLET (synthetic)", None, 18000.00, 18000.00),
                         ("s1", "2024-02-12", "TRF FROM CUST ONE SYNTH", None, 7500.00, 25500.00),
                         ("s2", "2024-02-29", "SMS alert charge", 50.00, None, 25450.00)]
            s["cell"] = s["cell"].replace("7,450.00", "25,450.00")
        h = hashlib.sha256("2024-02-05 00:00:00|0.00|18000.00|18000.00||Own transfer from HERON WALLET (synthetic)"
                           .encode("utf-8")).hexdigest()[:8]
        self.check("one side", one_side, ("I8", f"BK3-20240205-01-{h}",
                                          "no counterpart with the same date-time and amount"))

    def test_i1_empty_own_accounts(self):
        def empty(raw, reg, prof, extra):
            reg["own_accounts"] = []
        self.check("empty", empty, ("I1", "register", "no own_accounts list"))

    def test_i5_date_does_not_read(self):
        s = {"header": {"currency": "NGN"}, "bank": "gtb", "files": [],
             "df": pd.DataFrame({"trans_date": [pd.NaT], "debit": [1.0], "credit": [0.0], "balance": [1.0]})}
        with self.assertRaises(B.Stop) as cm:
            B.check_statement("BK4", s, 0)
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.detail),
                         ("I5", "BK4", "a date-time does not read"))

    def test_chain_ties_counted(self):
        d, *_ = self.variant("base")
        s = next(x for x in B.load_folder(d / "raw" / "moniepoint") if x["header"]["account_no"] == "SYNTH-MP-0002")
        s["header"]["chain_ambiguous_flags"] = [{"balance": 1}, {"balance": 2}]
        checks, ties = B.check_statement("BK2", s, 0)
        self.assertEqual((len(checks), ties), (7, 2))

    def test_profile_order_not_folder_order(self):
        def reorder(raw, reg, prof, extra):
            prof["accounts"] = prof["accounts"][2:] + prof["accounts"][:2]
        d, code, out, _ = self.variant("base", reorder)
        self.assertEqual(code, 0)
        rows = json.loads((d / "out.json").read_text(encoding="utf-8"))["rows"]
        self.assertEqual([r["account"] for r in rows][:3], ["BK3", "BK3", "BK1"])
        self.assertEqual(out.split("\n")[2:5], ["BK3: 2 rows, 1 file, checks passed 6 of 6, chain ties 0",
                                                "BK1: 11 rows, 2 files, checks passed 7 of 7, chain ties 0",
                                                "BK2: 2 rows, 1 file, checks passed 7 of 7, chain ties 0"])

    def test_i8_pair_found_twice_counts_once(self):
        _, _, out, _ = self.variant("base")
        self.assertIn("Own-account transfer pairs: 1 (2 rows)", out)

    def test_i9(self):
        def field(raw, reg, prof, extra):
            reg["rules"][0]["field"] = "terminal_id"

        def side(raw, reg, prof, extra):
            reg["rules"][3]["side"] = "both"

        def unknown(raw, reg, prof, extra):
            reg["rules"][1]["assign"] = "gift"
        self.check("field", field, ("I9", "customer_CUS1", "the rule reads field 'terminal_id', which the rows do "
                                    "not have"))
        self.check("side", side, ("I9", "family_FAM1", "Rule 'family_FAM1' has side 'both'; use credit or debit"))
        self.check("unknown", unknown, ("I9", "supplier_SUP1", "Rule 'supplier_SUP1' assigns unknown category 'gift'"))


class InputErrors(Base):
    def test_errors(self):
        global FAKE
        d, *_ = self.variant("base")
        FAKE = stand_in_plugin(self.root)
        (d / "folder.json").mkdir(exist_ok=True)
        bad = d / "bad.local.md"
        bad.write_bytes(b"\xff\xfe not utf-8")
        cases = [
            (["--client", str(d / "none.md")] + args(d)[2:], "input error: --client does not exist: "
             + str(d / "none.md")),
            (args(d)[:2] + ["--raw", str(d / "none")] + args(d)[4:], "input error: --raw does not exist: "
             + str(d / "none")),
            (args(d)[:2] + ["--raw", str(d / "K91-client.local.md")] + args(d)[4:], "input error: --raw is not a folder"),
            (args(d, d / "folder.json"), "input error: --out is a folder, not a file"),
            (["--client", str(bad)] + args(d)[2:], "input error: --client is not UTF-8"),
            (args(d, FAKE / "x.json"), "input error: --out is inside the plugin folder"),
            (args(d, FAKE), "input error: --out is inside the plugin folder"),
        ]
        for argv, want in cases:
            with self.subTest(want=want), mock.patch.object(B, "PLUGIN_ROOT", FAKE):
                self.assertEqual(run_bridge(argv), (1, "", want + "\n"))
        self.assertFalse((FAKE / "x.json").exists())
        self.assertEqual(B.PLUGIN_ROOT, PLUGIN.resolve())
        code, out, err = run_bridge(args(d)[:8])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--out", err)

    def test_unreadable_file(self):
        d = self.root / "unreadable"
        K.write(d, "base")
        (d / "raw" / "moniepoint" / "K91-BK0.xlsx").write_bytes(b"not a workbook")
        code, out, err = run_bridge(args(d))
        self.assertEqual((code, out, err), (1, "", "input error: raw/moniepoint file 1 cannot be read by the "
                                                   "moniepoint profile\n"))

    def test_out_parent_made(self):
        d, *_ = self.variant("base")
        code, _, _ = run_bridge(args(d, d / "new" / "deep" / "o.json"))
        self.assertEqual(code, 0)
        self.assertTrue((d / "new" / "deep" / "o.json").is_file())


# ---------- addendum 2 (Anthony's probe findings) ----------

def a5_stdout(d, out=None):
    return d4(fenced(section(ADD, "A5"))).replace("Wrote <out>", f"Wrote {out or d / 'out.json'}") + "\n"


def block(stop, ref, detail, extra=""):
    return f"Stop: {stop}\nReason: {B.REASONS[stop]}\nRow or input: {ref}\nDetail: {detail}\n{extra}"


class Addendum2(Base):
    def test_b1_earlier_output_line(self):
        d = self.root / "s1"
        K.write(d, "base")
        self.assertEqual(run_bridge(args(d))[0], 0)
        before = (d / "out.json").read_bytes()
        _, reg, prof, _ = K.variant_data("V9")
        (d / "K91-client.local.md").write_text(K.client_text(reg, prof), encoding="utf-8", newline="\n")
        code, out, err = run_bridge(args(d))
        self.assertEqual((code, out, err), (3, fenced(section(ADD2, "B1"), 1) + "\n", ""))
        self.assertEqual((d / "out.json").read_bytes(), before)
        self.assertEqual(fenced(section(ADD2, "B1"), 0), B.EARLIER)

    def test_b2_out_cases(self):
        d = self.root / "outs"
        K.write(d, "base")
        self.assertEqual(run_bridge(args(d, d / "prev.json"))[0], 0)
        base_json = (d / "prev.json").read_text(encoding="utf-8")
        (d / "old.json").write_text('{"note": "synthetic"}', encoding="utf-8")
        (d / "other.json").write_text(base_json.replace('"client_code": "K91"', '"client_code": "K90"'),
                                      encoding="utf-8")
        (d / "bad.json").write_text("not json", encoding="utf-8")
        target = {"O1": d / "K91-client.local.md", "O2": d / "raw" / "moniepoint" / "K91-BK1-2024-01.xlsx",
                  "O3": d / "raw" / "books-input.json", "O4": d / "books-input.txt", "O5": d / "old.json",
                  "O6": d / "other.json", "O7": d / "bad.json", "O8": d / "prev.json"}
        snapshot = {p: p.read_bytes() for p in [d / "K91-client.local.md"] + list((d / "raw").rglob("*.xlsx"))
                    + [d / "old.json", d / "other.json", d / "bad.json"]}
        rows = table(section(ADD2, "B2"))
        self.assertEqual([r[0] for r in rows], list(target))
        for case, _, stderr in rows:
            with self.subTest(case=case):
                code, out, err = run_bridge(args(d, target[case]))
                if case == "O8":
                    self.assertEqual((code, out, err), (0, a5_stdout(d, target[case]), ""))
                    self.assertEqual(target[case].read_text(encoding="utf-8"), base_json)
                else:
                    self.assertEqual((code, out, err), (1, "", stderr.strip("`") + "\n"))
        for p, b in snapshot.items():
            self.assertEqual(p.read_bytes(), b, p.name)
        self.assertFalse((d / "raw" / "books-input.json").exists())
        self.assertFalse((d / "books-input.txt").exists())

    def test_b2_books_input_keys(self):
        d = self.root / "outs3"
        K.write(d, "base")
        for name, data in (("extra.json", {"client_code": "K91", "client_name": "x", "rows": [], "books_profile": {}}),
                           ("short.json", {"client_code": "K91", "rows": []}),
                           ("rowsobj.json", {"client_code": "K91", "client_name": "x", "rows": {}})):
            (d / name).write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(name=name):
                self.assertEqual(run_bridge(args(d, d / name)),
                                 (1, "", "input error: --out already exists and is not a books input for K91\n"))
        (d / "ok.json").write_text(json.dumps({"client_code": "K91", "client_name": "x", "rows": []}), encoding="utf-8")
        self.assertEqual(run_bridge(args(d, d / "ok.json"))[0], 0)

    def test_b2_case_and_order(self):
        d = self.root / "outs2"
        K.write(d, "base")
        self.assertEqual(run_bridge(args(d, d / "UPPER.JSON"))[0], 0)
        client = d / "client.json"
        client.write_text((d / "K91-client.local.md").read_text(encoding="utf-8"), encoding="utf-8")
        argv = ["--client", str(client)] + args(d, client)[2:]
        self.assertEqual(run_bridge(argv), (1, "", "input error: --out is the --client file\n"))
        argv = ["--client", str(d / "K91-client.local.md")] + args(d, Path(str(d / "K91-client.local.md").upper()))[2:]
        if os.name == "nt":
            self.assertEqual(run_bridge(argv), (1, "", "input error: --out is the --client file\n"))

    def test_b3_files_not_read(self):
        for variant, _, ref, detail in table(section(ADD2, "B3")):
            with self.subTest(variant=variant):
                d, code, out, err = self.variant(variant)
                if variant == "V19d":
                    self.assertEqual((code, out, err), (0, a5_stdout(d), ""))
                else:
                    self.assertEqual((code, out, err), (3, block("I2", ref, detail), ""))
        self.assertEqual(B.REASONS["I2"], re.search(r"I2 reason, replacing the 1.6 text: `([^`]+)`", ADD2).group(1))

    def test_b3_single_wording(self):
        def one_csv(raw, reg, prof, extra):
            raw["stanbic"]["notes.csv"] = {"text": "synthetic"}

        def two_loose(raw, reg, prof, extra):
            raw["."] = {"a.xlsx": {"text": "x"}, "b.txt": {"text": "x"}}

        def two_subs(raw, reg, prof, extra):
            raw["stanbic/a"] = {}
            raw["stanbic/b"] = {}
        for edit, ref, detail in ((one_csv, "raw/stanbic", "1 file that is not *.xlsx"),
                                  (two_loose, "raw", "2 files directly in the raw folder, not in a bank folder"),
                                  (two_subs, "raw/stanbic", "2 sub-folders inside the bank folder")):
            _, code, out, _ = self.variant("base", edit)
            self.assertEqual((code, out), (3, block("I2", ref, detail)), edit.__name__)

    def test_b4_no_rows(self):
        d, code, out, err = self.variant("V15")
        want = d4(fenced(section(ADD2, "B4"), 0)).replace("Wrote <out>", f"Wrote {d / 'out.json'}") + "\n"
        self.assertEqual((code, out, err), (0, want, ""))
        base_d, *_ = self.variant("base")
        self.assertEqual(json.loads((d / "out.json").read_text(encoding="utf-8")),
                         json.loads((base_d / "out.json").read_text(encoding="utf-8")))
        p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(d / "out.json"), "--profile",
                            str(d / "K91-client.local.md")], capture_output=True)
        self.assertEqual(p.returncode, 0)
        tie = json.loads(p.stdout.decode("utf-8"))["tie_out"]
        self.assertEqual(len(tie), 48)
        bk4 = [t for t in tie if t["account"] == "BK4"]
        self.assertEqual({(t["ledger"]["text"], t["statement"]["text"]) for t in bk4}, {("0.00", "0.00")})
        self.assertEqual(len(bk4), 12)
        r = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books_report.py"), str(d / "out.json"), "--profile",
                            str(d / "K91-client.local.md"), "--out", str(d / "report")], capture_output=True)
        self.assertEqual(r.returncode, 0)
        _, code, out, _ = self.variant("V15b")
        self.assertEqual((code, out), (3, fenced(section(ADD2, "B4"), 1) + "\n"))

    def test_b4_no_rows_each_test(self):
        def change(key, value):
            def edit(raw, reg, prof, extra):
                K_V15(raw, reg, prof)
                raw["moniepoint"]["K91-BK4-2024.xlsx"][key] = value
            edit.__name__ = f"bk4_{key}"
            return edit
        for key, value in (("debit", 5), ("credit", 5), ("opening", 5)):
            _, code, out, _ = self.variant("base", change(key, value))
            self.assertEqual(first_lines(out), ("I6", "BK4 check no_rows", B.NO_ROWS), key)

        def stanbic_empty(raw, reg, prof, extra):
            K_V15(raw, reg, prof)
            del raw["moniepoint"]["K91-BK4-2024.xlsx"]
            raw["stanbic"]["K91-BK4.xlsx"] = {"cell": "Account Number : SYNTH-MP-0004 Opening Balance : 0.00 "
                                                      "Closing Balance : 0.00", "rows": []}
        _, code, out, _ = self.variant("base", stanbic_empty)
        self.assertEqual(first_lines(out), ("I6", "BK4 check no_rows", B.NO_ROWS))

    def test_b4_profile_opening(self):
        def opening(raw, reg, prof, extra):
            K_V15(raw, reg, prof)
            prof["accounts"][3]["opening_balance"] = 250
            f = raw["moniepoint"]["K91-BK4-2024.xlsx"]
            f.update(opening=250, closing=250)
        d, code, out, _ = self.variant("base", opening)
        self.assertEqual(code, 0, out)
        self.assertIn("BK4: 0 rows, 1 file, no row checks run\n", out)

    def test_b5_register_cases(self):
        edits = {
            "G1": lambda reg: reg.update(rules={}),
            "G2": lambda reg: reg.update(category_priority="customer_CUS1"),
            "G3": lambda reg: reg["rules"].__setitem__(1, "supplier_SUP1"),
            "G4": lambda reg: reg["rules"][2].pop("name"),
            "G5": lambda reg: reg["rules"][3].update(name="customer_CUS1"),
            "G6": lambda reg: reg["rules"][0].update(pattern="CUST ONE (SYNTH"),
            "G7": lambda reg: reg["rules"][1].pop("pattern"),
            "G8": lambda reg: reg["rules"][2].pop("field"),
            "G9": lambda reg: (reg["rules"].append({"name": "extra_SUP1", "base": "no_such_rule", "assign": "purchases",
                                                    "counterparty": "SUP1"}),
                               reg["category_priority"].append("extra_SUP1")),
            "G10": lambda reg: reg["rules"][0].update(exclude="bank_fee"),
            "G11": lambda reg: reg["rules"][1].update(assign=5),
            "G12": lambda reg: reg["rules"][1].update(counterparty=["SUP1"]),
            "G13": lambda reg: reg["category_priority"].append("customer_CUS2"),
            "G14": lambda reg: reg["category_priority"].remove("drawings_P1"),
            "G15": lambda reg: reg.pop("category_priority"),
        }
        rows = table(section(ADD2, "B5"))
        self.assertEqual([r[0] for r in rows], list(edits))
        for case, _, ref, detail in rows:
            with self.subTest(case=case):
                def edit(raw, reg, prof, extra, f=edits[case]):
                    f(reg)
                edit.__name__ = case
                _, code, out, err = self.variant("base", edit)
                self.assertEqual((code, out, err), (3, block("I9", ref, detail), ""))

    def test_b5_more_register_shapes(self):
        cases = [
            (lambda reg: reg.update(category_priority=["customer_CUS1", 3]), "category_priority",
             "category_priority is not a list of rule names"),
            (lambda reg: reg["rules"][0].update(name="  "), "rule 1", "the rule has no name"),
            (lambda reg: reg["rules"][0].update(field=""), "customer_CUS1", "the rule has no field"),
            (lambda reg: reg["rules"][0].update(pattern=7), "customer_CUS1", "the rule has no pattern"),
            (lambda reg: reg["rules"][0].update(exclude=["bank_fee", 2]), "customer_CUS1",
             "exclude is not a list of rule names"),
            (lambda reg: reg["rules"][0].update(base=["x"]), "customer_CUS1", "the base '['x']' names no rule"),
            (lambda reg: (reg["rules"].append({"name": "bank_fee", "exclude": []}),), None, None),
            (lambda reg: (reg["rules"].append({"name": "extra", "base": "pos_terminal", "assign": "purchases"}),
                          reg["category_priority"].append("extra")), None, None),
        ]
        for n, (f, ref, detail) in enumerate(cases):
            def edit(raw, reg, prof, extra, f=f):
                f(reg)
            edit.__name__ = f"shape{n}"
            _, code, out, err = self.variant("base", edit)
            if ref is None:
                self.assertEqual((code, err), (0, ""), (n, out))
            else:
                self.assertEqual((code, out, err), (3, block("I9", ref, detail), ""), n)

    def test_b5_no_traceback(self):
        d, *_ = self.variant("base")
        with mock.patch.object(B, "check_account", side_effect=KeyError("debit")):
            code, out, err = run_bridge(args(d, d / "tb.json"))
        self.assertEqual((code, out, err), (1, "", "input error: the inputs could not be read (KeyError)\n"))
        self.assertFalse((d / "tb.json").exists())
        self.assertIn("input error: the inputs could not be read (<error type>)", ADD2)

    def test_b6_variants(self):
        d, code, out, err = self.variant("V16")
        self.assertEqual((code, out, err), (0, a5_stdout(d), ""))
        base_d, *_ = self.variant("base")
        self.assertEqual((d / "out.json").read_bytes(), (base_d / "out.json").read_bytes())
        _, code, out, _ = self.variant("V18")
        self.assertEqual((code, out), (3, fenced(section(ADD2, "B6"), 0) + "\n"))
        _, code, out, _ = self.variant("V17")
        self.assertEqual((code, out), (3, fenced(section(ADD2, "B6"), 1) + "\n"))
        s = re.search(r"Hash string: `([^`]+)`, h `([0-9a-f]{8})`", ADD2)
        self.assertEqual(hashlib.sha256(s.group(1).encode("utf-8")).hexdigest()[:8], s.group(2))

    def test_b6_kobo_units(self):
        from decimal import Decimal
        for value, detail in ((float("inf"), "an amount is not a finite number"),
                              (float("nan"), "an amount is not a finite number"),
                              ("-inf", "an amount is not a finite number"),
                              (1.005, "an amount is not a whole number of kobo"),
                              ("x", "an amount is not a number")):
            with self.assertRaises(B.Stop) as cm:
                B.kobo(value, "BK9")
            self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.detail), ("I5", "BK9", detail))
        self.assertEqual(B.kobo(1.5, "BK9"), Decimal("1.50"))


ADD3 = (HAND_DIR / "bridge-expected-addendum-3.md").read_text(encoding="utf-8")
assert hashlib.sha256(ADD3.encode("utf-8")).hexdigest() == \
    "b32625430c598f94ca71c8080d3885c33453b81c917e54c0632bbefbaf08ebc8", "bridge-expected-addendum-3.md changed"


class Addendum3(Base):
    """Anthony's surviving mutants W01, W04, W12, W13, W15 (bridge-expected-addendum-3.md)."""

    def test_w01_every_file(self):
        _, code, out, err = self.variant("V20")
        self.assertEqual((code, out, err), (3, fenced(section(ADD3, "W01")) + "\n", ""))

    def test_w04_infinite_total(self):
        _, code, out, err = self.variant("V21")
        self.assertEqual((code, out, err), (3, fenced(section(ADD3, "W01")) + "\n", ""))

    def test_w12_json_list(self):
        d = self.root / "w12"
        K.write(d, "base")
        (d / "list.json").write_text('["client_code", "client_name", "rows"]', encoding="utf-8")
        self.assertEqual(run_bridge(args(d, d / "list.json")), (1, "", fenced(section(ADD3, "W12")) + "\n"))
        self.assertEqual((d / "list.json").read_text(encoding="utf-8"), '["client_code", "client_name", "rows"]')

    def test_w13_books_profile_stop_with_earlier_output(self):
        d = self.root / "w13"
        K.write(d, "base")
        self.assertEqual(run_bridge(args(d))[0], 0)
        before = (d / "out.json").read_bytes()
        _, reg, prof, _ = VARIANT_DATA("base")
        prof["entity"]["value"] = "trust"
        (d / "K91-client.local.md").write_text(K.client_text(reg, prof), encoding="utf-8", newline="\n")
        want = fenced(section(ADD3, "W13")) + "\n"
        self.assertEqual(want.split("\n")[1], f"Reason: {BOOKS_REASONS['B9']}")
        self.assertEqual(run_bridge(args(d)), (3, want, ""))
        self.assertEqual((d / "out.json").read_bytes(), before)

    def test_w15_dot_name_in_bank_folder(self):
        d, code, out, err = self.variant("V22")
        self.assertTrue((d / "raw" / "moniepoint" / "._K91.xlsx").is_file())
        self.assertEqual((code, out, err), (0, a5_stdout(d), ""))
        base_d, *_ = self.variant("base")
        self.assertEqual((d / "out.json").read_bytes(), (base_d / "out.json").read_bytes())


def K_V15(raw, reg, prof):
    """The V15 changes (addendum 2 B4) applied to a base variant's data."""
    r15raw, r15, p15, _ = VARIANT_DATA("V15")
    reg["own_accounts"] = r15["own_accounts"]
    prof["accounts"] = p15["accounts"]
    raw["moniepoint"]["K91-BK4-2024.xlsx"] = r15raw["moniepoint"]["K91-BK4-2024.xlsx"]


VARIANT_DATA = K.variant_data                                # unpatched, for helpers used inside an edit


# ---------- ids and coverage units (A1, A4) ----------

class Units(unittest.TestCase):
    def test_three_digit_day(self):
        n = 100
        df = pd.DataFrame({"trans_date": pd.to_datetime(["2024-01-05 10:00:00"] * n),
                           "debit": [1.0] * n, "credit": [0.0] * n, "balance": [float(1000 - i) for i in range(n)],
                           "reference": [f"R{i}" for i in range(n)], "remarks": ["x"] * n})
        ids = [r["id"] for r in B.build_rows("BK1", df)]
        self.assertEqual([i.split("-")[2] for i in ids[:2] + ids[-1:]], ["001", "002", "100"])
        ids99 = [r["id"] for r in B.build_rows("BK1", df.iloc[:99].reset_index(drop=True))]
        self.assertEqual(ids99[-1].split("-")[2], "99")
        self.assertEqual(ids99[0].split("-")[2], "01")

    def test_id_counts_per_day_and_account(self):
        df = pd.DataFrame({"trans_date": pd.to_datetime(["2024-01-05 10:00:00", "2024-01-05 11:00:00",
                                                         "2024-01-06 09:00:00"]),
                           "debit": [1.0, 2.0, 3.0], "credit": [0.0] * 3, "balance": [9.0, 7.0, 4.0],
                           "reference": ["a", "b", "c"], "remarks": ["x", "y", float("nan")]})
        rows = B.build_rows("BK7", df)
        s = "2024-01-06 09:00:00|3.00|0.00|4.00|c|"
        self.assertEqual([r["id"] for r in rows][2], "BK7-20240106-01-" + hashlib.sha256(s.encode()).hexdigest()[:8])
        self.assertEqual([r["id"][:15] for r in rows[:2]], ["BK7-20240105-01", "BK7-20240105-02"])
        self.assertEqual(rows[2]["remarks"], "")

    def cov(self, ranges, periods, opened="2024-01-01", bank="moniepoint"):
        heads = [{"date_range_start": pd.Timestamp(a) if a else pd.NaT,
                  "date_range_end": pd.Timestamp(b) if b else pd.NaT} for a, b in ranges]
        s = {"file_headers": heads, "bank": bank,
             "df": pd.DataFrame({"trans_date": pd.to_datetime(["2024-02-03 10:00:00", "2024-05-09 11:00:00"])})}
        prof = {"accounts": [{"code": "BK1", "opened": opened}],
                "periods": [{"start": a, "end": b} for a, b in periods]}
        return B.coverage("BK1", s, prof)

    def test_coverage_opened_mid_period(self):
        line, lines = self.cov([("2024-03-01", "2024-05-31")], [("2024-01-01", "2024-12-31")], opened="2024-03-01")
        self.assertEqual(line, "BK1: statements cover 2024-03-01 to 2024-05-31 (stated range of 1 file)")
        self.assertEqual(lines, ["Not covered: BK1 2024-06-01 to 2024-12-31 (period 2024)"])

    def test_coverage_before_first_and_two_periods(self):
        line, lines = self.cov([("2024-02-01", "2024-12-31"), ("2025-03-01", "2025-12-31")],
                               [("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")])
        self.assertEqual(line, "BK1: statements cover 2024-02-01 to 2024-12-31 and 2025-03-01 to 2025-12-31 "
                               "(stated ranges of 2 files)")
        self.assertEqual(lines, ["Not covered: BK1 2024-01-01 to 2024-01-31 (period 2024)",
                                 "Not covered: BK1 2025-01-01 to 2025-02-28 (period 2025, gap between files)"])

    def test_coverage_gap_across_year_end_and_overlap(self):
        line, lines = self.cov([("2024-01-01", "2024-10-31"), ("2024-06-01", "2024-11-30"),
                                ("2025-02-01", "2025-12-31")],
                               [("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")])
        self.assertEqual(line, "BK1: statements cover 2024-01-01 to 2024-11-30 and 2025-02-01 to 2025-12-31 "
                               "(stated ranges of 3 files)")
        self.assertEqual(lines, ["Not covered: BK1 2024-12-01 to 2024-12-31 (period 2024, gap between files)",
                                 "Not covered: BK1 2025-01-01 to 2025-01-31 (period 2025, gap between files)"])

    def test_coverage_full_and_after_last(self):
        self.assertEqual(self.cov([("2024-01-01", "2024-12-31")], [("2024-01-01", "2024-12-31")])[1], [])
        self.assertEqual(self.cov([("2023-12-01", "2025-01-31")], [("2024-01-01", "2024-12-31")])[1], [])
        self.assertEqual(self.cov([("2024-01-01", "2024-06-30"), ("2024-07-01", "2024-09-30")],
                                  [("2024-01-01", "2024-12-31")]),
                         ("BK1: statements cover 2024-01-01 to 2024-09-30 (stated ranges of 2 files)",
                          ["Not covered: BK1 2024-10-01 to 2024-12-31 (period 2024)"]))

    def test_coverage_range_inside_another(self):
        self.assertEqual(self.cov([("2024-01-01", "2024-10-31"), ("2024-03-01", "2024-05-31")],
                                  [("2024-01-01", "2024-12-31")]),
                         ("BK1: statements cover 2024-01-01 to 2024-10-31 (stated ranges of 2 files)",
                          ["Not covered: BK1 2024-11-01 to 2024-12-31 (period 2024)"]))

    def test_coverage_one_day_tail(self):
        self.assertEqual(self.cov([("2024-01-01", "2024-12-30")], [("2024-01-01", "2024-12-31")])[1],
                         ["Not covered: BK1 2024-12-31 to 2024-12-31 (period 2024)"])

    def test_coverage_not_read(self):
        line, lines = self.cov([("2024-01-01", "2024-01-31"), (None, None)], [("2024-01-01", "2024-12-31")],
                               bank="gtb")
        self.assertEqual(line, "BK1: range not read (gtb gives no stated range); rows from 2024-02-03 to "
                               "2024-05-09; coverage not checked")
        self.assertEqual(lines, [])

    def test_coverage_not_read_no_rows(self):
        s = {"file_headers": [{}], "bank": "stanbic", "df": pd.DataFrame()}
        prof = {"accounts": [{"code": "BK3", "opened": "2024-01-01"}],
                "periods": [{"start": "2024-01-01", "end": "2024-12-31"}]}
        self.assertEqual(B.coverage("BK3", s, prof),
                         ("BK3: range not read (stanbic gives no stated range); no rows; coverage not checked", []))

    def test_coverage_no_key(self):
        s = {"file_headers": [{}], "bank": "stanbic",
             "df": pd.DataFrame({"trans_date": pd.to_datetime(["2024-02-03 00:00:00"])})}
        prof = {"accounts": [{"code": "BK3", "opened": "2024-01-01"}],
                "periods": [{"start": "2024-01-01", "end": "2024-12-31"}]}
        self.assertEqual(B.coverage("BK3", s, prof)[1], [])

    def test_num(self):
        from decimal import Decimal
        self.assertEqual([B.num(Decimal(x)) for x in ("0.00", "120000.00", "10.50", "10.75")],
                         ["0", "120000", "10.50", "10.75"])


if __name__ == "__main__":
    unittest.main()
