"""B5 tests: statement_of_accounts.py against the hand files, to the kobo.

Expected values are read from (sha256 pinned below):

    b5-expected.md        the contract, the K95 2024 statement byte for byte,
                          the figures for 2023, 2025, 2026 and VS27, the rule
                          cases and the stops A1 and A4 (S1 to S12)
    books-expected.md     sections 5 (A-stop wording), 14, 15 and 16
    b4-expected.md        section 4 (the K95 partners report, unchanged) and
                          section 5 (variant VT's partner entries)
    b5-expected-addendum.md  D1 to D6, written after the first mutation run
    b5-expected-addendum-2.md  E1 to E9, written after Anthony's review: the
                          K92 run B 2024 statement byte for byte, opening
                          debts, variants VL, VO, VG, attestation faults
    b5-expected-addendum-3.md  F1, variant VG3: three gift givers

Also: books.py stdout for K95 unchanged (382bb616), the plugin's books_report.py
and books_partners.py unchanged, two runs byte-identical, a cp1252 console run,
books stops and input errors passed through as books.py gives them.

    python -B test_statement_of_accounts.py   # BOOKS_DIR=<folder> picks the statement_of_accounts.py under test
"""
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
import books_partners  # noqa: E402
import books_report  # noqa: E402
import statement_of_accounts as soa  # noqa: E402
from money import load_json  # noqa: E402

HAND = PLUGIN / "evals" / "books" / "hand"
INPUTS = PLUGIN / "evals" / "books" / "inputs"
B5 = next(p for p in (HERE / "b5-expected.md", HERE / "hand" / "b5-expected.md") if p.is_file())
ADDENDUM = B5.with_name("b5-expected-addendum.md")
ADDENDUM2 = B5.with_name("b5-expected-addendum-2.md")
ADDENDUM3 = B5.with_name("b5-expected-addendum-3.md")
PINS = {
    ADDENDUM3: "f217d64582f99834ac9137b90c19e93a98ccaab30ed34a75e8a339dc98d992c1",
    B5: "7f498bc7f93de49e570ae0cc42200047c96469373aaa4992577e1f37fa1b323c",
    ADDENDUM: "0e097a4fbcacad55a9fc5989bada0e0e78563fa47061fd73b2bcace6dfaf504e",
    ADDENDUM2: "91ec3a4ec664def8488418a5935351aad30aefa6436395a06da4dcb6c236b7a1",
    INPUTS / "K92-run-a.json": "93f99a42e3addd4bc4d1e7b157b3c25577c2e15843d8fe34b85c70b6be092eba",
    INPUTS / "K92-run-b.json": "c48389b6157a49c909db11f32677a199e59beaf7e1981c26f47d210bdb956224",
    HAND / "books-expected.md": "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589",
    HAND / "b3-expected.md": "7d1f121a62f370f1742acafca5bd6e1b4044aced7741965897afe5a11b25dc2b",
    HAND / "b4-expected.md": "6b5ec4a5a6a444e835b73420574adaf05fa99ca08bdf5284b1c02c3707751f37",
    INPUTS / "K95-books-partnership.json": "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    SCRIPTS / "books.py": "11a5ac95be04f78a8351c23eb74f064aa1b9721e4fe29409d825e75378dd59b8",
    SCRIPTS / "books_report.py": "c1c180342f31f5cc2deabbdc63f4a5bb8ecc61d46739b803e5486feef2a8f22d",
    SCRIPTS / "books_partners.py": "9496450ad5c3b6ea8c86596f35254bf619e9c357f0b4cc91bdf3949f87d4f23d",
}
K95_STDOUT_SHA256 = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
K95 = INPUTS / "K95-books-partnership.json"
B5T = B5.read_text(encoding="utf-8")
BE = (HAND / "books-expected.md").read_text(encoding="utf-8")
B4T = (HAND / "b4-expected.md").read_text(encoding="utf-8")
BLOCK = re.findall(r"```markdown\n(.*?)```", B5T, re.S)[0]
SIGNERS = json.loads(re.findall(r"```json\n(.*?)```", B5T, re.S)[1])        # section 4's attestation file
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}
BOOKS_ENV = {**os.environ, "PYTHONPATH": str(SCRIPTS)}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def section(text, n):
    return re.search(rf"^## {n}\. .*?(?=^## \d+\. |\Z)", text, re.S | re.M).group(0)


def sub(text, label):
    return re.search(rf"^### {re.escape(label)} .*?(?=^### |^## |\Z)", text, re.S | re.M).group(0)


def load(path=K95):
    return load_json(Path(path).read_text(encoding="utf-8"))


def write_json(path, d):
    text = json.dumps(d, default=str, ensure_ascii=False)
    Path(path).write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def cli(args, env=ENV):
    return subprocess.run([sys.executable, "-B", str(TARGET / "statement_of_accounts.py")] + [str(a) for a in args],
                          capture_output=True, env=env)


def books_cli(args, env=BOOKS_ENV):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py")] + [str(a) for a in args],
                          capture_output=True, env=env)


def statement_md(d, period, signers=SIGNERS):
    """Run the CLI on d for period with the signers file; returns (process, md, json text)."""
    with tempfile.TemporaryDirectory() as tmp:
        src, att, out = Path(tmp) / "in.json", Path(tmp) / "att.json", Path(tmp) / "out"
        write_json(src, d)
        args = [src, "--period", period, "--out", out]
        if signers is not None:
            att.write_text(json.dumps(signers, ensure_ascii=False), encoding="utf-8")
            args += ["--attestation", att]
        p = cli(args)
        if p.returncode != 0:
            return p, None, None
        return (p, (out / "statement-of-accounts.md").read_text(encoding="utf-8"),
                (out / "statement-of-accounts.json").read_text(encoding="utf-8"))


def md_tables(md):
    """Every markdown table as a list of rows (cells stripped), heading row first."""
    out, cur = [], []
    for line in md.splitlines():
        if line.startswith("|") and not line.startswith("|---"):
            cur.append([c.strip() for c in line.strip("|").split("|")])
        elif not line.startswith("|---"):
            if cur:
                out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def part(md, n):
    return re.search(rf"^## {n}\. .*?(?=^## \d+\. |\Z)", md, re.S | re.M).group(0)


def amounts_by_line(md_part):
    return {r[0].strip("*"): r[1].strip("*") for r in md_tables(md_part)[0][1:]}


def hand_columns(sec, labels):
    """books-expected.md table: {label: {line: printed}} for the period columns."""
    t = next(t for t in md_tables(sec) if t[0][0] == "Line")
    head = t[0]
    return {lab: {r[0].strip("*"): r[head.index(next(h for h in head if h.startswith(lab)))].strip("*")
                  for r in t[1:]} for lab in labels}


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, want in PINS.items():
            self.assertEqual(sha(path), want, path)

    def test_target(self):
        self.assertEqual(Path(soa.__file__).resolve().parent, TARGET)
        print(f"statement_of_accounts.py under test: {TARGET / 'statement_of_accounts.py'}", file=sys.stderr)

    def test_unchanged_outputs(self):                         # b5-expected.md section 9
        self.assertEqual(hashlib.sha256(books_cli([K95]).stdout).hexdigest(), K95_STDOUT_SHA256)
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books_partners.py"), str(K95), "--out",
                                str(Path(tmp) / "p")], capture_output=True, env=BOOKS_ENV)
            self.assertEqual(p.returncode, 0)
            got = (Path(tmp) / "p" / "partners-report.md").read_text(encoding="utf-8")
        self.assertEqual(got, re.findall(r"```markdown\n(.*?)```", B4T, re.S)[0])


class K95Statement2024(unittest.TestCase):
    """b5-expected.md section 4: the done-when file, byte for byte."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        att = t / "att.json"
        att.write_text(json.dumps(SIGNERS), encoding="utf-8")
        cls.runs = [cli([K95, "--period", "2024", "--attestation", att, "--out", t / name]) for name in ("a", "b")]
        cls.out = t / "a"
        cls.md = (t / "a" / "statement-of-accounts.md").read_bytes()
        cls.js = (t / "a" / "statement-of-accounts.json").read_bytes()
        cls.md_b = (t / "b" / "statement-of-accounts.md").read_bytes()
        cls.js_b = (t / "b" / "statement-of-accounts.json").read_bytes()
        cls.st = soa.run(load(), "2024", SIGNERS["signers"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_whole_file(self):
        self.assertEqual(self.runs[0].returncode, 0, self.runs[0].stderr)
        self.assertEqual(self.md.decode("utf-8"), BLOCK)

    def test_two_runs_identical(self):
        self.assertEqual((self.md, self.js), (self.md_b, self.js_b))

    def test_stdout(self):
        summary = re.search(r"^Summary line on stdout: `([^`]+)`", B5T, re.M).group(1)
        want = "".join(x + "\n" for x in (books.STATUS_LINE, f"Wrote {self.out / 'statement-of-accounts.md'}",
                                          f"Wrote {self.out / 'statement-of-accounts.json'}", summary))
        self.assertEqual(self.runs[0].stdout, want.encode("utf-8"))
        self.assertEqual(self.runs[0].stderr, b"")

    def test_json_bytes_and_keys(self):
        self.assertEqual(self.js, (json.dumps(self.st, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        keys = re.search(r"Top-level keys in this order:\n\n(.*?)\n", B5T).group(1)
        self.assertEqual(list(self.st), re.findall(r"`([a-z_]+)`", keys))
        self.assertEqual(list(self.st["notes"]), ["basis", "flags", "loans", "family", "gifts", "gifts_held",
                                                  "current_accounts"])
        self.assertEqual(list(self.st["cash_flow"]), ["cash_at_start", "lines", "net", "cash_at_end"])
        self.assertEqual(list(self.st["supporting"]), ["lines", "bank_statements", "profile_records"])
        self.assertEqual(list(self.st["attestation"]), ["wording", "signers", "signed", "note"])

    def test_json_is_the_b3_and_b4_objects(self):
        d = load()
        result = books.run(d)
        b3 = books_report.report(d, d["books_profile"], result)["periods"][1]
        b4 = books_partners.report(d, d["books_profile"], result)
        self.assertEqual(self.st["financial_position"], b3["financial_position"])
        self.assertEqual(self.st["profit_and_loss"], b3["profit_and_loss"])
        self.assertEqual(self.st["partner_shares"], b4["periods"][1])
        self.assertEqual(self.st["notes"]["current_accounts"],
                         [a for a in b4["current_accounts"] if a["period"] == "2024"])
        self.assertEqual(self.st["notes"]["flags"], result["periods"][1]["flags"])
        self.assertEqual(self.st["cash_flow"]["net"], b3["cash_flow"]["total"]["Net"])
        self.assertEqual(self.st["cash_flow"]["cash_at_end"], b3["cash_flow"]["total"]["Closing cash"])

    def test_json_values(self):
        st = self.st
        self.assertEqual((st["entity"], st["period"], st["statement_status"]),
                         ("partnership", {"period": "2024", "start": "2024-01-01", "end": "2024-12-31"},
                          "draft statement of accounts for review, not audited, not attested"))
        self.assertEqual(st["policies"], [x[2:] for x in part(BLOCK, 2).splitlines() if x.startswith("- ")])
        self.assertEqual(st["income_heading"], "Profit and loss account (cash basis)")
        self.assertEqual(st["loan_schedule"][0]["at_start"], {"text": "210,000.00", "exact": "210000"})
        self.assertEqual([x["amount"]["text"] for x in st["cash_flow"]["lines"]][7], "-107,192.98")
        self.assertEqual(st["supporting"]["bank_statements"][1]["rows"], 4)
        self.assertEqual(st["supporting"]["lines"], [x[2:] for x in sub(BLOCK, "7.1").splitlines()
                                                     if x.startswith("- ")])
        at = st["attestation"]
        self.assertIs(at["signed"], False)
        self.assertEqual([(s["signer"], s["role"], s["name"], s["supplied_by"], s["date"], s["signature"],
                           s["signed_on"]) for s in at["signers"]],
                         [(s["signer"], "partner", s["name"], s["supplied_by"], s["date"], None, None)
                          for s in SIGNERS["signers"]])
        self.assertEqual(st["notes"]["gifts_held"], {"text": "25,000.00", "exact": "25000"})

    def test_cp1252_console_and_unicode_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            att = Path(tmp) / "att.json"
            att.write_text(json.dumps(SIGNERS), encoding="utf-8")
            out = Path(tmp) / "Ọ-out"
            p = cli([K95, "--period", "2024", "--attestation", att, "--out", out], env=CP)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(f"Wrote {out / 'statement-of-accounts.md'}\n".encode("utf-8"), p.stdout)
            self.assertNotIn(b"\r", p.stdout)
            self.assertEqual((out / "statement-of-accounts.md").read_bytes(), self.md)


class OtherPeriods(unittest.TestCase):
    """b5-expected.md section 5 and books-expected.md sections 14, 15 and 16."""

    @classmethod
    def setUpClass(cls):
        cls.md = {}
        for period in ("2023", "2024", "2025", "2026"):
            p, md, _ = statement_md(load(), period)
            assert p.returncode == 0, p
            cls.md[period] = md

    def test_financial_position_matches_section_15(self):
        hand = hand_columns(section(BE, 15), ["2023-12-31", "2024-12-31", "2025-12-31", "2026-12-31"])
        for period in ("2023", "2024", "2025", "2026"):
            got = amounts_by_line(part(self.md[period], 3))
            want = {k: v for k, v in hand[f"{period}-12-31"].items() if v}
            self.assertEqual(got, want, period)

    def test_profit_and_loss_matches_section_14(self):
        hand = hand_columns(section(BE, 14), ["2023", "2024", "2025", "2026"])
        for period in ("2023", "2024", "2025", "2026"):
            self.assertEqual(amounts_by_line(part(self.md[period], 4)), hand[period], period)

    def test_shares_match_section_16(self):
        t = next(t for t in md_tables(section(BE, 16)) if t[0][0] == "Period")
        for r in t[1:]:
            if r[0] == "2027":
                continue
            shares = md_tables(part(self.md[r[0]], 4))[1]
            self.assertEqual(shares[1:], [["P1", "1/2", r[3]], ["P2", "1/2", r[4]]], r[0])
            self.assertNotIn("Rounding difference", part(self.md[r[0]], 4))

    def test_2023(self):
        md = self.md["2023"]
        self.assertIn("| L1 | LND1 | 250,000.00 | 2023-05-31 | 0.00 | 250,000.00 | 40,000.00 | 5,000.00 | "
                      "210,000.00 |\n", md)
        self.assertIn("\n- L1 (LND1): rows in the period K95-001, K95-011\n\n### 5.3", md)
        fam = md_tables(sub(md, "5.3"))
        self.assertEqual(fam[0][1:], [["FAM1", "P1", "60,000.00", "60,000.00", "0.00", "0.00", "K95-010, K95-013"]])
        self.assertIn("\nNo gifts received.\n", md)
        self.assertNotIn("Gifts held in equity", md)
        self.assertIn("\nFlags for the period: none.\n", md)
        cash = amounts_by_line(part(md, 6))
        want = {"Cash at the start of the period": "0.00", "Sales and customer income": "127,500.51",
                "Other income": "3,200.00", "Funds held for others received": "60,000.00",
                "Loans received": "250,000.00", "Operating payments": "-111,843.25", "Interest paid": "-5,000.00",
                "Fixed assets bought": "-180,000.00", "Loan principal repaid": "-40,000.00",
                "Funds held for others paid out": "-60,000.00", "Drawings and family support": "-20,000.00",
                "Net cash flow for the period": "23,857.26", "Cash at the end of the period": "23,857.26"}
        self.assertEqual({k: cash[k] for k in want}, want)
        self.assertEqual({k for k, v in cash.items() if v not in ("0.00",)} - set(want), set())
        records = [r[0] for r in md_tables(sub(md, "7.2"))[1][1:]]
        self.assertEqual(records, ["Partner P1", "Partner P2", "Loan L1", "Asset FA1"])

    def test_2025(self):
        md = self.md["2025"]
        self.assertIn("| L1 | LND1 | 250,000.00 | 2023-05-31 | 160,000.00 | 0.00 | 0.00 | 0.00 | 160,000.00 |", md)
        self.assertIn("\n- L1 (LND1): no rows in the period.\n\n### 5.3", md)
        self.assertIn("\nNo family or related-party transfers in the period.\n\nGifts held in equity at the period "
                      "end: 25,000.00 (not allocated to partners).\n\n### 5.4", md)
        self.assertNotIn("| Gift giver |", md)
        self.assertEqual(re.findall(r"^- (F\d):", sub(md, "5.1"), re.M), ["F5"])
        cash = amounts_by_line(part(md, 6))
        self.assertEqual((cash["Cash at the start of the period"], cash["Net cash flow for the period"],
                          cash["Cash at the end of the period"]), ("86,664.28", "24,950.00", "111,614.28"))
        r4 = re.search(r"^- R4 .*?: `([^`]+)`", B5T, re.M).group(1)            # rule case R4
        self.assertIn("\n" + r4 + "\n", md)

    def test_2026(self):
        md = self.md["2026"]
        ca = md_tables(sub(md, "5.4"))[0][1:]
        self.assertEqual([(r[0], r[3], r[4], r[5]) for r in ca],
                         [("P1", "20,000.00", "none", "89,782.14"), ("P2", "20,000.00", "none", "94,782.14")])
        cash = amounts_by_line(part(md, 6))
        self.assertEqual((cash["Cash at the start of the period"], cash["Drawings and family support"],
                          cash["Net cash flow for the period"], cash["Cash at the end of the period"]),
                         ("111,614.28", "-40,000.00", "77,950.00", "189,564.28"))

    def test_2024_structure_cells(self):                       # 5.3 and 7.2 against section 4 again, cell by cell
        self.assertEqual(md_tables(sub(self.md["2024"], "5.3")), md_tables(sub(BLOCK, "5.3")))


def vs27():
    d = load()
    adj = json.loads(re.search(r"appended to `adjustments`: `(\{.*?\})`", B5T).group(1))
    d["books_profile"]["adjustments"].append(adj)
    return d


class VariantVS27(unittest.TestCase):
    """b5-expected.md 5.5: 2027 at 3/10 and 7/10 with the -0.01 lines."""

    @classmethod
    def setUpClass(cls):
        p, cls.md, cls.js = statement_md(vs27(), "2027")
        assert p.returncode == 0, p.stdout + p.stderr

    def test_profit_and_shares(self):
        pl = amounts_by_line(part(self.md, 4))
        self.assertEqual((pl["Sales and customer income"], pl["Total expenses"], pl["Cash-basis profit for the period"]),
                         ("68,000.05", "25,050.00", "42,950.05"))
        self.assertEqual(md_tables(part(self.md, 4))[1][1:], [["P1", "3/10", "12,885.02"], ["P2", "7/10", "30,065.04"]])
        self.assertIn("\n\nRounding difference (display only, not posted): -0.01\n\n## 5. Notes", self.md)

    def test_financial_position(self):
        fp = amounts_by_line(part(self.md, 3))
        self.assertEqual((fp["Total assets"], fp["Suspense"], fp["Total liabilities"], fp["Net assets"],
                          fp["P1 current account"], fp["P2 current account"],
                          fp["Rounding difference (display only, not posted)"], fp["Total equity"]),
                         ("412,514.33", "0.00", "160,000.00", "252,514.33", "102,667.16", "124,847.18", "-0.01",
                          "252,514.33"))
        lines = [r[0] for r in md_tables(part(self.md, 3))[0][1:]]
        self.assertEqual(lines[-2:], ["Rounding difference (display only, not posted)", "**Total equity**"])

    def test_current_accounts(self):
        ca = md_tables(sub(self.md, "5.4"))[0][1:]
        self.assertEqual(ca, [["P1", "89,782.14", "12,885.02", "0.00", "none", "102,667.16", "none"],
                              ["P2", "94,782.14", "30,065.04", "0.00", "none", "124,847.18", "none"]])

    def test_flags_cash_records(self):
        f4, f5 = re.findall(r"^- 5\.1 flags: `([^`]+)` then `([^`]+)`", B5T, re.M)[0]
        self.assertIn(f"Flags for the period:\n\n{f4}\n{f5}\n\n### 5.2", self.md)
        cash = amounts_by_line(part(self.md, 6))
        self.assertEqual((cash["Sales and customer income"], cash["Unsettled receipts (suspense)"],
                          cash["Operating payments"], cash["Net cash flow for the period"],
                          cash["Cash at the start of the period"], cash["Cash at the end of the period"]),
                         ("68,000.05", "0.00", "-25,050.00", "42,950.05", "189,564.28", "232,514.33"))
        rec = md_tables(sub(self.md, "7.2"))[1][1:]
        self.assertEqual([r[:2] for r in rec[:2]], [["Partner P1", "3/10 from 2027-01-01 to open"],
                                                   ["Partner P2", "7/10 from 2027-01-01 to open"]])
        adj = re.search(r"`(Adjustment K95-403 \| [^`]+)`", B5T).group(1)
        self.assertEqual(rec[-1], [c.strip() for c in adj.split("|")])


class RuleCases(unittest.TestCase):
    """b5-expected.md section 6."""

    def test_r1_non_trading_heading(self):
        d = load()
        r = row(d, "K95-201")                                   # the only 2025 income row
        r["category"], r["counterparty"] = "funds_held_in", "FAM1"
        p, md, js = statement_md(d, "2025")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("\n## 4. Income and expenditure account (cash basis), 2025-01-01 to 2025-12-31\n", md)
        self.assertEqual(json.loads(js)["income_heading"], "Income and expenditure account (cash basis)")
        fam = md_tables(sub(md, "5.3"))[0][1:]
        self.assertEqual(fam, [["FAM1", "P1", "90,000.00", "0.00", "0.00", "90,000.00", "K95-201"]])
        _, md24, _ = statement_md(load(), "2024")
        self.assertIn("\n## 4. Profit and loss account (cash basis), 2024-01-01 to 2024-12-31\n", md24)

    def test_r2_no_client_name(self):
        d = load()
        del d["client_name"]
        p, md, _ = statement_md(d, "2024")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("\n# Statement of accounts: K95, 2024\n", md)
        self.assertIn("\n| Entity | K95 |\n", md)

    def test_r3_no_loan(self):
        d = load()
        d["books_profile"]["loans"] = []
        row(d, "K95-001")["category"], row(d, "K95-001")["counterparty"] = "gift_received", "GFT1"
        for rid in ("K95-011", "K95-106"):
            row(d, rid)["category"], row(d, rid)["counterparty"] = "purchases", None
        p, md, js = statement_md(d, "2024")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("\n| **Total equity** |", md)
        self.assertIn("|\n\nNo loans.\n\n## 4.", md)
        self.assertIn("### 5.2 Loans and interest\n\nNo loans.\n\n### 5.3", md)
        self.assertEqual(json.loads(js)["loan_schedule"], [])

    def test_basis_sentence_joins_three_accounts(self):
        self.assertEqual(soa.joined(["BK1"]), "BK1")
        self.assertEqual(soa.joined(["BK1", "BK2"]), "BK1 and BK2")
        self.assertEqual(soa.joined(["BK1", "BK2", "BK3"]), "BK1, BK2 and BK3")


def a_reason(code):
    return re.search(rf"^\| \d+ \| {code} \| ([^|]+) \|", section(BE, 5), re.M).group(1).strip()


STOPS = re.search(r"^## 7\. Stops .*?(?=^## 8\. )", B5T, re.S | re.M).group(0)   # not the block's "## 7."


def case(n):
    """b5-expected.md section 7 case Sn: (stop code, first backticked text of the ref cell)."""
    r = next(r for r in md_tables(STOPS)[1][1:] if r[0] == f"S{n}")
    ref = re.match(r"`([^`]*)`", r[3])
    return r[2], ref.group(1) if ref else r[3]


def va(d):
    r = row(d, "K95-103")
    assert r["category"] == "customer_income"
    r["category"] = "uncategorized"
    return d


def vb(d):
    r = row(d, "K95-102")
    assert r["category"] == "bank_fee"
    r["category"] = "reversed_no_effect"
    return d


class Stops(unittest.TestCase):
    """b5-expected.md section 7."""

    def stopped(self, d, period, signers=SIGNERS, env=ENV, books_env=None):
        """Exit 3, nothing written; with books_env, also books.py's run on the same input file."""
        with tempfile.TemporaryDirectory() as tmp:
            src, att, out = Path(tmp) / "in.json", Path(tmp) / "att.json", Path(tmp) / "out"
            write_json(src, d)
            args = [src, "--period", period, "--out", out]
            if signers is not None:
                att.write_text(json.dumps(signers), encoding="utf-8")
                args += ["--attestation", att]
            p = cli(args, env=env)
            self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
            self.assertFalse(out.exists())
            self.assertEqual(p.stderr, b"")
            ref = books_cli([src], env=books_env) if books_env is not None else None
            return p, ref

    def a_stop(self, d, period, n, detail, signers=SIGNERS):
        code, ref = case(n)
        p, _ = self.stopped(d, period, signers)
        want = "".join(x + "\n" for x in (books.STATUS_LINE, f"Stop: {code}", f"Reason: {a_reason(code)}",
                                          f"Row or input: {ref}", f"Detail: {detail}"))
        self.assertEqual(p.stdout.decode("utf-8"), want, n)

    def test_s1_as_supplied_2027(self):
        self.a_stop(load(), "2027", 1, "suspense not nil at the period end")

    def test_s2_s3_s4_variant_va(self):
        self.a_stop(va(load()), "2024", 2, "suspense not nil at the period end")
        self.a_stop(va(load()), "2025", 3, "suspense not nil at the period end")
        self.a_stop(va(load()), "2027", 4, "suspense not nil at the period end")

    def test_s5_va_2023_runs(self):
        self.assertEqual(case(5), ("none", "exit 0 (2023 unchanged)"))
        p, md, _ = statement_md(va(load()), "2023")
        _, md0, _ = statement_md(load(), "2023")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(md, md0)

    def test_s6_s7_reversals(self):
        self.a_stop(vb(load()), "2024", 6, "reversals clearing not nil at the period end")
        self.a_stop(va(vb(load())), "2024", 7, "suspense and reversals clearing not nil at the period end")

    def test_s8_s9_s10_attestation(self):
        self.a_stop(load(), "2024", 8, "no attestation file given", signers=None)
        self.a_stop(load(), "2024", 9, "no attestation name supplied",
                    signers={"signers": SIGNERS["signers"][:1]})
        blank = json.loads(json.dumps(SIGNERS))
        blank["signers"][1]["name"] = "   "
        self.a_stop(load(), "2024", 10, "no attestation name supplied", signers=blank)

    def test_s11_a1_before_a4(self):
        self.assertEqual(case(11), ("A1", "as S1 (A1 before A4)"))
        self.a_stop(load(), "2027", 1, "suspense not nil at the period end", signers=None)

    def test_s12_books_stop_first(self):
        d = load()
        row(d, "K95-008")["category"] = "rent₦"
        p, ref = self.stopped(d, "2024", env=CP, books_env={**BOOKS_ENV, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual((ref.returncode, p.stdout), (3, ref.stdout))
        self.assertIn(b"Stop: B4\n", p.stdout)
        self.assertIn(b"\xe2\x82\xa6'", p.stdout)


class InputErrors(unittest.TestCase):
    """b5-expected.md section 7, input errors: exit 1, stdout empty, --out not created."""

    def run_err(self, args, tmp, raw=False):
        """stderr is not reconfigured (as books.py), so Windows ends its lines in CRLF; text checks read LF."""
        p = cli(args + ["--out", Path(tmp) / "out"])
        self.assertEqual((p.returncode, p.stdout), (1, b""), p.stderr)
        self.assertFalse((Path(tmp) / "out").exists())
        return p.stderr if raw else p.stderr.decode("utf-8").replace("\r\n", "\n")

    def att(self, tmp, obj, raw=None):
        path = Path(tmp) / "att.json"
        path.write_text(raw if raw is not None else json.dumps(obj), encoding="utf-8")
        return path

    def test_period(self):
        want = re.search(r"`--period 2028` \(`([^`]+)`\)", B5T).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_err([K95, "--period", "2028", "--attestation", self.att(tmp, SIGNERS)], tmp),
                             want + "\n")

    def test_attestation_shapes(self):
        one = SIGNERS["signers"][0]
        bad = [None, {"signers": [{**one, "extra": 1}]},
               {"signers": [{**one, "signer": "P3"}, SIGNERS["signers"][1]]},
               {"signers": [one, one]}, {"signers": [{**one, "supplied_by": ""}]},
               {"signers": [{**one, "date": "26-11-2026"}]}, {"signers": {}}, {"names": []},
               {"signers": [{**one, "name": 5}]}]
        with tempfile.TemporaryDirectory() as tmp:
            for obj in bad:
                path = self.att(tmp, obj, raw="{not json" if obj is None else None)
                err = self.run_err([K95, "--period", "2024", "--attestation", path], tmp)
                self.assertTrue(err.startswith("input error: attestation"), (obj, err))

    def test_signer_not_in_force_comes_before_a1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.att(tmp, {"signers": [{**SIGNERS["signers"][0], "signer": "P3"}]})
            err = self.run_err([K95, "--period", "2027", "--attestation", path], tmp)
            self.assertEqual(err, "input error: attestation: signer P3 is not a partner in force for the period\n")

    def test_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = cli([K95, "--out", Path(tmp) / "out"])
            self.assertEqual(p.returncode, 1)
            p = cli([K95, "--period", "2024"])
            self.assertEqual(p.returncode, 1)

    def test_same_as_books(self):
        with tempfile.TemporaryDirectory() as tmp:
            brace = Path(tmp) / "brace.json"
            brace.write_text("{", encoding="utf-8")
            company = load()
            company["books_profile"]["accounts"][0]["ledger"] = "1500"  # B7: individual-expected.md section 26
            write_json(Path(tmp) / "company.json", company)
            for src in (brace, Path(tmp) / "missing.json", Path(tmp) / "company.json"):
                err = self.run_err([src, "--period", "2024"], tmp, raw=True)
                self.assertEqual(err, books_cli([src]).stderr, src)
                self.assertEqual(books_cli([src]).returncode, 1)

    def test_help(self):
        p = cli(["--help"], env=CP)
        self.assertEqual((p.returncode, p.stderr), (0, b""))
        self.assertTrue(p.stdout.startswith(b"usage: statement_of_accounts.py"))


# ---------- b5-expected-addendum.md ----------

ADT = ADDENDUM.read_text(encoding="utf-8")


def ad(label):
    """Addendum part label (for example "D2."), from its heading to the next "## "."""
    return re.search(rf"^## {re.escape(label)} .*?(?=^## |\Z)", ADT, re.S | re.M).group(0)


def ad_rows(label):
    """The backticked table rows of addendum part label, in order."""
    return re.findall(r"`(\| [^`]+ \|)`", ad(label))


def cells(line):
    return [c.strip() for c in line.strip("|").split("|")]


def vt():
    """b4-expected.md section 5: K95 with the five VT partner entries."""
    d = load()
    t = next(t for t in md_tables(section(B4T, 5)) if t[0][0] == "Partner")
    d["books_profile"]["partners"] = [{"code": r[0], "share": r[1], "from": r[2], "to": None if r[3] == "null" else r[3],
                                       "supplied_by": "synthetic", "date": "2026-11-26"} for r in t[1:]]
    return d


def signers(*codes):
    names = {"P1": "Partner One (synthetic)", "P2": "Partner Two (synthetic)", "P3": "Partner Three (synthetic)"}
    return {"signers": [{"signer": c, "name": names[c], "supplied_by": "synthetic", "date": "2026-11-26"}
                        for c in codes]}


class AddendumVT(unittest.TestCase):
    """Addendum D2: a partner not in force, thirds, current-account rounding lines."""

    def test_2024(self):
        rows = ad_rows("D2.")
        p, md, _ = statement_md(vt(), "2024", signers("P1", "P2"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md_tables(part(md, 4))[1][1:], [cells(rows[0]), cells(rows[1])])
        ca = md_tables(sub(md, "5.4"))[0][1:]
        self.assertEqual(ca[:2], md_tables(sub(BLOCK, "5.4"))[0][1:])
        # B8 (review/b8/b8-expected.md 3.2 R1, ruling 5): P3, not in force and nil, is left out of 5.4 and part 3;
        # this replaces the D2 2024 bullet of the P3 5.4 row (rows[2]).
        self.assertEqual(len(ca), 2)
        self.assertNotIn("| P3 current account |", part(md, 3))
        self.assertIn("| P2 current account | 43,332.14 |\n| **Total equity** | **106,664.28** |", part(md, 3))
        rec = [r for r in md_tables(sub(md, "7.2"))[1][1:] if r[0].startswith("Partner")]
        self.assertEqual(rec, [cells(rows[3]), cells(rows[3].replace("P1", "P2"))])
        with tempfile.TemporaryDirectory() as tmp:
            src, att = Path(tmp) / "in.json", Path(tmp) / "att.json"
            write_json(src, vt())
            att.write_text(json.dumps(signers("P1", "P2", "P3")), encoding="utf-8")
            q = cli([src, "--period", "2024", "--attestation", att, "--out", Path(tmp) / "o"])
        want = re.search(r"is an input error, `([^`]+)`", ad("D2.")).group(1)
        self.assertEqual((q.returncode, q.stderr.decode().replace("\r\n", "\n")), (1, want + "\n"))

    def test_2025_a4_for_p3(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, att, out = Path(tmp) / "in.json", Path(tmp) / "att.json", Path(tmp) / "o"
            write_json(src, vt())
            att.write_text(json.dumps(signers("P1", "P2")), encoding="utf-8")
            q = cli([src, "--period", "2025", "--attestation", att, "--out", out])
            self.assertFalse(out.exists())
        self.assertEqual(q.returncode, 3)
        self.assertIn(b"Stop: A4\n", q.stdout)
        self.assertIn(b"Row or input: partner P3\nDetail: no attestation name supplied\n", q.stdout)

    def test_2025_thirds(self):
        rows = ad_rows("D2.")
        p, md, _ = statement_md(vt(), "2025", signers("P1", "P2", "P3"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md_tables(part(md, 4))[1][1:], [cells(r) for r in rows[4:7]])
        self.assertIn("|\n\nRounding difference (display only, not posted): -0.01\n\n## 5.", md)
        self.assertEqual(md_tables(sub(md, "5.4"))[0][1:], [cells(r) for r in rows[7:10]])
        fp = amounts_by_line(part(md, 3))
        self.assertEqual((fp["P1 current account"], fp["P2 current account"], fp["P3 current account"],
                          fp["Rounding difference (display only, not posted)"], fp["Total equity"]),
                         ("46,648.81", "51,648.81", "8,316.67", "-0.01", "131,614.28"))
        self.assertEqual([r[0] for r in md_tables(sub(md, "7.3"))[0][1:]], ["Partner P1", "Partner P2", "Partner P3"])

    def test_2026_rounding_cells(self):
        rows = ad_rows("D2.")
        p, md, _ = statement_md(vt(), "2026", signers("P1", "P2", "P3"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md_tables(sub(md, "5.4"))[0][1:], [cells(r) for r in rows[11:14]])

    def test_2024_p3_posted_before_joining(self):            # B8: review/b8/b8-expected-addendum-4.md R6
        add4 = next(p for p in (HERE / "b8-expected-addendum-4.md", HERE / "hand" / "b8-expected-addendum-4.md")
                    if p.is_file())
        self.assertEqual(hashlib.sha256(add4.read_bytes()).hexdigest(),
                         "6a49ba73e399edf67b28d7a70be2ad09e009fec08aa1cabf12da35f1ca88affa")
        d = vt()
        row(d, "K95-115")["counterparty"] = "P3"
        p, md, _ = statement_md(d, "2024", signers("P1", "P2"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("| P3 | 0.00 | not in force | 15,000.00 | none | -15,000.00 | none |", sub(md, "5.4"))
        self.assertIn("| P2 current account | 58,332.14 |\n| P3 current account | -15,000.00 |\n"
                      "| **Total equity** | **106,664.28** |", part(md, 3))


class AddendumOther(unittest.TestCase):
    """Addendum D3 to D6."""

    def test_d3_held_balance_no_row(self):
        d = load()
        r = row(d, "K95-201")
        r["category"], r["counterparty"] = "funds_held_in", "FAM1"
        rows = ad_rows("D3.")
        for period, want in (("2025", rows[0]), ("2026", rows[1])):
            p, md, js = statement_md(d, period)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(md_tables(sub(md, "5.3"))[0][1:], [cells(want)], period)
        self.assertEqual(json.loads(js)["notes"]["family"][0]["rows"], [])

    def profile_d4(self):
        d = load()
        prof = d["books_profile"]
        extra = dict(supplied_by="synthetic", date="2026-11-26")
        prof["loans"].append({"id": "L2", "lender": "LND1", "ledger": "2102", "principal": 10000,
                              "received_on": "2026-03-01", "repayments": [], **extra})
        prof["accounts"].append({"code": "BK3", "ledger": "1030", "name": "Savings account (synthetic)",
                                 "opened": "2025-06-01", "opening_balance": 5000, **extra})
        prof["assets"].append({"id": "FA2", "description": "Spinning wheel (synthetic)", "cost": 20000,
                               "row_id": "K95-351", "bought_on": "2026-03-01", **extra})
        return d, prof

    def test_d4_items_after_the_period_end(self):
        self.assertIn('"id": "L2", "lender": "LND1", "ledger": "2102", "principal": 10000', ADT)
        d, prof = self.profile_d4()
        result = books.run(load())
        import datetime as dt
        out = {}
        for i, label in enumerate(("2023", "2024", "2025", "2026", "2027")):
            per = result["periods"][i]
            start, end = dt.date.fromisoformat(per["start"]), dt.date.fromisoformat(per["end"])
            out[label] = (soa.loan_schedule(prof, per, end)[0], soa.bank_statements(prof, d["rows"], start, end),
                          soa.profile_records(prof, d["rows"], start, end))
        loans, banks, recs = out["2024"]
        self.assertEqual([x["loan"] for x in loans], ["L1"])
        self.assertEqual([x["account"] for x in banks], ["BK1", "BK2"])
        self.assertEqual([r["record"] for r in recs if r["record"] in ("Loan L2", "Asset FA2")], [])
        loans, banks, _ = out["2025"]
        self.assertEqual([x["loan"] for x in loans], ["L1"])
        self.assertEqual((banks[-1]["account"], banks[-1]["rows"], banks[-1]["first_row"], banks[-1]["last_row"],
                          banks[-1]["closing_statement_balance"]["text"]), ("BK3", 0, None, None, "5,000.00"))
        loans, _, recs = out["2026"]
        self.assertEqual([x["loan"] for x in loans], ["L1", "L2"])
        self.assertEqual([loans[1][k]["text"] for k in ("at_start", "received", "principal_repaid", "interest_paid",
                                                        "at_end")], ["0.00"] * 5)
        names = [r["record"] for r in recs]
        self.assertEqual(names[names.index("Loan L1") + 1], "Loan L2")
        self.assertEqual(names[names.index("Asset FA1") + 1], "Asset FA2")
        by = {r["record"]: r["detail"] for r in recs}
        for want in re.findall(r"`((?:Loan L2|Asset FA2) \| [^`]+)`", ad("D4.")):
            rec, detail = [c.strip() for c in want.split("|")]
            self.assertEqual(by[rec], detail)

    def test_d5_opening_debts(self):
        import datetime as dt
        k92 = load(INPUTS / "K92-run-a.json")
        want = [r for r in md_tables(ad("D5."))[0][1:]]
        recs = soa.profile_records(k92["books_profile"], k92["rows"], dt.date(2024, 3, 1), dt.date(2024, 12, 31))
        got = [[r["record"], r["detail"], r["supplied_by"], r["date"]] for r in recs]
        i = got.index(want[0])
        self.assertEqual(got[i:i + 5], want)

    def test_d6_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = cli([K95, "--period", "2024", "--attestation", Path(tmp) / "none.json", "--out", Path(tmp) / "o"])
            self.assertEqual((p.returncode, p.stdout), (1, b""))
            self.assertTrue(p.stderr.startswith(b"input error: attestation: cannot read"), p.stderr)
            self.assertFalse((Path(tmp) / "o").exists())
        name = re.search(r"signer P1's name `([^`]+)`", ad("D6.")).group(1)
        s = signers("P1", "P2")
        s["signers"][0]["name"] = name
        p, md, js = statement_md(load(), "2024", s)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("\n" + re.search(r"7\.3 holds `([^`]+)`", ad("D6.")).group(1) + "\n", md)
        self.assertIn(f'"name": "{name}"'.encode("utf-8"), js.encode("utf-8"))
        self.assertIn(b"\xe1\xbb\x8c", js.encode("utf-8"))
        self.assertNotIn("\\u1ecc", js)
        with tempfile.TemporaryDirectory() as tmp:
            att = Path(tmp) / "att.json"
            att.write_text(json.dumps(SIGNERS), encoding="utf-8")
            out = Path(tmp) / "n1" / "n2" / "out"
            p = cli([K95, "--period", "2024", "--attestation", att, "--out", out])
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual((out / "statement-of-accounts.md").read_text(encoding="utf-8"), BLOCK)
            self.assertTrue((out / "statement-of-accounts.json").is_file())


# ---------- b5-expected-addendum-2.md ----------

AD2 = ADDENDUM2.read_text(encoding="utf-8")
BLOCK2 = re.findall(r"```markdown\n(.*?)```", AD2, re.S)[0]
SIGNERS2 = json.loads(re.findall(r"```json\n(.*?)```", AD2, re.S)[0])
K92A, K92B = INPUTS / "K92-run-a.json", INPUTS / "K92-run-b.json"


def ad2(label):
    """Addendum 2 part label (for example "E3."), from its heading to the next "## " outside a block."""
    return re.search(rf"^## {re.escape(label)} .*?(?=^## E\d+\. |\Z)", AD2, re.S | re.M).group(0)


def ad2_rows(label):
    return re.findall(r"`(\| [^`]+ \|)`", ad2(label))


def ad2_bullets(label):
    return re.findall(r"^`(- [^`]+)`$", ad2(label), re.M)


def bullets(md, label):
    return [x for x in sub(md, label).splitlines() if x.startswith("- ")]


def debts_table(md):
    """The part 3 opening-debts table body, or None."""
    p3 = part(md, 3)
    if "\nOpening debts owed:\n" not in p3:
        return None
    return md_tables(p3.split("\nOpening debts owed:\n")[1])[0][1:]


def books_period(d, label):
    result = books.run(d)
    return next(p for p in result["periods"] if p["period"] == label)


def vl():
    """Addendum 2, E5: K92 run B with loan L1 from LND1 (K92-101 received, K92-104 repaid with interest)."""
    d = load(K92B)
    prof = d["books_profile"]
    extra = dict(supplied_by="synthetic", date="2026-11-26")
    prof["counterparties"].append({"code": "LND1", "role": "lender", **extra})
    prof["loans"] = [{"id": "L1", "lender": "LND1", "ledger": "2101", "principal": 60000, "received_on": "2025-02-03",
                      "repayments": [{"row_id": "K92-104", "interest": 1000}], **extra}]
    for rid, cat in (("K92-101", "loan_received"), ("K92-104", "loan_repayment")):
        row(d, rid)["category"], row(d, rid)["counterparty"] = cat, "LND1"
    return d


class Addendum2K92B(unittest.TestCase):
    """Addendum 2, E1 to E3: K92 run B, the statement with opening debts."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        att = t / "att.json"
        att.write_text(json.dumps(SIGNERS2), encoding="utf-8")
        cls.out = t / "a"
        cls.runs = [cli([K92B, "--period", "2024", "--attestation", att, "--out", t / name]) for name in ("a", "b")]
        cls.files = [((t / n / "statement-of-accounts.md").read_bytes(), (t / n / "statement-of-accounts.json").read_bytes())
                     for n in ("a", "b")]
        cls.st = soa.run(load(K92B), "2024", SIGNERS2["signers"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_2024_whole_file_and_stdout(self):
        self.assertEqual(self.runs[0].returncode, 0, self.runs[0].stderr)
        self.assertEqual(self.files[0][0].decode("utf-8"), BLOCK2)
        self.assertEqual(self.files[0], self.files[1])
        summary = re.search(r"^Summary line on stdout: `([^`]+)`", AD2, re.M).group(1)
        want = "".join(x + "\n" for x in (books.STATUS_LINE, f"Wrote {self.out / 'statement-of-accounts.md'}",
                                          f"Wrote {self.out / 'statement-of-accounts.json'}", summary))
        self.assertEqual(self.runs[0].stdout, want.encode("utf-8"))

    def test_2024_json(self):
        st = self.st
        self.assertEqual(self.files[0][1], (json.dumps(st, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        keys = re.findall(r"`([a-z_]+)`", re.search(r"Top-level keys in this order:\n\n(.*?)\n", B5T).group(1))
        keys.insert(keys.index("loan_schedule") + 1, "opening_debts")
        self.assertEqual(list(st), keys)
        self.assertEqual(list(st["notes"]), ["basis", "flags", "loans", "opening_debts", "family", "gifts",
                                             "gifts_held", "current_accounts"])
        self.assertEqual((st["loan_schedule"], st["notes"]["loans"]), ([], []))
        self.assertEqual([list(x) for x in st["opening_debts"]],
                         [["debt", "counterparty", "basis", "owner_estimate", "account", "at_start", "repaid",
                           "interest_paid", "at_end"]] * 5)
        self.assertEqual([x["account"] for x in st["opening_debts"]], ["2111", "2112", "2113", "2500:SUP1", "2114"])
        self.assertEqual([x["owner_estimate"] for x in st["opening_debts"]],
                         [None] * 4 + [{"text": "15,000.00", "exact": "15000"}])
        self.assertEqual([list(x) for x in st["notes"]["opening_debts"]], [["debt", "counterparty", "rows"]] * 5)
        d = load(K92B)
        result = books.run(d)
        b3 = books_report.report(d, d["books_profile"], result)["periods"][0]
        self.assertEqual(st["financial_position"], b3["financial_position"])

    def test_2025_table_and_note(self):
        p, md, _ = statement_md(load(K92B), "2025", SIGNERS2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(debts_table(md), [cells(r) for r in ad2_rows("E3.")])
        self.assertEqual(bullets(md, "5.2"), ad2_bullets("E3."))
        self.assertNotIn("No loans.", md)

    def test_e4_run_a_by_function(self):
        d = load(K92A)
        rows = ad2_rows("E4.")
        result = books.run(d)
        for i, want in ((0, rows[:5]), (1, rows[5:])):
            got, notes = soa.debt_schedule(d["books_profile"], result["periods"][i])
            self.assertEqual(soa.debt_cells(got), [cells(r) for r in want], i)
            self.assertEqual(got[4]["account"], "2600:CHR1")
            self.assertEqual(notes[4]["rows"], [["K92-006"], ["K92-102"]][i])
        p, _, _ = statement_md(d, "2024", SIGNERS2)
        self.assertEqual(p.returncode, 3)
        self.assertIn(b"Stop: A1\n", p.stdout)


class Addendum2Variants(unittest.TestCase):
    """Addendum 2, E5 to E9."""

    def test_e5_vl_2025(self):
        p, md, _ = statement_md(vl(), "2025", SIGNERS2)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = ad2_rows("E5.")
        self.assertEqual(md_tables(part(md, 3).split("\nLoans owed (lender schedule):\n")[1])[0][1:],
                         [cells(rows[0])])
        self.assertEqual(debts_table(md)[1], cells(rows[1]))
        self.assertEqual(bullets(md, "5.2"), ad2_bullets("E5."))

    def test_e5_vl_2024(self):
        p, md, _ = statement_md(vl(), "2024", SIGNERS2)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("Loans owed (lender schedule):", md)
        self.assertNotIn("No loans.", md)
        self.assertEqual(debts_table(md), debts_table(BLOCK2))
        self.assertEqual(sub(md, "5.2"), sub(BLOCK2, "5.2"))

    def test_e6_vo_other_income_heading(self):
        d = load(K92B)
        row(d, "K92-101")["category"] = "refund_unmatched"
        p, md, _ = statement_md(d, "2025", SIGNERS2)
        self.assertEqual(p.returncode, 0, p.stderr)
        want_head = re.search(r"part 4's heading is `([^`]+)`", ad2("E6.")).group(1)
        self.assertIn("\n" + want_head + "\n", md)
        self.assertEqual(md_tables(part(md, 4))[0][1:4], [cells(r) for r in ad2_rows("E6.")])

    def test_e7_vg_gift_order(self):
        d = load()
        d["books_profile"]["counterparties"].append({"code": "GFT2", "role": "gift_giver", "supplied_by": "synthetic",
                                                     "date": "2026-11-26"})
        for rid in ("K95-103", "K95-113"):
            row(d, rid)["category"], row(d, rid)["counterparty"] = "gift_received", "GFT2"
        p, md, _ = statement_md(d, "2024")
        self.assertEqual(p.returncode, 0, p.stderr)
        gifts = next(t for t in md_tables(sub(md, "5.3")) if t[0][0] == "Gift giver")
        self.assertEqual(gifts[1:], [cells(r) for r in ad2_rows("E7.")])
        held = re.search(r"Then `(Gifts held [^`]+)`", ad2("E7.")).group(1)
        self.assertIn("\n" + held + "\n", md)

    def test_e8_k95_2025_records(self):
        p, md, _ = statement_md(load(), "2025")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(md_tables(sub(md, "7.2"))[1][1:], [cells(r) for r in ad2_rows("E8.")])
        self.assertNotIn("Adjustment K95-107", md)

    def test_e9_attestation_faults(self):
        one = SIGNERS["signers"][0]
        changes = [{"signer": ["P1"]}, {"signer": {"code": "P1"}}, {"signer": "  "}, {"date": "2026-02-30"},
                   {"supplied_by": "   "}]
        want = [r[1].strip("`") for r in md_tables(ad2("E9."))[0][1:]]
        self.assertEqual(len(want), len(changes))
        for change, msg in zip(changes, want):
            with tempfile.TemporaryDirectory() as tmp:
                att = Path(tmp) / "att.json"
                att.write_text(json.dumps({"signers": [{**one, **change}, SIGNERS["signers"][1]]}), encoding="utf-8")
                p = cli([K95, "--period", "2024", "--attestation", att, "--out", Path(tmp) / "out"])
                self.assertEqual((p.returncode, p.stdout), (1, b""), change)
                self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n"), msg + "\n", change)
                self.assertFalse((Path(tmp) / "out").exists())

    def test_e9_date_format_checked_first(self):
        """E9: YYYY-MM-DD first (b5-expected.md 2.2); fromisoformat alone would take 20261126."""
        stays = re.search(r"the message stays `([^`]+)`", ad2("E9.")).group(1)
        one = SIGNERS["signers"][0]
        for value in ("20261126", "26-11-2026"):
            with tempfile.TemporaryDirectory() as tmp:
                att = Path(tmp) / "att.json"
                att.write_text(json.dumps({"signers": [{**one, "date": value}, SIGNERS["signers"][1]]}), encoding="utf-8")
                p = cli([K95, "--period", "2024", "--attestation", att, "--out", Path(tmp) / "out"])
                self.assertEqual((p.returncode, p.stdout), (1, b""), value)
                self.assertEqual(p.stderr.decode("utf-8").replace("\r\n", "\n"),
                                 f"input error: attestation: signers[0].date {stays}\n", value)


class Addendum3(unittest.TestCase):
    """Addendum 3, F1: three gift givers, first-row order neither ascending nor descending by code."""

    def test_f1_vg3_gift_order(self):
        ad3 = ADDENDUM3.read_text(encoding="utf-8")
        d = load()
        for code in ("GFT2", "GFT3"):
            d["books_profile"]["counterparties"].append({"code": code, "role": "gift_giver",
                                                         "supplied_by": "synthetic", "date": "2026-11-26"})
        for rid, code in (("K95-103", "GFT2"), ("K95-113", "GFT3")):
            row(d, rid)["category"], row(d, rid)["counterparty"] = "gift_received", code
        p, md, _ = statement_md(d, "2024")
        self.assertEqual(p.returncode, 0, p.stderr)
        gifts = next(t for t in md_tables(sub(md, "5.3")) if t[0][0] == "Gift giver")
        self.assertEqual(gifts[1:], [cells(r) for r in re.findall(r"`(\| [^`]+ \|)`", ad3)])
        held = re.search(r"Then `(Gifts held [^`]+)`", ad3).group(1)
        self.assertIn("\n" + held + "\n", md)


if __name__ == "__main__":
    unittest.main()
