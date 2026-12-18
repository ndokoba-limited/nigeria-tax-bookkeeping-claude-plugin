"""B8 tests for the open items (Step 5.5, job B8), on invented fixtures only.

Expected values are read from, or written as, the hand files (each pinned by sha256 below):
    b8-expected.md            1 table text, 2 --out, 3 a partner not in force, 4 CO1 and CO2, 5 IO1 and IO2,
                              6 F12 for a director, 7 mutate_books.py in parts
    b8-expected-addendum.md   H1 profile text is B1, H2 remarks shown escaped, H3 F12 for a partner
    b8-expected-erratum.md    E1 signers count from 0, E2 monthly cash-flow cells are positive amounts

The base statements are the accepted hand blocks: company-expected-addendum.md G4 (K94 2026) and
individual-expected.md 23.4 with addendum P5 (K93 2025); a variant's expected file is that block with the
changes the hand file lists, each replacement checked to apply exactly once.

    python -B test_b8_open_items.py     # BOOKS_DIR=<folder> picks the scripts under test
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
from fractions import Fraction
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
SCRIPTS = PLUGIN / "scripts"
DEFAULT = HERE if (HERE / "books.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books                      # noqa: E402
import books_profile              # noqa: E402
import books_report               # noqa: E402
import statement_of_accounts as soa   # noqa: E402
from money import load_json       # noqa: E402

INPUTS = HERE / "inputs"


def hand(name):
    return next(p for p in (HERE / name, HERE / "hand" / name) if p.is_file())


B8 = hand("b8-expected.md")
ADD = hand("b8-expected-addendum.md")
ERR = hand("b8-expected-erratum.md")
PINS = {
    B8: "c400047312d895e70bf54b58c10d0e1c04aa5bb32acee64d6349af13666b820d",
    ADD: "6305212c5937e764c73fdb01ef4e0976f79c021eca05f75c6885e8547fd99202",
    ERR: "46387f6d069fe1fe444ada8d75c9ada4e763f80ed5f98b2559a924bbe2358132",
    hand("company-expected.md"): "b59e05d86292086de299abd5d0541f9f5785936dfd7097a069dcc9543a0bf75b",
    hand("company-expected-addendum.md"): "3249b028508223874c382f61f0463f2d4929490fed7e599ff78b3e96aa3a6fd6",
    hand("individual-expected.md"): "6d151d5086d1f0b8f010dddb4ae0b32e35412eb4cfd2c799c2386ac5bc9a50c2",
    hand("individual-expected-addendum.md"): "adf876071927c66996dc4a9101a77d023df90fa279a8bb049d5a784933587ff5",
    INPUTS / "K95-books-partnership.json": "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    INPUTS / "K94-books-company.json": "aba7e4dea92b2d326c4ec2b306baedc6c34c3afaa266b2d0fd6144a754ffb5c7",
    INPUTS / "K94-tax-tests-2026.json": "39fb70cd7e385d0959a72d2e13c20928c7d4ed8a520dbc3e82e446b2780b2830",
    INPUTS / "K93-books-individual.json": "a2c4423c1db2e2dd22cad60c3d986931062d0b3232e5d2b8ba30bcead458b443",
    INPUTS / "K92-run-b.json": "c48389b6157a49c909db11f32677a199e59beaf7e1981c26f47d210bdb956224",
}
K95, K94, K93, K92B = (INPUTS / f for f in ("K95-books-partnership.json", "K94-books-company.json",
                                             "K93-books-individual.json", "K92-run-b.json"))
K95_STDOUT = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
K95_REPORT_MD = "b358ec00"
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
ENV.pop("PYTHONIOENCODING", None)
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}
PLUGIN_ENV = {**ENV, "PYTHONPATH": str(SCRIPTS)}
DETAIL = "must not contain a pipe (|) or a line break"
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85" + chr(0x2028) + chr(0x2029)      # str.splitlines() (ruling 3)


def load(path):
    return load_json(Path(path).read_text(encoding="utf-8"))


def write_json(path, d):
    text = json.dumps(d, default=str, ensure_ascii=False)
    Path(path).write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def cli(script, args, env=ENV, where=None):
    return subprocess.run([sys.executable, "-B", str((where or TARGET) / script)] + [str(a) for a in args],
                          capture_output=True, env=env)


def err(p):
    return p.stderr.decode("utf-8").replace("\r\n", "\n")


def stop_text(code, ref, detail):
    return "\n".join([books.STATUS_LINE, f"Stop: {code}", f"Reason: {books.REASONS[code]}", f"Row or input: {ref}",
                      f"Detail: {detail}"]) + "\n"


def run_file(script, d, extra=(), env=ENV):
    """Write d to a temp input, run script with --out (when it takes one); returns (process, out folder files)."""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "in.json", Path(tmp) / "out"
        write_json(src, d)
        args = [src] + list(extra) + ([] if script == "books.py" else ["--out", out])
        p = cli(script, args, env)
        files = {f.name: f.read_bytes() for f in out.iterdir()} if out.is_dir() else None
    return p, files


def flags(period):
    return [f"{f['code']}: {f['text']}" for f in period["flags"]]


def lines_of(entry):
    return [(x["account"], x["dr"]["text"] if x["dr"] else None, x["cr"]["text"] if x["cr"] else None)
            for x in entry["lines"]]


def entry(result, label, name):
    period = next(p for p in result["periods"] if p["period"] == label)
    return next(e for e in period["journal"] if e["entry"] == name)


def tb_text(period, account):
    x = next(x for x in period["trial_balance"] if x["account"] == account)
    return (x["balance"]["side"], x["balance"]["text"])


def position(rep, label):
    fp = next(p for p in rep["periods"] if p["period"] == label)["financial_position"]
    return [(x["name"], x["amount"]["text"]) for x in fp["assets"] + fp["liabilities"] + fp["equity"]]


def replace_once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def md_block(path, after):
    t = path.read_text(encoding="utf-8")
    return re.search(re.escape(after) + r".*?```markdown\n(.*?)```", t, re.S).group(1)


# ---------- variants (in memory, ruling 10) ----------

def synthetic(item):
    return {**item, "supplied_by": "synthetic", "date": "2026-11-29"}


def co1():
    """b8-expected.md 4.1."""
    d = load(K94)
    p = d["books_profile"]
    p["counterparties"].append(synthetic({"code": "LND1", "role": "lender"}))
    p["opening_debts"] = [
        synthetic({"id": "OD1", "counterparty": "SUP1", "opening_basis": "confirmed", "amount": 10000}),
        synthetic({"id": "OD2", "counterparty": "LND1", "opening_basis": "estimate", "amount": None,
                   "owner_estimate": 30000, "ledger": "2111", "repayments": []})]
    return d


def co2():
    """b8-expected.md 4.2."""
    d = co1()
    d["books_profile"]["accounts"][0]["opening_balance"] = 25000
    for r in d["rows"]:
        r["balance"] = r["balance"] + 25000
    return d


def io1(opening=3000):
    """b8-expected.md 5.1 (opening 3,000) and 5.2 (opening 15,000)."""
    d = load(K93)
    p = d["books_profile"]
    p["accounts"][1]["opening_balance"] = opening
    for r in d["rows"]:
        if r["account"] == "BK2":
            r["balance"] = r["balance"] + opening
    p["counterparties"].append(synthetic({"code": "LND2", "role": "lender"}))
    p["opening_debts"] = [
        synthetic({"id": "OD1", "counterparty": "SUP1", "opening_basis": "confirmed", "amount": 12000}),
        synthetic({"id": "OD2", "counterparty": "LND2", "opening_basis": "estimate", "amount": None,
                   "owner_estimate": 5000, "ledger": "2111", "repayments": []})]
    return d


def vt():
    """b4-expected.md 5 (as test_statement_of_accounts.vt): K95 with the five VT partner entries."""
    d = load(K95)
    entries = [("P1", "1/2", "2023-05-31", "2024-12-31"), ("P2", "1/2", "2023-05-31", "2024-12-31"),
               ("P1", "1/3", "2025-01-01", None), ("P2", "1/3", "2025-01-01", None), ("P3", "1/3", "2025-01-01", None)]
    d["books_profile"]["partners"] = [{"code": c, "share": s, "from": f, "to": t, "supplied_by": "synthetic",
                                       "date": "2026-11-26"} for c, s, f, t in entries]
    return d


def tax_file(tmp):
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "tax_tests.py"), "--input",
                        str(INPUTS / "K94-tax-tests-2026.json"), "--out-dir", str(tmp)], capture_output=True,
                       env=PLUGIN_ENV)
    assert p.returncode in (0, 2), p.stderr
    return Path(tmp) / "K94-YA2026-tax-tests.json"


def statement(d, period, signers, tax=False, env=ENV):
    with tempfile.TemporaryDirectory() as tmp:
        src, att, out = Path(tmp) / "in.json", Path(tmp) / "att.json", Path(tmp) / "o"
        write_json(src, d)
        att.write_text(json.dumps({"signers": signers}, ensure_ascii=False), encoding="utf-8")
        args = [src, "--period", period, "--attestation", att, "--out", out]
        if tax:
            args += ["--tax-tests", tax_file(tmp)]
        p = cli("statement_of_accounts.py", args, env)
        md = (out / "statement-of-accounts.md").read_text(encoding="utf-8") if out.is_dir() else None
        js = json.loads((out / "statement-of-accounts.json").read_text(encoding="utf-8")) if out.is_dir() else None
    return p, md, js


COMPANY_SIGNERS = json.loads(re.findall(r"```json\n(.*?)```", hand("company-expected.md").read_text(encoding="utf-8"),
                                        re.S)[0])["signers"]
K93_SIGNERS = json.loads(re.search(r"### 23\.1 .*?```json\n(.*?)\n```",
                                   hand("individual-expected.md").read_text(encoding="utf-8"), re.S).group(1))["signers"]
K95_SIGNERS = [{"signer": c, "name": n, "supplied_by": "synthetic", "date": "2026-11-26"}
               for c, n in (("P1", "Partner One (synthetic)"), ("P2", "Partner Two (synthetic)"))]


class Pins(unittest.TestCase):
    def test_hand_and_input_files(self):
        for path, want in PINS.items():
            with self.subTest(path=path.name):
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), want)

    def test_target(self):
        print(f"books.py under test: {TARGET / 'books.py'}", file=sys.stderr)
        self.assertTrue(Path(books.__file__).resolve().parent == TARGET)


# ---------- 1. table text (b8-expected.md 1, addendum H1 and H2, erratum E1) ----------

class TableText(unittest.TestCase):
    def test_line_break_set(self):                           # ruling 3
        for ch in LINE_BREAKS:
            with self.subTest(ch=hex(ord(ch))):
                self.assertTrue(books_profile.breaks_table(f"a{ch}b"))
                self.assertEqual(len(f"a{ch}b".splitlines()), 2)
        for s in ("a\tb", "plain", "", None, 5):
            self.assertFalse(books_profile.breaks_table(s))
        self.assertTrue(books_profile.breaks_table("a|b"))

    def test_t5_top_level(self):
        for key in ("client_name", "client_code"):
            d = load(K95)
            d[key] = d[key][:3] + "|" + d[key][3:]
            p, _ = run_file("books.py", d)
            with self.subTest(key=key):
                self.assertEqual((p.returncode, p.stdout, err(p)), (1, b"", f"input error: {key} {DETAIL}\n"))

    def test_row_fields(self):                               # id, account, counterparty (1.1, H2: not remarks)
        for key, value in (("id", "K95|001"), ("account", "BK|1"), ("counterparty", "LND|1")):
            d = load(K95)
            d["rows"][0][key] = value
            p, _ = run_file("books.py", d)
            with self.subTest(key=key):
                self.assertEqual((p.returncode, err(p)), (1, f"input error: row 1 {key} {DETAIL}\n"))

    def test_t8_rename_fails_on_the_first_row(self):
        raw = K95.read_text(encoding="utf-8").replace('"FAM1"', '"FAM|1"')
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(raw, encoding="utf-8")
            p = cli("books.py", [src])
        self.assertEqual((p.returncode, err(p)), (1, f"input error: row 10 counterparty {DETAIL}\n"))

    def profile_case(self, path, change, ref, script="books.py"):
        d = load(path)
        change(d["books_profile"])
        p, files = run_file(script, d)
        self.assertEqual((p.returncode, p.stdout.decode("utf-8"), files), (3, stop_text("B1", ref, DETAIL), None))

    def test_h1_cases(self):
        def sb(p, name, n, key, value):
            p[name][n - 1][key] = value
        cases = [
            ("T6", K95, lambda p: sb(p, "partners", 1, "supplied_by", "synthetic\nx"),
             "books_profile.partners[1].supplied_by", "books.py"),
            ("T7", K95, lambda p: sb(p, "adjustments", 1, "reason", "client | confirms"),
             "books_profile.adjustments[1].reason", "books_report.py"),
            ("T9", K94, lambda p: sb(p, "directors", 1, "supplied_by", "syn|thetic"),
             "books_profile.directors[1].supplied_by", "books.py"),
            ("T10", K93, lambda p: sb(p, "partnership_shares", 2, "source", "B4 report\nof PTN1"),
             "books_profile.partnership_shares[2].source", "books.py"),
            ("T11", K92B, lambda p: sb(p, "opening_debts", 1, "id", "OD|1"),
             "books_profile.opening_debts[1].id", "books.py"),
        ]
        for name, path, change, ref, script in cases:
            with self.subTest(case=name):
                self.profile_case(path, change, ref, script)

    def test_t8b_code_no_row_names(self):
        raw = K94.read_text(encoding="utf-8").replace('"SH1"', '"SH|1"')
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(raw, encoding="utf-8")
            p = cli("books.py", [src])
        self.assertEqual((p.returncode, p.stdout.decode()), (3, stop_text("B1", "books_profile.counterparties[4].code",
                                                                           DETAIL)))

    def test_every_profile_field(self):                      # addendum H1.3, each field on the fixture that has it
        fields = [("accounts", "code", K95), ("accounts", "name", K95), ("counterparties", "code", K95),
                  ("partners", "code", K95), ("partners", "supplied_by", K95), ("directors", "code", K94),
                  ("directors", "supplied_by", K94), ("loans", "id", K95), ("loans", "supplied_by", K95),
                  ("assets", "id", K95), ("assets", "description", K95), ("assets", "supplied_by", K95),
                  ("adjustments", "reason", K95), ("adjustments", "supplied_by", K95), ("opening_debts", "id", K92B),
                  ("opening_debts", "supplied_by", K92B), ("partnership_shares", "id", K93),
                  ("partnership_shares", "partner", K93), ("partnership_shares", "source", K93),
                  ("partnership_shares", "supplied_by", K93)]
        for name, key, path in fields:
            prof = load(path)["books_profile"]
            prof[name][0][key] = prof[name][0][key] + "|x"
            with self.subTest(field=f"{name}.{key}"), self.assertRaises(books.BooksStop) as cm:
                books_profile.check_profile(prof)
            self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason),
                             ("B1", f"books_profile.{name}[1].{key}", DETAIL))
        prof = load(K95)["books_profile"]
        for name in ("entity", "year_end", "commencement_date"):
            prof[name]["supplied_by"] = "a|b"                # not printed: left free
        prof["periods"][0]["supplied_by"] = "a|b"
        prof["counterparties"][0]["supplied_by"] = "a\nb"
        prof["accounts"][0]["supplied_by"] = "a|b"
        books_profile.check_profile(prof)

    def test_t15_t16_t18_order(self):
        d = load(K95)
        d["books_profile"]["partners"][0]["supplied_by"] = "a|b"
        d["books_profile"]["entity"]["value"] = "trust"
        p, _ = run_file("books.py", d)
        self.assertEqual(p.returncode, 3)
        self.assertIn(b"Stop: B9\n", p.stdout)
        d = load(K95)
        d["books_profile"]["partners"][0]["supplied_by"] = "a|b"
        d["books_profile"]["year_end"]["value"] = "12-30"
        p, _ = run_file("books.py", d)
        self.assertEqual(p.stdout.decode(), stop_text("B1", "books_profile.partners[1].supplied_by", DETAIL))
        d = load(K95)
        d["books_profile"]["partners"][0]["supplied_by"] = "a|b"
        d["rows"][0]["reference"] = 5
        p, _ = run_file("books.py", d)
        self.assertEqual((p.returncode, err(p)), (1, "input error: row 1 reference must be text\n"))

    def test_t17_profile_file(self):
        d = load(K95)
        prof = d.pop("books_profile")
        prof["partners"][0]["supplied_by"] = "synthetic\nx"
        with tempfile.TemporaryDirectory() as tmp:
            src, cl = Path(tmp) / "in.json", Path(tmp) / "K95.local.md"
            write_json(src, d)
            text = json.dumps(prof, default=str, ensure_ascii=False)
            text = re.sub(r'"(-?\d+\.\d+)"', r"\1", text)
            cl.write_text(f"# K95\n\n## Books profile\n\n```json\n{text}\n```\n", encoding="utf-8")
            p = cli("books.py", [src, "--profile", cl])
        self.assertEqual((p.returncode, p.stdout.decode()), (3, stop_text("B1", "books_profile.partners[1].supplied_by",
                                                                           DETAIL)))

    def test_t12_attestation_name(self):                     # erratum E1: signers[0]
        signers = copy.deepcopy(K95_SIGNERS)
        signers[0]["name"] = "Partner | One"
        p, md, _ = statement(load(K95), "2024", signers)
        self.assertEqual((p.returncode, p.stdout, md, err(p)),
                         (1, b"", None, f"input error: attestation: signers[0].name {DETAIL}\n"))

    def test_t13_reference_not_printed(self):
        d = load(K95)
        row(d, "K95-106")["reference"] = "K95|REF-106"
        p, _ = run_file("books.py", d)
        self.assertEqual((p.returncode, hashlib.sha256(p.stdout).hexdigest()), (0, K95_STDOUT))
        q, files = run_file("books_report.py", d)
        base, bfiles = run_file("books_report.py", load(K95), env=PLUGIN_ENV)
        self.assertEqual(q.returncode, 0)
        self.assertEqual(hashlib.sha256(bfiles["books-report.md"]).hexdigest()[:8], K95_REPORT_MD)
        self.assertEqual(files, bfiles)


class Remarks(unittest.TestCase):                            # addendum H2
    LINE = ("| K95-106 | 2024-03-18 | BK1 | 50,000.00 out | {} | Interest split not supplied: whole amount treated as "
            "principal of L1 (LND1) | How much of this 50,000.00 paid to LND1 was interest? |")

    @classmethod
    def setUpClass(cls):
        _, cls.base = run_file("books_report.py", load(K95), env=PLUGIN_ENV)

    def report_with(self, remarks):
        d = load(K95)
        row(d, "K95-106")["remarks"] = remarks
        p, files = run_file("books_report.py", d)
        self.assertEqual(p.returncode, 0, err(p))
        return files

    def check(self, remarks, shown):
        files = self.report_with(remarks)
        old = self.LINE.format("Loan repayment LND1 (synthetic)")
        want = replace_once(self.base["books-report.md"].decode("utf-8"), old, self.LINE.format(shown))
        self.assertEqual(files["books-report.md"].decode("utf-8"), want)
        js = json.loads(files["books-report.json"])
        item = next(x for x in js["clarifications"]["listed"] if x["row"] == "K95-106")
        self.assertEqual(item["narration"], remarks)
        base_js = json.loads(self.base["books-report.json"])
        next(x for x in base_js["clarifications"]["listed"] if x["row"] == "K95-106")["narration"] = remarks
        self.assertEqual(js, base_js)

    def test_t1_pipe(self):
        self.assertEqual(hashlib.sha256(self.base["books-report.md"]).hexdigest()[:8], K95_REPORT_MD)
        self.check("Loan repayment | LND1 (synthetic)", "Loan repayment \\| LND1 (synthetic)")
        d = load(K95)
        row(d, "K95-106")["remarks"] = "Loan repayment | LND1 (synthetic)"
        p, _ = run_file("books.py", d)
        self.assertEqual((p.returncode, hashlib.sha256(p.stdout).hexdigest()), (0, K95_STDOUT))

    def test_t3_pipe_and_line_break(self):
        self.check("Loan repayment | LND1\n(synthetic)", "Loan repayment \\| LND1 (synthetic)")

    def test_t4_crlf_and_ls(self):
        self.check("Loan repayment\r\nLND1 (synthetic)", "Loan repayment  LND1 (synthetic)")
        self.check("Loan repayment" + chr(0x2028) + "LND1 (synthetic)", "Loan repayment LND1 (synthetic)")

    def test_every_line_break_shown_as_a_space(self):
        for ch in LINE_BREAKS:
            with self.subTest(ch=hex(ord(ch))):
                self.assertEqual(books_report.narration_cell(f"a{ch}b|c"), "a b\\|c")

    def test_resolved_table_too(self):                       # the "Resolved by adjustment" table also prints it
        d = load(K95)
        row(d, "K95-107")["remarks"] = "Transfer | from\nGFT1"
        p, files = run_file("books_report.py", d)
        md = files["books-report.md"].decode("utf-8")
        self.assertIn("| K95-107 | 2024-04-02 | BK1 | 25,000.00 in | Transfer \\| from GFT1 |", md)

    def test_t2_other_scripts_unchanged(self):
        d = load(K95)
        row(d, "K95-106")["remarks"] = "Loan repayment | LND1\n(synthetic)"
        _, a = run_file("books_partners.py", d)
        _, b = run_file("books_partners.py", load(K95), env=PLUGIN_ENV)
        self.assertEqual(a, b)
        pa, ma, _ = statement(d, "2024", K95_SIGNERS)
        pb, mb, _ = statement(load(K95), "2024", K95_SIGNERS, env=PLUGIN_ENV)
        self.assertEqual((pa.returncode, ma), (0, mb))

    def test_t14_no_stop_for_remarks(self):
        d = load(K95)
        row(d, "K95-106")["remarks"] = "Loan repayment | LND1\n(synthetic)"
        d["books_profile"]["year_end"]["value"] = "12-30"
        p, _ = run_file("books.py", d)
        self.assertEqual(p.returncode, 3)
        self.assertIn(b"Stop: B6\n", p.stdout)
        self.assertIn(b"Detail: the year end is not 12-31\n", p.stdout)


# ---------- 2. --out (b8-expected.md 2) ----------

class Out(unittest.TestCase):
    SCRIPTS_WITH_OUT = (("books_report.py", []), ("books_partners.py", []),
                        ("statement_of_accounts.py", ["--period", "2024"]))

    def run_out(self, script, extra, src, out, att=None, env=ENV):
        args = [src] + extra + (["--attestation", att] if att else []) + ["--out", out]
        return cli(script, args, env)

    def test_o1_to_o3_file(self):
        for script, extra in self.SCRIPTS_WITH_OUT:
            with tempfile.TemporaryDirectory() as tmp:
                src, f, att = Path(tmp) / "in.json", Path(tmp) / "F", Path(tmp) / "att.json"
                write_json(src, load(K95))
                att.write_text(json.dumps({"signers": K95_SIGNERS}), encoding="utf-8")
                f.write_bytes(b"abc")
                p = self.run_out(script, extra, src, f, att if script.startswith("statement") else None)
                with self.subTest(script=script):
                    self.assertEqual((p.returncode, p.stdout, err(p), f.read_bytes()),
                                     (1, b"", "input error: --out is a file, not a folder\n", b"abc"))

    def test_o4_o5_before_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "F"
            f.write_bytes(b"abc")
            p = cli("books_report.py", [Path(tmp) / "missing.json", "--out", f])
            self.assertEqual((p.returncode, err(p)), (1, "input error: --out is a file, not a folder\n"))
            d = load(K95)
            d["books_profile"]["year_end"]["value"] = "12-30"
            src = Path(tmp) / "in.json"
            write_json(src, d)
            p = cli("books_report.py", [src, "--out", f])
            self.assertEqual((p.returncode, p.stdout, err(p)), (1, b"", "input error: --out is a file, not a folder\n"))

    def test_o6_cannot_be_made(self):
        for script, extra in self.SCRIPTS_WITH_OUT:
            with tempfile.TemporaryDirectory() as tmp:
                src, f, att = Path(tmp) / "in.json", Path(tmp) / "F", Path(tmp) / "att.json"
                write_json(src, load(K95))
                att.write_text(json.dumps({"signers": K95_SIGNERS}), encoding="utf-8")
                f.write_bytes(b"abc")
                value = str(f) + "/sub"
                p = self.run_out(script, extra, src, value, att if script.startswith("statement") else None)
                with self.subTest(script=script):
                    self.assertEqual((p.returncode, p.stdout, err(p)),
                                     (1, b"", f"input error: --out cannot be made a folder: {value}\n"))

    def test_o7_existing_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, d = Path(tmp) / "in.json", Path(tmp) / "D"
            write_json(src, load(K95))
            d.mkdir()
            p = cli("books_report.py", [src, "--out", d])
            self.assertEqual(p.returncode, 0, err(p))
            self.assertTrue((d / "books-report.md").is_file())

    def test_o8_cp1252(self):
        for script, extra in self.SCRIPTS_WITH_OUT:
            with tempfile.TemporaryDirectory() as tmp:
                src, f, att = Path(tmp) / "in.json", Path(tmp) / "Ọ-file", Path(tmp) / "att.json"
                write_json(src, load(K95))
                att.write_text(json.dumps({"signers": K95_SIGNERS}), encoding="utf-8")
                f.write_bytes(b"abc")
                p = self.run_out(script, extra, src, f, att if script.startswith("statement") else None, env=CP)
                with self.subTest(script=script):
                    self.assertEqual((p.returncode, p.stdout, p.stderr.replace(b"\r\n", b"\n")),
                                     (1, b"", b"input error: --out is a file, not a folder\n"))


# ---------- 3. a partner not in force (b8-expected.md 3) ----------

class NotInForce(unittest.TestCase):
    def test_r1_r3_vt_2024(self):
        p, md, js = statement(vt(), "2024", K95_SIGNERS)
        self.assertEqual(p.returncode, 0, err(p))
        self.assertNotIn("P3 current account", md)
        self.assertNotIn("| P3 |", md.split("### 5.4")[1].split("## 6.")[0])
        self.assertEqual([x["account"] for x in js["financial_position"]["equity"]], ["3150", "3210", "3220"])
        self.assertEqual([x["partner"] for x in js["notes"]["current_accounts"]], ["P1", "P2"])
        p3 = next(x for x in js["partner_shares"]["allocation"] if x["partner"] == "P3")
        self.assertEqual((p3["share"], p3["amount"]), (None, None))

    def test_statement_only(self):                           # ruling 5: books-report.md part 3 unchanged
        _, files = run_file("books_report.py", vt())
        self.assertIn("| P3 current account | 0.00 |", files["books-report.md"].decode("utf-8"))

    def test_r2_2025_keeps_p3(self):
        p, md, _ = statement(vt(), "2025", K95_SIGNERS + [{"signer": "P3", "name": "Partner Three (synthetic)",
                                                           "supplied_by": "synthetic", "date": "2026-11-26"}])
        self.assertEqual(p.returncode, 0, err(p))
        self.assertIn("| P3 current account | 8,316.67 |", md)

    def test_r4_leaver_function(self):
        d = load(K95)
        result = books.run(d)
        period = next(p for p in result["periods"] if p["period"] == "2027")
        prof = copy.deepcopy(d["books_profile"])
        prof["partners"].append({"code": "P3", "share": "1/2", "from": "2023-05-31", "to": "2026-12-31",
                                 "supplied_by": "synthetic", "date": "2026-11-30"})
        start, end = soa.books.day("2027-01-01"), soa.books.day("2027-12-31")
        self.assertEqual(soa.idle_partners(prof, period, start, end, ["P1", "P2", "P3"]), {"P3"})
        prof["partners"][-1]["to"] = None                    # in force in 2027: kept
        self.assertEqual(soa.idle_partners(prof, period, start, end, ["P1", "P2", "P3"]), set())

    def test_posted_partner_kept(self):                      # a not-in-force partner with a posting is kept
        d = load(K95)
        result = books.run(d)
        period = next(p for p in result["periods"] if p["period"] == "2024")
        prof = copy.deepcopy(d["books_profile"])
        prof["partners"].append({"code": "P3", "share": "1/2", "from": "2030-01-01", "to": None,
                                 "supplied_by": "synthetic", "date": "2026-11-30"})
        start, end = soa.books.day("2024-01-01"), soa.books.day("2024-12-31")
        period = copy.deepcopy(period)
        period["journal"][0]["lines"].append({"account": "3330", "dr": None, "cr": None})
        self.assertEqual(soa.idle_partners(prof, period, start, end, ["P1", "P2", "P3"]), set())


# ---------- 4 and 5. opening positions (b8-expected.md 4 and 5, erratum E2) ----------

class CompanyOpening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d1, cls.d2 = co1(), co2()
        cls.r1, cls.r2 = books.run(cls.d1), books.run(cls.d2)
        cls.k = books.run(load(K94))
        cls.rep1 = books_report.report(cls.d1, cls.d1["books_profile"], cls.r1)
        cls.rep2 = books_report.report(cls.d2, cls.d2["books_profile"], cls.r2)

    def test_entries(self):
        self.assertEqual(lines_of(entry(self.r1, "2025", "O25-1")),
                         [("3160", "10,000.00", None), ("2500:SUP1", None, "10,000.00")])
        self.assertEqual(lines_of(entry(self.r1, "2025", "J25-08")),
                         [("2500:SUP1", "10,000.00", None), ("5000", "15,000.00", None), ("1010", None, "25,000.00")])
        self.assertEqual(entry(self.r1, "2025", "C25-2")["amount"]["text"], "187,900.55")
        self.assertEqual(entry(self.r1, "2026", "C26-2")["amount"]["text"], "106,450.55")
        self.assertEqual(lines_of(entry(self.r2, "2025", "O25-1")),
                         [("1010", "25,000.00", None), ("2500:SUP1", None, "10,000.00"), ("3160", None, "15,000.00")])

    def test_trial_balances(self):
        for r, totals in ((self.r1, ("435,000.55", "547,900.55")), (self.r2, ("450,000.55", "562,900.55"))):
            for period, total in zip(r["periods"], totals):
                self.assertEqual((period["trial_balance_totals"]["dr"]["text"],
                                  period["trial_balance_totals"]["cr"]["text"]), (total, total))
        p25, p26 = self.r1["periods"]
        self.assertEqual(tb_text(p25, "3160"), ("Dr", "10,000.00"))
        self.assertEqual(tb_text(p25, "5000"), ("Dr", "15,000.00"))
        self.assertEqual(tb_text(p26, "3800"), ("Cr", "187,900.55"))
        for acc in ("2111", "2500", "2600"):
            self.assertEqual(tb_text(p25, acc)[1], "0.00")

    def test_flags(self):
        f4 = "F4: Adjustment applied: row K94-001, capital_investment_keyword to share_capital, supplied by synthetic on 2026-11-27"
        f7 = "F7: Supplier payment above the opening balance owed: row K94-008, 15,000.00 posted to 5000"
        f6 = "F6: Opening balance not yet attributed: deficit of 10,000.00 (the debts exceed the cash), for the accountant"
        f8 = ("F8: Opening amount is an estimate, to be confirmed with the creditor: OD2 LND1, owner's estimate "
              "30,000.00, repaid to date 0.00 (no rows)")
        f9 = "F9: Director's loan account overdrawn at the period end: D1 owes the company 12,000.00, for the accountant"
        self.assertEqual([flags(p) for p in self.r1["periods"]], [[f4, f7, f6, f8], [f6, f8, f9]])
        s6 = "F6: Opening balance not yet attributed: surplus of 15,000.00 (the cash exceeds the debts), for the accountant"
        self.assertEqual([flags(p) for p in self.r2["periods"]], [[f4, f7, s6, f8], [s6, f8, f9]])

    def test_creditors(self):
        def view(c):
            return {k: (v["text"] if isinstance(v, dict) else v) for k, v in c.items()}
        c25, c26 = (p["creditors"] for p in self.r1["periods"])
        self.assertEqual(view(c25[0]), {"id": "OD1", "counterparty": "SUP1", "basis": "confirmed", "account": "2500:SUP1",
                                        "owner_estimate": None, "opening": "10,000.00", "paid": "25,000.00",
                                        "interest": None, "interest_not_supplied": [], "principal": "10,000.00",
                                        "excess": "15,000.00", "still_owed": "0.00", "repaid_to_date": None,
                                        "estimate_still_owed": None, "rows": ["K94-008"]})
        od2 = {"id": "OD2", "counterparty": "LND1", "basis": "estimate", "account": "2600:LND1",
               "owner_estimate": "30,000.00", "opening": None, "paid": "0.00", "interest": "0.00",
               "interest_not_supplied": [], "principal": "0.00", "excess": None, "still_owed": None,
               "repaid_to_date": "0.00", "estimate_still_owed": "30,000.00", "rows": []}
        self.assertEqual(view(c25[1]), od2)
        self.assertEqual(view(c26[1]), od2)
        self.assertEqual({k: view(c26[0])[k] for k in ("opening", "paid", "principal", "excess", "still_owed", "rows")},
                         {"opening": "0.00", "paid": "0.00", "principal": "0.00", "excess": "0.00",
                          "still_owed": "0.00", "rows": []})

    def test_positions(self):
        common = [("Funds held for others", "0.00"), ("Suspense", "0.00"), ("Reversals clearing", "0.00"),
                  ("Opening creditors", "0.00"), ("Repaid, opening balance not supplied", "0.00")]
        self.assertEqual(position(self.rep1, "2025"),
                         [("Fixed assets at cost", "120,000.00"), ("BK1", "247,900.55"), ("Opening debt OD2 (LND1)", "0.00")]
                         + common + [("Director's loan account D1", "40,000.00"), ("Director's loan account D2", "0.00"),
                                     ("Share capital", "150,000.00"), ("Gifts received", "0.00"),
                                     ("Opening balance, not yet attributed", "-10,000.00"),
                                     ("Retained result", "187,900.55")])
        self.assertEqual(position(self.rep1, "2026"),
                         [("Fixed assets at cost", "120,000.00"), ("BK1", "302,351.10"), ("Owed by director D1", "12,000.00"),
                          ("Opening debt OD2 (LND1)", "0.00")]
                         + common + [("Director's loan account D2", "0.00"), ("Share capital", "150,000.00"),
                                     ("Gifts received", "0.00"), ("Opening balance, not yet attributed", "-10,000.00"),
                                     ("Retained result", "294,351.10")])
        fp = self.rep2["periods"][1]["financial_position"]
        self.assertEqual((fp["total_assets"]["text"], fp["net_assets"]["text"]), ("459,351.10", "459,351.10"))
        self.assertIn(("Opening balance, not yet attributed", "15,000.00"), position(self.rep2, "2026"))

    def test_cash_flow_and_tie_out(self):                    # erratum E2: positive "(out)" cells
        m = {x["month"]: x for x in self.rep1["periods"][0]["cash_flow"]["months"]}
        self.assertEqual((m["2025-07"]["Operating"]["text"], m["2025-07"]["Opening creditors"]["text"],
                          m["2025-07"]["Net"]["text"]), ("15,000.00", "10,000.00", "-25,000.00"))
        m2 = {x["month"]: x for x in self.rep2["periods"][0]["cash_flow"]["months"]}
        self.assertEqual(m2["2025-04"]["Opening"]["text"], "25,000.00")
        self.assertEqual(self.r1["tie_out"], self.k["tie_out"])
        for a, b in zip(self.r2["tie_out"], self.k["tie_out"]):
            self.assertEqual(Fraction(a["ledger"]["exact"]), Fraction(b["ledger"]["exact"]) + 25000)
            self.assertEqual(a["ledger"], a["statement"])

    def expected_co1(self):
        g4 = md_block(hand("company-expected-addendum.md"), "## G4.")
        old3 = ("| **Total assets** | **434,351.10** |\n| Funds held for others | 0.00 |\n| Suspense | 0.00 |\n"
                "| Reversals clearing | 0.00 |\n| Director's loan account D2 | 0.00 |\n")
        new3 = ("| **Total assets** | **434,351.10** |\n| Opening debt OD2 (LND1) | 0.00 |\n| Funds held for others | 0.00 |\n"
                "| Suspense | 0.00 |\n| Reversals clearing | 0.00 |\n| Opening creditors | 0.00 |\n"
                "| Repaid, opening balance not supplied | 0.00 |\n| Director's loan account D2 | 0.00 |\n")
        t = replace_once(g4, old3, new3)
        t = replace_once(t, "| Gifts received | 0.00 |\n| Retained result | 284,351.10 |\n",
                         "| Gifts received | 0.00 |\n| Opening balance, not yet attributed | -10,000.00 |\n"
                         "| Retained result | 294,351.10 |\n")
        t = replace_once(t, "| **Total equity** | **434,351.10** |\n\nNo loans.\n",
                         "| **Total equity** | **434,351.10** |\n\nOpening debts owed:\n\n"
                         "| Opening debt | Counterparty | Basis | At the start | Repaid in the period | Interest paid | At the end |\n"
                         "|---|---|---|---|---|---|---|\n| OD1 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |\n"
                         "| OD2 | LND1 | estimate, owner's estimate 30,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |\n")
        t = replace_once(t, "- F9: Director's",
                         "- F6: Opening balance not yet attributed: deficit of 10,000.00 (the debts exceed the cash), for "
                         "the accountant\n- F8: Opening amount is an estimate, to be confirmed with the creditor: OD2 "
                         "LND1, owner's estimate 30,000.00, repaid to date 0.00 (no rows)\n- F9: Director's")
        t = replace_once(t, "### 5.2 Loans and interest\n\nNo loans.\n",
                         "### 5.2 Loans and interest\n\n- OD1 (SUP1): no rows in the period.\n"
                         "- OD2 (LND1): no rows in the period.\n")
        t = replace_once(t, "brought forward 177,900.55, result for the period 106,450.55, carried forward 284,351.10.",
                         "brought forward 187,900.55, result for the period 106,450.55, carried forward 294,351.10.")
        t = replace_once(t, "| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |\n",
                         "| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |\n"
                         "| Opening debt OD1 | SUP1, confirmed 10,000.00 | synthetic | 2026-11-29 |\n"
                         "| Opening debt OD2 | LND1, estimate, owner's estimate 30,000.00 | synthetic | 2026-11-29 |\n")
        return t

    def test_co1_statement(self):
        p, md, js = statement(self.d1, "2026", COMPANY_SIGNERS, tax=True)
        self.assertEqual(p.returncode, 0, err(p))
        self.assertEqual(md, self.expected_co1())
        self.assertEqual(list(js).index("opening_debts"), list(js).index("loan_schedule") + 1)
        self.assertEqual(list(js["notes"]).index("opening_debts"), list(js["notes"]).index("loans") + 1)
        self.assertEqual([(x["debt"], x["counterparty"], x["basis"], x["owner_estimate"] and x["owner_estimate"]["text"],
                           x["account"], x["at_start"]["text"], x["repaid"]["text"], x["interest_paid"]["text"],
                           x["at_end"]["text"]) for x in js["opening_debts"]],
                         [("OD1", "SUP1", "confirmed", None, "2500:SUP1", "0.00", "0.00", "0.00", "0.00"),
                          ("OD2", "LND1", "estimate", "30,000.00", "2600:LND1", "0.00", "0.00", "0.00", "0.00")])
        self.assertEqual(js["notes"]["opening_debts"], [{"debt": "OD1", "counterparty": "SUP1", "rows": []},
                                                        {"debt": "OD2", "counterparty": "LND1", "rows": []}])

    def test_co2_statement(self):
        t = self.expected_co1()
        for old, new, n in (("302,351.10", "327,351.10", 3), ("434,351.10", "459,351.10", 3),
                            ("| Opening balance, not yet attributed | -10,000.00 |",
                             "| Opening balance, not yet attributed | 15,000.00 |", 1),
                            ("deficit of 10,000.00 (the debts exceed the cash)",
                             "surplus of 15,000.00 (the cash exceeds the debts)", 1),
                            ("| Cash at the start of the period | 247,900.55 |",
                             "| Cash at the start of the period | 272,900.55 |", 1)):
            self.assertEqual(t.count(old), n, old)
            t = t.replace(old, new)
        p, md, _ = statement(self.d2, "2026", COMPANY_SIGNERS, tax=True)
        self.assertEqual(p.returncode, 0, err(p))
        self.assertEqual(md, t)


class IndividualOpening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d1, cls.d2 = io1(3000), io1(15000)
        cls.r1, cls.r2 = books.run(cls.d1), books.run(cls.d2)
        cls.k = books.run(load(K93))
        cls.rep1 = books_report.report(cls.d1, cls.d1["books_profile"], cls.r1)
        cls.krep = books_report.report(load(K93), load(K93)["books_profile"], cls.k)

    def test_entries_and_totals(self):
        self.assertEqual(lines_of(entry(self.r1, "2024", "O24-1")),
                         [("1020", "3,000.00", None), ("3160", "9,000.00", None), ("2500:SUP1", None, "12,000.00")])
        self.assertEqual(lines_of(entry(self.r1, "2024", "J24-02")),
                         [("2500:SUP1", "12,000.00", None), ("5000", "8,000.00", None), ("1010", None, "20,000.00")])
        self.assertEqual(entry(self.r1, "2024", "C24-2")["amount"]["text"], "133,900.75")
        self.assertEqual(entry(self.r1, "2024", "C24-1")["amount"]["text"], "173,250.75")
        self.assertEqual(lines_of(entry(self.r2, "2024", "O24-1")),
                         [("1020", "15,000.00", None), ("2500:SUP1", None, "12,000.00"), ("3160", None, "3,000.00")])
        for r, totals in ((self.r1, ("331,250.75", "388,900.85")), (self.r2, ("334,250.75", "391,900.85"))):
            for period, total in zip(r["periods"], totals):
                self.assertEqual((period["trial_balance_totals"]["dr"]["text"],
                                  period["trial_balance_totals"]["cr"]["text"]), (total, total))
        p24, p25 = self.r1["periods"]
        self.assertEqual((tb_text(p24, "1020"), tb_text(p24, "3160"), tb_text(p25, "3200")),
                         (("Dr", "13,000.00"), ("Dr", "9,000.00"), ("Cr", "158,900.75")))

    def test_flags(self):
        k24, k25 = (flags(p) for p in self.k["periods"])
        f7 = "F7: Supplier payment above the opening balance owed: row K93-002, 8,000.00 posted to 5000"
        f6 = "F6: Opening balance not yet attributed: deficit of 9,000.00 (the debts exceed the cash), for the accountant"
        f8 = ("F8: Opening amount is an estimate, to be confirmed with the creditor: OD2 LND2, owner's estimate 5,000.00, "
              "repaid to date 0.00 (no rows)")
        i24 = [f for f in k24 if f.startswith("F10")]
        self.assertEqual(flags(self.r1["periods"][0]), [f7] + [f for f in k24 if f[:3] in ("F3:", "F5:")] + [f6, f8] + i24)
        tail = [f for f in k25 if f[:4] in ("F10:", "F11:")]
        head = [f for f in k25 if f[:3] in ("F1:", "F5:")]
        self.assertEqual(flags(self.r1["periods"][1]), head + [f6, f8] + tail)
        s6 = "F6: Opening balance not yet attributed: surplus of 3,000.00 (the cash exceeds the debts), for the accountant"
        self.assertIn(s6, flags(self.r2["periods"][0]))

    def test_positions_and_cash_flow(self):
        fp = {x[0]: x[1] for x in position(self.rep1, "2025")}
        self.assertEqual((fp["BK2"], fp["Opening debt OD2 (LND2)"], fp["Opening balance, not yet attributed"],
                          fp["Owner's capital account"]), ("30,000.00", "0.00", "-9,000.00", "223,351.40"))
        p = self.rep1["periods"][1]["financial_position"]
        self.assertEqual((p["total_assets"]["text"], p["total_liabilities"]["text"], p["net_assets"]["text"]),
                         ("290,351.40", "49,000.00", "241,351.40"))
        m = {x["month"]: x for x in self.rep1["periods"][0]["cash_flow"]["months"]}
        k = {x["month"]: x for x in self.krep["periods"][0]["cash_flow"]["months"]}
        self.assertEqual((m["2024-04"]["Opening"]["text"], m["2024-04"]["Opening creditors"]["text"]),
                         ("3,000.00", "12,000.00"))
        self.assertEqual(Fraction(k["2024-04"]["Operating"]["exact"]) - Fraction(m["2024-04"]["Operating"]["exact"]), 12000)
        for a, b in zip(self.r1["tie_out"], self.k["tie_out"]):
            extra = 3000 if a["account"] == "BK2" else 0
            self.assertEqual(Fraction(a["ledger"]["exact"]), Fraction(b["ledger"]["exact"]) + extra)
            self.assertEqual(a["ledger"], a["statement"])

    def expected_io1(self):
        a1 = hand("individual-expected-addendum.md").read_text(encoding="utf-8")
        f11 = re.search(r"```\n(- F11: [^\n]+\n)```", a1).group(1)
        base = md_block(hand("individual-expected.md"), "### 23.4 ")
        f10 = re.search(r"- F10: [^\n]+\n", base).group(0)
        t = replace_once(base, f10, f10 + f11)
        t = replace_once(t, "| BK2 | 27,000.00 |\n", "| BK2 | 30,000.00 |\n")
        t = replace_once(t, "| **Total assets** | **287,351.40** |\n| Loan L1 (LND1) | 49,000.00 |\n",
                         "| **Total assets** | **290,351.40** |\n| Loan L1 (LND1) | 49,000.00 |\n"
                         "| Opening debt OD2 (LND2) | 0.00 |\n")
        t = replace_once(t, "| Reversals clearing | 0.00 |\n| **Total liabilities**",
                         "| Reversals clearing | 0.00 |\n| Opening creditors | 0.00 |\n"
                         "| Repaid, opening balance not supplied | 0.00 |\n| **Total liabilities**")
        t = replace_once(t, "| **Net assets** | **238,351.40** |\n| Gifts received | 15,000.00 |\n",
                         "| **Net assets** | **241,351.40** |\n| Gifts received | 15,000.00 |\n"
                         "| Opening balance, not yet attributed | -9,000.00 |\n")
        t = replace_once(t, "| Owner's capital account | 211,351.40 |\n| **Total equity** | **238,351.40** |",
                         "| Owner's capital account | 223,351.40 |\n| **Total equity** | **241,351.40** |")
        t = replace_once(t, "| L1 | LND1 | 100,000.00 | 2024-05-02 | 75,000.00 | 0.00 | 26,000.00 | 0.00 | 49,000.00 |\n",
                         "| L1 | LND1 | 100,000.00 | 2024-05-02 | 75,000.00 | 0.00 | 26,000.00 | 0.00 | 49,000.00 |\n"
                         "\nOpening debts owed:\n\n"
                         "| Opening debt | Counterparty | Basis | At the start | Repaid in the period | Interest paid | At the end |\n"
                         "|---|---|---|---|---|---|---|\n| OD1 | SUP1 | confirmed | 0.00 | 0.00 | 0.00 | 0.00 |\n"
                         "| OD2 | LND2 | estimate, owner's estimate 5,000.00 | 0.00 | 0.00 | 0.00 | 0.00 |\n")
        f5 = "- F5: Gifts received of 15,000.00 are held in equity: for the accountant\n"
        t = replace_once(t, f5, f5 + "- F6: Opening balance not yet attributed: deficit of 9,000.00 (the debts exceed the "
                         "cash), for the accountant\n- F8: Opening amount is an estimate, to be confirmed with the creditor: "
                         "OD2 LND2, owner's estimate 5,000.00, repaid to date 0.00 (no rows)\n")
        t = replace_once(t, "- L1 (LND1): rows in the period K93-105\n",
                         "- L1 (LND1): rows in the period K93-105\n- OD1 (SUP1): no rows in the period.\n"
                         "- OD2 (LND2): no rows in the period.\n")
        t = replace_once(t, "| 146,900.75 | 0.00 | 104,450.65 | 40,000.00 | none | 5,000.00 (K93-153) | 211,351.40 |",
                         "| 158,900.75 | 0.00 | 104,450.65 | 40,000.00 | none | 5,000.00 (K93-153) | 223,351.40 |")
        t = replace_once(t, "| Cash at the start of the period | 228,650.50 |", "| Cash at the start of the period | 231,650.50 |")
        t = replace_once(t, "| **Cash at the end of the period** | **246,101.05** |",
                         "| **Cash at the end of the period** | **249,101.05** |")
        t = replace_once(t, "| 2025-07-01 | 2025-12-10 | 27,000.00 |", "| 2025-07-01 | 2025-12-10 | 30,000.00 |")
        t = replace_once(t, "| Loan L1 | LND1, principal 100,000.00, received on 2024-05-02 | synthetic | 2026-11-27 |\n",
                         "| Loan L1 | LND1, principal 100,000.00, received on 2024-05-02 | synthetic | 2026-11-27 |\n"
                         "| Opening debt OD1 | SUP1, confirmed 12,000.00 | synthetic | 2026-11-29 |\n"
                         "| Opening debt OD2 | LND2, estimate, owner's estimate 5,000.00 | synthetic | 2026-11-29 |\n")
        return t

    def test_io1_statement(self):
        p, md, js = statement(self.d1, "2025", K93_SIGNERS)
        self.assertEqual(p.returncode, 0, err(p))
        self.assertEqual(md, self.expected_io1())
        self.assertEqual([x["debt"] for x in js["opening_debts"]], ["OD1", "OD2"])
        self.assertEqual(js["opening_debts"][1]["account"], "2600:LND2")

    def test_io1_2024_stops_a1(self):
        p, md, _ = statement(self.d1, "2024", K93_SIGNERS)
        self.assertEqual((p.returncode, md), (3, None))
        self.assertIn(b"Stop: A1\n", p.stdout)
        self.assertIn(b"2300 rows K93-013", p.stdout)

    def test_io2_statement(self):
        t = self.expected_io1()
        for old, new in (("| BK2 | 30,000.00 |", "| BK2 | 42,000.00 |"),
                         ("| **Total assets** | **290,351.40** |", "| **Total assets** | **302,351.40** |"),
                         ("| **Net assets** | **241,351.40** |", "| **Net assets** | **253,351.40** |"),
                         ("| **Total equity** | **241,351.40** |", "| **Total equity** | **253,351.40** |"),
                         ("| Opening balance, not yet attributed | -9,000.00 |",
                          "| Opening balance, not yet attributed | 3,000.00 |"),
                         ("deficit of 9,000.00 (the debts exceed the cash)", "surplus of 3,000.00 (the cash exceeds the debts)"),
                         ("| Cash at the start of the period | 231,650.50 |", "| Cash at the start of the period | 243,650.50 |"),
                         ("| **Cash at the end of the period** | **249,101.05** |",
                          "| **Cash at the end of the period** | **261,101.05** |"),
                         ("| 2025-07-01 | 2025-12-10 | 30,000.00 |", "| 2025-07-01 | 2025-12-10 | 42,000.00 |")):
            t = replace_once(t, old, new)
        p, md, _ = statement(self.d2, "2025", K93_SIGNERS)
        self.assertEqual(p.returncode, 0, err(p))
        self.assertEqual(md, t)


# ---------- 6. F12 (b8-expected.md 6, addendum H3) ----------

class DatedRows(unittest.TestCase):
    def k94(self, **change):
        d = load(K94)
        for code, key, value in change.get("directors", []):
            next(x for x in d["books_profile"]["directors"] if x["code"] == code)[key] = value
        return books.run(d)

    def test_vd1_from(self):
        r = self.k94(directors=[("D1", "from", "2025-05-01")])
        k = books.run(load(K94))
        f12 = ("F12: Row dated outside the director's dates: row K94-003, drawings, director D1 (from 2025-05-01 to "
               "open), for the accountant")
        self.assertEqual(flags(r["periods"][0]), flags(k["periods"][0]) + [f12])
        self.assertEqual(flags(r["periods"][1]), flags(k["periods"][1]))

    def test_vd2_to(self):
        r = self.k94(directors=[("D1", "to", "2026-09-30")])
        f12 = ("F12: Row dated outside the director's dates: row K94-109, family_support, director D1 (from 2025-04-01 "
               "to 2026-09-30), for the accountant")
        self.assertEqual(flags(r["periods"][1]), [f12, "F9: Director's loan account overdrawn at the period end: D1 owes "
                                                       "the company 12,000.00, for the accountant"])

    def test_vd3_vd4_boundaries(self):
        for code, key, value in (("D1", "from", "2025-04-10"), ("D1", "to", "2026-11-20")):
            r = self.k94(directors=[(code, key, value)])
            with self.subTest(change=(key, value)):
                self.assertFalse([f for p in r["periods"] for f in flags(p) if f.startswith("F12")])

    def test_vd1_statement_record(self):
        d = load(K94)
        d["books_profile"]["directors"][0]["from"] = "2025-05-01"
        p, md, _ = statement(d, "2026", COMPANY_SIGNERS, tax=True)
        self.assertEqual(p.returncode, 0, err(p))
        g4 = md_block(hand("company-expected-addendum.md"), "## G4.")
        self.assertEqual(md, replace_once(g4, "| Director D1 | from 2025-04-01 to open |", "| Director D1 | from 2025-05-01 to open |"))

    def test_vp1_before_first(self):
        d = vt()
        d["rows"][39]["counterparty"] = "P3"
        self.assertEqual(d["rows"][39]["id"], "K95-115")
        r, v = books.run(d), books.run(vt())
        f12 = ("F12: Row dated outside the partner's dates: row K95-115, drawings, partner P3 (from 2025-01-01 to open), "
               "for the accountant")
        base = flags(v["periods"][1])
        at = max(i for i, f in enumerate(base) if f[:3] in ("F1:", "F2:", "F4:", "F7:")) + 1
        self.assertEqual(flags(r["periods"][1]), base[:at] + [f12] + base[at:])
        self.assertEqual(lines_of(entry(r, "2024", next(e["entry"] for e in r["periods"][1]["journal"]
                                                        if e["rows"] == ["K95-115"]))),
                         [("3330", "15,000.00", None), ("1010", None, "15,000.00")])
        for i in (0, 2, 3, 4):
            self.assertEqual(flags(r["periods"][i]), flags(v["periods"][i]))

    def test_vp2_after_last(self):
        d = load(K95)
        d["books_profile"]["partners"] = [
            {"code": c, "share": s, "from": f, "to": t, "supplied_by": "synthetic", "date": "2026-11-30"}
            for c, s, f, t in (("P1", "1/2", "2023-05-31", "2025-12-31"), ("P2", "1/2", "2023-05-31", "2025-12-31"),
                               ("P1", "1", "2026-01-01", None))]
        r = books.run(d)
        f12s = [(p["period"], f) for p in r["periods"] for f in flags(p) if f.startswith("F12")]
        self.assertEqual(f12s, [("2026", "F12: Row dated outside the partner's dates: row K95-304, drawings, partner P2 "
                                         "(from 2023-05-31 to 2025-12-31), for the accountant")])

    def test_vp3_k95_none(self):
        r = books.run(load(K95))
        self.assertFalse([f for p in r["periods"] for f in flags(p) if f.startswith("F12")])

    def test_vp4_days_inside(self):
        d = load(K95)
        d["books_profile"]["partners"] = [
            {"code": c, "share": s, "from": f, "to": t, "supplied_by": "synthetic", "date": "2026-11-30"}
            for c, s, f, t in (("P1", "1/2", "2023-05-31", "2025-12-31"), ("P2", "1/2", "2023-05-31", "2025-12-31"),
                               ("P1", "1", "2026-01-01", None))]
        for when in ("2023-05-31 10:00:00", "2025-12-31 10:00:00"):
            rw = {"id": "X1", "trans_date": when, "category": "drawings", "counterparty": "P2"}
            self.assertEqual(books.dated_flags([rw], [("3320", 1, 0)], d["books_profile"], False, False), [])
        rw = {"id": "X1", "trans_date": "2026-01-01 10:00:00", "category": "drawings", "counterparty": "P2"}
        self.assertEqual(len(books.dated_flags([rw], [("3320", 1, 0)], d["books_profile"], False, False)), 1)

    def test_vp5_gap_not_flagged(self):
        d = load(K95)
        d["books_profile"]["partners"] = [
            {"code": c, "share": s, "from": f, "to": t, "supplied_by": "synthetic", "date": "2026-11-30"}
            for c, s, f, t in (("P1", "1/2", "2023-05-31", "2025-12-31"), ("P2", "1/2", "2023-05-31", "2025-12-31"),
                               ("P1", "1", "2026-01-01", "2026-12-31"), ("P1", "1/2", "2027-01-01", None),
                               ("P2", "1/2", "2027-01-01", None))]
        r = books.run(d)
        self.assertFalse([f for p in r["periods"] for f in flags(p) if f.startswith("F12")])

    def test_family_row_of_a_partner_not_flagged(self):      # ruling 7: drawings rows only
        prof = load(K95)["books_profile"]
        rw = {"id": "X1", "trans_date": "2030-01-01 10:00:00", "category": "family_support", "counterparty": "FAM1"}
        self.assertEqual(books.dated_flags([rw], [("3310", 1, 0)], prof, False, False), [])

    def test_individual_and_pairs_never(self):
        prof = load(K95)["books_profile"]
        rw = {"id": "X1", "trans_date": "2030-01-01 10:00:00", "category": "drawings", "counterparty": "P1"}
        self.assertEqual(books.dated_flags([rw], [], prof, False, True), [])
        self.assertEqual(books.dated_flags([rw, rw], [], prof, False, False), [])


if __name__ == "__main__":
    unittest.main()
