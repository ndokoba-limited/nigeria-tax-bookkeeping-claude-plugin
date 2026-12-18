"""B6 tests: the company statement of accounts (statement_of_accounts.py) for K94, stops A2 and A3.

Expected values are read from the hand files (sha256 pinned in test_books_company.py and below):

    company-expected.md            sections 20 and 21 (inputs, cases T0 to T7, O1 to O8, input errors)
    company-expected-addendum.md   G2 (7.1 total income), G3 (year of assessment, Y1 to Y3), G4 (the 2026 file)
    company-expected-addendum-5.md M1 to M5 (directors in 5.4 and 7.2, last-day signers, tax-tests line
                                   checked against its own figures, Anthony's survivors, company gifts)
    company-expected-addendum-6.md N1 to N3 (director date boundaries, case VB)

Each tax-tests result is made by the plugin's own tax_tests.py from K94-tax-tests-2026.json with the case's values.

    python -B test_statement_company.py    # BOOKS_DIR=<folder> picks the scripts under test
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
SCRIPTS = PLUGIN / "scripts"
DEFAULT = HERE if (HERE / "statement_of_accounts.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
import books_report  # noqa: E402
import statement_of_accounts as soa  # noqa: E402
from money import load_json  # noqa: E402

HAND = next(p for p in (HERE / "company-expected.md", HERE / "hand" / "company-expected.md") if p.is_file())
AD1 = HAND.with_name("company-expected-addendum.md")
AD5 = HAND.with_name("company-expected-addendum-5.md")
AD6 = HAND.with_name("company-expected-addendum-6.md")
INPUTS = next(p for p in (HERE / "K94-books-company.json", HERE / "inputs" / "K94-books-company.json")
              if p.is_file()).parent
K94, TAX_IN = INPUTS / "K94-books-company.json", INPUTS / "K94-tax-tests-2026.json"
K95 = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
PINS = {
    HAND: "b59e05d86292086de299abd5d0541f9f5785936dfd7097a069dcc9543a0bf75b",
    AD1: "3249b028508223874c382f61f0463f2d4929490fed7e599ff78b3e96aa3a6fd6",
    AD5: "3cc79f858f69b6ca7158701d5eed2dc99826dea38ecff1d23c2ca62824427b15",
    AD6: "71970681aa76ccd3b755463e7a78a41d655fb16bf946ee0a26ec554d78f7932d",
    K94: "aba7e4dea92b2d326c4ec2b306baedc6c34c3afaa266b2d0fd6144a754ffb5c7",
    TAX_IN: "39fb70cd7e385d0959a72d2e13c20928c7d4ed8a520dbc3e82e446b2780b2830",
    SCRIPTS / "tax_tests.py": "415b95cc6625b87d19045a34046ddad13fdc8fdd139f5adbc528858cc79bd2eb",   # unchanged by B6
}
HT = HAND.read_text(encoding="utf-8")
A1T = AD1.read_text(encoding="utf-8")
BLOCK = re.findall(r"```markdown\n(.*?)```", A1T, re.S)[0]                 # G4
SIGNERS = json.loads(re.findall(r"```json\n(.*?)```", HT, re.S)[0])        # 20.1
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}
BOOKS_ENV = {**os.environ, "PYTHONPATH": str(SCRIPTS)}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sub(text, label):
    return re.search(rf"^#+ {re.escape(label)} .*?(?=^#+ \d|^## |\Z)", text, re.S | re.M).group(0)


def md_tables(md):
    out, cur = [], []
    for line in md.splitlines():
        if line.startswith("|") and not line.startswith("|---"):
            cur.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif not line.startswith("|---"):
            if cur:
                out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def load(path=K94):
    return load_json(Path(path).read_text(encoding="utf-8"))


def write_json(path, d):
    text = json.dumps(d, default=str, ensure_ascii=False)
    Path(path).write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def cli(args, env=ENV):
    return subprocess.run([sys.executable, "-B", str(TARGET / "statement_of_accounts.py")] + [str(a) for a in args],
                          capture_output=True, env=env)


def tax_result(tmp, values=None, ya=None, drop=None):
    """Run the plugin's tax_tests.py on K94-tax-tests-2026.json with values changed; returns the result path."""
    src = json.loads(TAX_IN.read_text(encoding="utf-8"))
    for key, v in (values or {}).items():
        src["inputs"][key]["value"] = v
    if ya is not None:
        src["year_of_assessment"] = ya
    if drop:
        del src["inputs"][drop]
    d = Path(tempfile.mkdtemp(dir=tmp))
    (d / "in.json").write_text(json.dumps(src), encoding="utf-8")
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "tax_tests.py"), "--input", str(d / "in.json"),
                        "--out-dir", str(d)], capture_output=True, env=BOOKS_ENV)
    assert p.returncode in (0, 2), p.stderr                  # tax_tests.py: 2 when a line is STOP
    return d / f"K94-YA{src['year_of_assessment']}-tax-tests.json"


def statement(tmp, d=None, period="2026", tax=None, signers=SIGNERS, extra=()):
    """Run the CLI; returns (process, md or None, out folder)."""
    t = Path(tempfile.mkdtemp(dir=tmp))
    src = t / "in.json"
    write_json(src, load() if d is None else d)
    args = [src, "--period", period, "--out", t / "out"] + list(extra)
    if signers is not None:
        (t / "att.json").write_text(json.dumps(signers, ensure_ascii=False), encoding="utf-8")
        args += ["--attestation", t / "att.json"]
    if tax is not None:
        args += ["--tax-tests", tax]
    p = cli(args)
    md = (t / "out" / "statement-of-accounts.md").read_text(encoding="utf-8") if p.returncode == 0 else None
    return p, md, t / "out"


def parse_stop(cell):
    """'A3, ref `2026: turnover`, detail `...`' -> (code, ref or None, detail or None)."""
    code = re.match(r"(A\d|B\d+)", cell.replace("Stop ", "")).group(1)
    ref = re.search(r"ref `([^`]+)`", cell)
    detail = re.search(r"detail `([^`]+)`", cell)
    return code, ref.group(1) if ref else None, detail.group(1) if detail else None


def stop_lines(p):
    out = p.stdout.decode("utf-8").split("\n")
    return {k: v for k, v in (line.split(": ", 1) for line in out[1:] if ": " in line)}


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, want in PINS.items():
            self.assertEqual(sha(path), want, path)

    def test_target(self):
        self.assertEqual(Path(soa.__file__).resolve().parent, TARGET)
        print(f"statement_of_accounts.py under test: {TARGET / 'statement_of_accounts.py'}", file=sys.stderr)


class Statement2026(unittest.TestCase):
    """Addendum G4: the done-when file, byte for byte; JSON 20.6 with G2."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.tax = tax_result(cls.tmp.name)
        cls.runs = [statement(cls.tmp.name, tax=cls.tax) for _ in range(2)]
        cls.st = soa.run(load(), "2026", SIGNERS["signers"], tax=json.loads(cls.tax.read_text(encoding="utf-8")))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_whole_file(self):
        p, md, _ = self.runs[0]
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md, BLOCK)

    def test_two_runs_and_stdout(self):
        (p, md, out), (_, md_b, out_b) = self.runs
        self.assertEqual(md, md_b)
        self.assertEqual((out / "statement-of-accounts.json").read_bytes(),
                         (out_b / "statement-of-accounts.json").read_bytes())
        summary = re.search(r"^Summary line on stdout: `([^`]+)`", A1T, re.M).group(1)
        want = "".join(x + "\n" for x in (books.STATUS_LINE, f"Wrote {out / 'statement-of-accounts.md'}",
                                          f"Wrote {out / 'statement-of-accounts.json'}", summary))
        self.assertEqual((p.stdout, p.stderr), (want.encode("utf-8"), b""))

    def test_json_keys(self):
        st = self.st
        keys = ("status_line, statement_status, client_code, client_name, entity, period, policies, "
                "financial_position, loan_schedule, income_heading, profit_and_loss, result_carried, notes, "
                "cash_flow, supporting, attestation").split(", ")
        listed = re.findall(r"`([a-z_]+)`", sub(HT, "20.6").split("**Other key lists:**")[0])
        self.assertEqual(listed[:len(keys)], keys)
        self.assertEqual(list(st), keys)
        notes = re.search(r"- `notes`: (.*)", HT).group(1)
        self.assertEqual(list(st["notes"]), [k for k in re.findall(r"`([a-z_]+)`", notes) if k != "opening_debts"])
        supp = re.search(r"- `supporting`: (.*)", HT).group(1)
        self.assertEqual(list(st["supporting"]), re.findall(r"`([a-z_]+)`", supp))
        sct = re.search(r"- `small_company_test`: (.*)", HT).group(1)
        self.assertEqual(list(st["supporting"]["small_company_test"]),
                         re.findall(r"`([a-z_]+)`", sct) + ["books_total_income"])          # G2: last key
        self.assertEqual({s["role"] for s in st["attestation"]["signers"]}, {"principal officer"})
        self.assertIs(st["attestation"]["signed"], False)
        d = load()
        result = books.run(d)
        b3 = books_report.report(d, d["books_profile"], result)["periods"][1]
        self.assertEqual((st["financial_position"], st["profit_and_loss"]), (b3["financial_position"],
                                                                             b3["profit_and_loss"]))
        self.assertEqual(st["result_carried"], b3["profit_and_loss"]["profit"])

    def test_cp1252_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            att = Path(tmp) / "att.json"
            att.write_text(json.dumps(SIGNERS), encoding="utf-8")
            out = Path(tmp) / "Ọ-out"
            p = cli([K94, "--period", "2026", "--attestation", att, "--tax-tests", self.tax, "--out", out], env=CP)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(f"Wrote {out / 'statement-of-accounts.md'}\n".encode("utf-8"), p.stdout)
            self.assertNotIn(b"\r", p.stdout)
            self.assertEqual((out / "statement-of-accounts.md").read_text(encoding="utf-8"), BLOCK)

    def test_two_signers(self):
        s = copy.deepcopy(SIGNERS)
        s["signers"].append({**s["signers"][0], "signer": "D2", "name": "Director Two (synthetic)"})
        with tempfile.TemporaryDirectory() as tmp:
            p, md, _ = statement(tmp, tax=self.tax, signers=s)
        self.assertEqual(p.returncode, 0, p.stderr)
        tail = HT.split("With two signers (D1 and D2), ")[1].split("\n\n")[0]
        wording, note = re.findall(r"`([^`]+)`", tail)
        self.assertIn(f"\n{wording}\n", md)
        self.assertIn(f"\n{note}\n", md)
        self.assertEqual([r[0] for r in md_tables(md.split("### 7.3")[1])[0][1:]], ["Director D1", "Director D2"])


class TaxCases(unittest.TestCase):
    """company-expected.md 21.1 (T0 to T7) with G5."""

    def test_t_cases(self):
        rows = md_tables(sub(HT, "21.1"))[0][1:]
        self.assertEqual([r[0] for r in rows], [f"T{n}" for n in range(8)])
        with tempfile.TemporaryDirectory() as tmp:
            for r in rows:
                values = {"gross_turnover": json.loads(r[1]), "total_fixed_assets": json.loads(r[2]),
                          "professional_services": json.loads(r[3])}
                tax = tax_result(tmp, values)
                line = next(x for x in json.loads(tax.read_text(encoding="utf-8"))["lines"]
                            if x["key"] == "small_company_2026")
                self.assertEqual(line["result"], r[4], r[0])
                p, md, out = statement(tmp, tax=tax)
                if r[5].startswith("exit 0"):
                    self.assertEqual(p.returncode, 0, (r[0], p.stderr))
                    if r[0] == "T0":
                        self.assertEqual(md, BLOCK)
                    else:
                        want = re.search(r"7\.1 (?:line )?reads `(?:\.\.\. )?([^`]+)`", r[5]).group(1)
                        line71 = next(x for x in md.splitlines() if x.startswith("- Small-company test"))
                        self.assertTrue(line71.endswith(want), (r[0], line71))
                        self.assertIn("\n- Books' cash-basis total income for the period, for comparison: "
                                      "210,000.00.\n", md)                                           # G5
                    continue
                code, ref, detail = parse_stop(r[5])
                self.assertEqual(p.returncode, 3, (r[0], p.stderr))
                lines = stop_lines(p)
                self.assertEqual(lines["Stop"], code, r[0])
                self.assertEqual(lines["Reason"], soa.A_REASONS[code])
                self.assertEqual(lines["Row or input"], ref, r[0])
                if detail:
                    self.assertEqual(lines["Detail"], detail, r[0])
                self.assertFalse(out.exists(), r[0])

    def test_a_reasons_are_books_expected(self):
        sec5 = (PLUGIN / "evals" / "books" / "hand" / "books-expected.md").read_text(encoding="utf-8")
        for code in ("A2", "A3"):
            want = re.search(rf"^\| \d+ \| {code} \| ([^|]+?) \|", sec5, re.M).group(1)
            self.assertEqual(soa.A_REASONS[code], want)


class Order(unittest.TestCase):
    """company-expected.md 21.2 (O1 to O8)."""

    def test_order(self):
        rows = {r[0]: r for r in md_tables(sub(HT, "21.2"))[0][1:]}
        with tempfile.TemporaryDirectory() as tmp:
            t0, t1 = tax_result(tmp), tax_result(tmp, {"professional_services": True})
            t2 = tax_result(tmp, {"gross_turnover": 50000000.01})
            sus = load()
            row(sus, "K94-107")["category"] = "uncategorized"
            blank = copy.deepcopy(SIGNERS)
            blank["signers"][0]["name"] = " "
            gone = load()
            for dr in gone["books_profile"]["directors"]:
                dr["to"] = "2025-12-31"
            bad = load()
            row(bad, "K94-101")["account"] = "BK9"
            cases = {"O1": (sus, t1, SIGNERS), "O2": (sus, t2, SIGNERS), "O3": (sus, t0, SIGNERS),
                     "O4": (None, t2, None), "O5": (None, t0, None), "O6": (None, t0, blank),
                     "O7": (gone, t0, SIGNERS), "O8": (bad, t1, SIGNERS)}
            for name, (d, tax, signers) in cases.items():
                p, _, out = statement(tmp, d=d, tax=tax, signers=signers)
                self.assertEqual(p.returncode, 3, (name, p.stderr))
                self.assertFalse(out.exists())
                code, ref, detail = parse_stop(rows[name][2])
                if name == "O7":                                     # addendum 5, M2 replaces the detail
                    detail = re.search(r"A4's detail is `([^`]+)`", AD5.read_text(encoding="utf-8")).group(1)
                lines = stop_lines(p)
                self.assertEqual(lines["Stop"], code, name)
                if ref:
                    self.assertEqual(lines["Row or input"], ref, name)
                if detail:
                    self.assertEqual(lines["Detail"], detail, name)
                if code == "B2":
                    src = Path(tmp) / "b2.json"
                    write_json(src, bad)
                    books_out = subprocess.run([sys.executable, "-B", str(TARGET / "books.py"), str(src)],
                                               capture_output=True, env=ENV).stdout
                    self.assertEqual(p.stdout, books_out)


class InputErrors(unittest.TestCase):
    """company-expected.md 21.3 and addendum G3 (Y1 to Y3)."""

    def err(self, p, out):
        self.assertEqual((p.returncode, p.stdout), (1, b""), p.stderr)
        self.assertFalse(out.exists())
        return p.stderr.decode("utf-8").replace("\r\n", "\n").rstrip("\n")

    def test_21_3(self):
        rows = {r[0]: r[1].strip("`") for r in md_tables(sub(HT, "21.3"))[0][1:]}
        with tempfile.TemporaryDirectory() as tmp:
            t0 = tax_result(tmp)
            res = json.loads(t0.read_text(encoding="utf-8"))

            def variant(change):
                r = copy.deepcopy(res)
                change(r)
                path = Path(tempfile.mkdtemp(dir=tmp)) / "tt.json"
                path.write_text(json.dumps(r), encoding="utf-8")
                return path
            p, _, out = statement(tmp, tax=None)
            self.assertEqual(self.err(p, out), rows["no `--tax-tests` for a company"])
            k95 = load(K95)
            p, _, out = statement(tmp, d=k95, period="2024", tax=t0)
            self.assertEqual(self.err(p, out), rows["`--tax-tests` given for K95 (a partnership)"])
            p, _, out = statement(tmp, tax=Path(tmp) / "none.json")
            self.assertTrue(self.err(p, out).startswith(re.search(r"starts (.*)", rows["the file does not exist"])
                                                        .group(1).strip("`")))
            p, _, out = statement(tmp, tax=variant(lambda r: r.pop("header")))
            self.assertEqual(self.err(p, out), rows["not an object with `header` and `lines`"])
            p, _, out = statement(tmp, tax=variant(lambda r: r["header"].update(client_code="K93")))
            self.assertEqual(self.err(p, out), rows["header `client_code` K93"])
            p, _, out = statement(tmp, tax=variant(lambda r: r["header"].update(entity="partnership")))
            self.assertEqual(self.err(p, out), rows["header `entity` partnership"])
            p, _, out = statement(tmp, tax=variant(lambda r: r.update(lines=[x for x in r["lines"]
                                                                             if x["key"] != "small_company_2026"])))
            self.assertEqual(self.err(p, out), rows["no line with key `small_company_2026`"])
            stop = tax_result(tmp, drop="professional_services")
            note = next(x for x in json.loads(stop.read_text(encoding="utf-8"))["lines"]
                        if x["key"] == "small_company_2026")
            self.assertEqual(note["result"], "STOP")
            p, _, out = statement(tmp, tax=stop)
            want = rows["that line's result `STOP` (an input missing in the tax-tests input)"]
            self.assertEqual(self.err(p, out), want.replace("<its note>", note["note"]))
            s = copy.deepcopy(SIGNERS)
            s["signers"][0]["signer"] = "SH1"
            p, _, out = statement(tmp, tax=t0, signers=s)
            self.assertEqual(self.err(p, out), rows["an attestation signer that is not a director in force (`SH1`)"])

    def test_g3_year_of_assessment(self):
        rows = {r[0]: r[2].strip("`") for r in md_tables(A1T.split("## G3.")[1].split("## G4.")[0])[-1][1:]}
        with tempfile.TemporaryDirectory() as tmp:
            p, _, out = statement(tmp, tax=tax_result(tmp, ya=2027))
            self.assertEqual(self.err(p, out), rows["Y1"])
            p, _, out = statement(tmp, period="2025", tax=tax_result(tmp))
            self.assertEqual(self.err(p, out), rows["Y2"])
            p, _, out = statement(tmp, period="2025", tax=tax_result(tmp, ya=2025))
            self.assertEqual(self.err(p, out), rows["Y3"])

    def test_tax_tests_shape_before_the_books_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = load()
            row(bad, "K94-101")["account"] = "BK9"                  # a books stop B2 ...
            junk = Path(tmp) / "junk.json"
            junk.write_text("[]", encoding="utf-8")
            p, _, out = statement(tmp, d=bad, tax=junk)              # ... but the file shape is checked first
            self.assertEqual(p.returncode, 1)
            self.assertIn(b"input error: tax-tests: not a tax_tests.py result", p.stderr)


class CompanyNotes(unittest.TestCase):
    """company-expected.md 20.3 and 21.5a, addendum 4 L1: cases the K94 file of G4 does not reach."""

    def test_vz_no_income_loss_year(self):
        t = HAND.with_name("company-expected-addendum-4.md").read_text(encoding="utf-8")
        self.assertEqual(sha(HAND.with_name("company-expected-addendum-4.md")),
                         "302ea368984af4a6f52a0050735c973ae988df4582aba9dcbbeab8d113a6cedb")
        d = load()
        row(d, "K94-101")["category"], row(d, "K94-101")["counterparty"] = "share_capital", "SH1"
        with tempfile.TemporaryDirectory() as tmp:
            p, md, _ = statement(tmp, d=d, tax=tax_result(tmp))
        self.assertEqual(p.returncode, 0, p.stderr)
        want = re.findall(r"^- `([^`]+)`", t.split("**2026 statement**")[1], re.M)
        lines = md.splitlines()
        for w in want:
            self.assertIn(w, lines, w)
        six = md.split("## 6.")[1].splitlines()
        i = six.index("| Sales and customer income | 0.00 |")
        self.assertEqual(six[i + 4], "| Share capital paid in | 210,000.00 |")
        changed = sum(1 for a, b in zip(lines, BLOCK.splitlines()) if a != b)
        self.assertEqual(len(lines), len(BLOCK.splitlines()))
        self.assertEqual(changed, len(want) + 1)                   # the part 6 bullet names two lines

    def test_v10_statement_family_row_unchanged(self):
        d = load()
        row(d, "K94-109")["category"] = "funds_held_out"
        with tempfile.TemporaryDirectory() as tmp:
            p, md, _ = statement(tmp, d=d, tax=tax_result(tmp))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md_tables(md.split("### 5.3")[1])[0], md_tables(BLOCK.split("### 5.3")[1])[0])
        self.assertIn("- F2: Funds held out above the held balance: row K94-109, 7,000.00 posted as family support "
                      "to the director's loan account of D1\n", md)


# ---------- company-expected-addendum-5.md ----------

A5T = AD5.read_text(encoding="utf-8")


def m(label):
    """Addendum 5 part label (for example "M1."), to the next "## M"."""
    return re.search(rf"^## {re.escape(label)} .*?(?=^## M\d|\Z)", A5T, re.S | re.M).group(0)


def ticked(text):
    return re.findall(r"`(\| [^`]+ \|)`", text)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def director(code, frm, to=None):
    return {"code": code, "from": frm, "to": to, "supplied_by": "synthetic", "date": "2026-11-27"}


def part3(md):
    return md_tables(md.split("## 3.")[1].split("No loans.")[0])[0][1:]


def table_after(md, heading, first):
    return next(t for t in md_tables(md.split(heading)[1]) if t[0][0] == first)[1:]


def flags(md):
    return [x[2:] for x in md.split("### 5.1")[1].split("### 5.2")[0].splitlines() if x.startswith("- ")]


class Addendum5(unittest.TestCase):
    """M1 to M5."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.t0 = tax_result(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_d(self, d, signers=SIGNERS, tax=None):
        p, md, out = statement(self.tmp.name, d=d, tax=tax or self.t0, signers=signers)
        return p, md, out

    def test_m1_vd3(self):
        d = load()
        d["books_profile"]["directors"].append(director("D3", "2026-06-01"))
        row(d, "K94-106")["counterparty"] = "D3"
        p, md, _ = self.run_d(d)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = ticked(m("M1."))
        self.assertEqual(part3(md), [cells(r) for r in rows[:15]])
        self.assertEqual(table_after(md, "### 5.4", "Director"), [cells(r) for r in rows[15:18]])
        self.assertEqual([r for r in table_after(md, "### 7.2", "Record") if r[0].startswith("Director")],
                         [cells(r) for r in rows[18:21]])
        self.assertIn(re.search(r"Flag: `([^`]+)`", m("M1.")).group(1), flags(md))

    def vs(self):
        d = load()
        dirs = d["books_profile"]["directors"]
        dirs[0]["to"] = "2026-06-30"
        dirs += [director("D3", "2026-07-01"), director("D4", "2025-04-01", "2025-12-31")]
        return d

    def test_m2_vs(self):
        s = json.loads(re.search(r"\*\*Signers file `([^`]+)`", m("M2.")).group(1))
        p, md, _ = self.run_d(self.vs(), signers=s)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = ticked(m("M2."))
        self.assertEqual(table_after(md, "### 7.3", "Signer"), [cells(rows[0])])
        self.assertIn("\nI, the principal officer of the company named below, declare", md)
        self.assertEqual([r for r in table_after(md, "### 7.2", "Record") if r[0].startswith("Director")],
                         [cells(r) for r in rows[1:4]])
        self.assertEqual(table_after(md, "### 5.4", "Director"), [cells(r) for r in rows[4:8]])
        self.assertEqual([r for r in part3(md) if r[0].startswith("Director's")], [cells(r) for r in rows[8:11]])
        p, _, out = self.run_d(self.vs())
        self.assertEqual((p.returncode, p.stdout), (1, b""))
        self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n").rstrip("\n"),
                         re.search(r"The signers file of 20\.1 \(D1\):\*\* exit 1, stderr `([^`]+)`", m("M2.")).group(1))
        self.assertFalse(out.exists())

    def test_m3_line_against_its_figures(self):
        rows = {r[0]: r[2].strip("`") for r in md_tables(m("M3."))[0][1:]}
        cases = {"Q1": ({}, "FAIL"), "Q2": ({"gross_turnover": 50000000.01}, "PASS"),
                 "Q3": ({"professional_services": True}, "PASS")}
        for name, (values, result) in cases.items():
            res = json.loads(tax_result(self.tmp.name, values).read_text(encoding="utf-8"))
            line = next(x for x in res["lines"] if x["key"] == "small_company_2026")
            line["result"] = result
            path = Path(tempfile.mkdtemp(dir=self.tmp.name)) / "tt.json"
            path.write_text(json.dumps(res), encoding="utf-8")
            p, _, out = self.run_d(None, tax=path)
            self.assertEqual((p.returncode, p.stdout), (1, b""), name)
            self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n").rstrip("\n"), rows[name], name)
            self.assertFalse(out.exists())

    def test_m4_vf2(self):
        d = load()
        next(c for c in d["books_profile"]["counterparties"] if c["code"] == "FAM1")["drawings_partner"] = "D2"
        p, md, _ = self.run_d(d)
        self.assertEqual(p.returncode, 0, p.stderr)
        text = m("M4.").split("2. **7.2 listing")[0]
        rows = ticked(text)
        self.assertEqual(table_after(md, "### 5.3", "Counterparty"), [cells(rows[0])])
        self.assertEqual(table_after(md, "### 5.4", "Director"), [cells(rows[1]), cells(rows[2])])
        assets = part3(md)[:5]
        self.assertEqual(assets[2:4], [cells(rows[3]), cells(rows[4])])
        self.assertEqual(assets[4], ["**Total assets**", "**434,351.10**"])
        self.assertFalse([r for r in part3(md) if r[0].startswith("Director's")])
        self.assertEqual(flags(md), re.findall(r"`(F9: [^`]+)`", text))

    def test_m4_reverse_signers_and_lines(self):
        s = copy.deepcopy(SIGNERS)
        s["signers"].insert(0, {**s["signers"][0], "signer": "D2", "name": "Director Two (synthetic)"})
        p, md, _ = self.run_d(None, signers=s)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([r[0] for r in table_after(md, "### 7.3", "Signer")], ["Director D1", "Director D2"])
        self.assertIn("\nWe, the principal officers of the company named below, declare", md)
        res = json.loads(self.t0.read_text(encoding="utf-8"))
        res["lines"] = {}
        path = Path(tempfile.mkdtemp(dir=self.tmp.name)) / "tt.json"
        path.write_text(json.dumps(res), encoding="utf-8")
        p, _, _ = self.run_d(None, tax=path)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n").rstrip("\n"),
                         re.search(r"`(input error: tax-tests: not a [^`]+)`", m("M4.")).group(1))

    def test_m1_m2_day_rules(self):
        """M1 (in office at any time in the period) and M2 (in force on the last day), by function."""
        import datetime as dt
        p = self.vs()["books_profile"]
        p["directors"].append(director("D5", "2027-01-01"))
        start, end = dt.date(2026, 1, 1), dt.date(2026, 12, 31)
        self.assertEqual([x["code"] for x in soa.directors_in_office(p, start, end)], ["D1", "D2", "D3"])
        self.assertEqual([x["code"] for x in soa.directors_in_force(p, end)], ["D2", "D3"])

    def test_m5_vgc(self):
        d = load()
        d["books_profile"]["counterparties"].append({"code": "GFT1", "role": "gift_giver", "supplied_by": "synthetic",
                                                     "date": "2026-11-27"})
        row(d, "K94-010")["category"], row(d, "K94-010")["counterparty"] = "gift_received", "GFT1"
        p, md, _ = self.run_d(d)
        self.assertEqual(p.returncode, 0, p.stderr)
        text = m("M5.").split("**Case VGC.**")[1]
        f26 = re.search(r"2026: flags `([^`]+)`", text).group(1)
        self.assertEqual(flags(md)[0], f26)
        self.assertEqual(flags(md)[1][:3], "F9:")
        held = re.search(r"the line `(Gifts held [^`]+)`", text).group(1)
        self.assertIn("\n" + held + "\n", md)
        self.assertNotIn("Gift giver", md.split("### 5.3")[1].split("### 5.4")[0])
        for r in ticked(text):
            self.assertIn(cells(r), part3(md))
        self.assertIn(re.search(r"5\.4 retained line: `([^`]+)`", text).group(1), md.splitlines())


class Addendum6(unittest.TestCase):
    """N1 to N3: director dates at the period's boundaries, case VB."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.t0 = tax_result(cls.tmp.name)
        cls.n2 = re.search(r"^## N2\. .*?(?=^## N3)", AD6.read_text(encoding="utf-8"), re.S | re.M).group(0)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def vb():
        d = load()
        d["books_profile"]["directors"] += [director("D5", "2026-12-31"), director("D6", "2025-04-01", "2026-12-31"),
                                            director("D7", "2025-04-01", "2026-01-01")]
        return d

    def test_n2_vb(self):
        files = [json.loads(x) for x in re.findall(r"\*\*Signers file `([^`]+)`", self.n2)]
        ok, bad = self.n2.split("**Signers file")[1], self.n2.split("**Signers file")[2]
        p, md, _ = statement(self.tmp.name, d=self.vb(), tax=self.t0, signers=files[0])
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = ticked(ok)
        self.assertEqual(table_after(md, "### 7.3", "Signer"), [cells(r) for r in rows[:2]])
        self.assertIn("\nWe, the principal officers of the company named below, declare", md)
        self.assertEqual([r for r in table_after(md, "### 7.2", "Record") if r[0].startswith("Director")],
                         [cells(r) for r in rows[2:7]])
        p, _, out = statement(self.tmp.name, d=self.vb(), tax=self.t0, signers=files[1])
        self.assertEqual((p.returncode, p.stdout), (1, b""))
        self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n").rstrip("\n"),
                         re.search(r"stderr `([^`]+)`", bad).group(1))
        self.assertFalse(out.exists())

    def test_n3_by_function(self):
        import datetime as dt
        text = re.search(r"^## N3\. .*?(?=^## N4)", AD6.read_text(encoding="utf-8"), re.S | re.M).group(0)
        office = re.search(r"In office: ([^.]+)\.", text).group(1).split(", ")
        force = re.search(r"In force on 2026-12-31: ([^.]+)\.", text).group(1).split(", ")
        p = self.vb()["books_profile"]
        start, end = dt.date(2026, 1, 1), dt.date(2026, 12, 31)
        self.assertEqual([x["code"] for x in soa.directors_in_office(p, start, end)], office)
        self.assertEqual([x["code"] for x in soa.directors_in_force(p, end)], force)


if __name__ == "__main__":
    unittest.main()
