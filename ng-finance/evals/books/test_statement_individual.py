"""B7 tests: the individual statement of accounts (statement_of_accounts.py) for K93.

Expected values are read from the hand files (sha256 pinned below):

    individual-expected.md            sections 16, 23.1, 23.4 to 23.6 and 24.4
    individual-expected-addendum.md   P1.4 to P1.6 (a personal loan in the statement), P3, P5 (F11 in 5.1)
    individual-expected-addendum-3.md R5 to R9 (WD, WQ, WX, WG, WA in the statement)
    individual-expected-addendum-4.md T2 (case WS6: a wrong signer in a period that would also stop A1)

    python -B test_statement_individual.py   # BOOKS_DIR=<folder> picks the scripts under test
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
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
import statement_of_accounts as soa  # noqa: E402
from money import load_json  # noqa: E402

HAND = next(p for p in (HERE / "individual-expected.md", HERE / "hand" / "individual-expected.md") if p.is_file())
AD1 = HAND.with_name("individual-expected-addendum.md")
AD3 = HAND.with_name("individual-expected-addendum-3.md")
AD4 = HAND.with_name("individual-expected-addendum-4.md")
K93 = next(p for p in (HERE / "K93-books-individual.json", HERE / "inputs" / "K93-books-individual.json")
           if p.is_file())
PINS = {
    HAND: "6d151d5086d1f0b8f010dddb4ae0b32e35412eb4cfd2c799c2386ac5bc9a50c2",
    AD1: "adf876071927c66996dc4a9101a77d023df90fa279a8bb049d5a784933587ff5",
    AD3: "b96302c01d3c3f9afc878de8a227d694b0d5156dfc4ff9eb88cdbf4c575d2054",
    AD4: "05f6b037c882cfb80ae35ebc053c097750a8f3b3ed29460aa7aa341d06aa6845",
    K93: "a2c4423c1db2e2dd22cad60c3d986931062d0b3232e5d2b8ba30bcead458b443",
}
HT = HAND.read_text(encoding="utf-8")
A1T = AD1.read_text(encoding="utf-8")
A3T = AD3.read_text(encoding="utf-8")
A4T = AD4.read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}
ATTEST = re.search(r"### 23\.1 .*?```json\n(.*?)\n```", HT, re.S).group(1)
F10 = ("- F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), 25,000.10 for 2025-01-01 to "
       "2025-12-31, for the accountant\n")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expected_2025():
    """23.4 with addendum P5: one more 5.1 bullet after F10."""
    block = re.search(r"### 23\.4 .*?```markdown\n(.*?)```", HT, re.S).group(1)
    f11 = re.search(r"```\n(- F11: [^\n]+\n)```", A1T).group(1)
    assert block.count(F10) == 1
    return block.replace(F10, F10 + f11)


def load():
    return load_json(K93.read_text(encoding="utf-8"))


def cli(args, env=ENV):
    return subprocess.run([sys.executable, "-B", str(TARGET / "statement_of_accounts.py"), *map(str, args)],
                          capture_output=True, env=env)


def write(path, obj):
    Path(path).write_text(json.dumps(obj, default=str), encoding="utf-8")
    return path


def signers():
    return json.loads(ATTEST)["signers"]


def statement(d, label="2025"):
    result = books.run(d)
    return soa.statement(d, d["books_profile"], result, label, signers())


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, digest in PINS.items():
            self.assertEqual(sha(path), digest, path)

    def test_target(self):
        self.assertEqual(Path(soa.__file__).resolve().parent, TARGET)


class Statement2025(unittest.TestCase):
    def test_byte_for_byte(self):                            # 23.4 with P5, UTF-8 and cp1252, two runs identical
        want = expected_2025().encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            att = Path(tmp) / "att.json"
            att.write_text(ATTEST, encoding="utf-8")
            files = []
            for n, env in ((1, ENV), (2, CP)):
                out = Path(tmp) / str(n)
                p = cli([K93, "--period", "2025", "--attestation", att, "--out", out], env=env)
                self.assertEqual((p.returncode, p.stderr), (0, b""))
                lines = p.stdout.decode("utf-8").split("\n")
                self.assertEqual(lines[0], books.STATUS_LINE)
                self.assertEqual(lines[3], re.search(r"Summary line on stdout: `([^`]+)`", HT).group(1))
                self.assertNotIn(b"\r\n", p.stdout)
                files.append(((out / "statement-of-accounts.md").read_bytes(),
                              (out / "statement-of-accounts.json").read_bytes()))
            self.assertEqual(files[0][0], want)
            self.assertEqual(files[0], files[1])

    def test_json_keys(self):                                # 23.5
        st = statement(load())
        self.assertEqual(list(st), ["status_line", "statement_status", "client_code", "client_name", "entity", "period",
                                    "policies", "financial_position", "loan_schedule", "income_heading",
                                    "profit_and_loss", "income_by_source", "result_carried", "notes", "cash_flow",
                                    "supporting", "attestation"])
        self.assertEqual(list(st["income_by_source"]), ["business", "sources", "total"])
        self.assertEqual([list(x) for x in st["income_by_source"]["sources"]],
                         [["kind", "counterparty", "item", "detail", "amount"]] * 2)
        self.assertEqual([x["kind"] for x in st["income_by_source"]["sources"]], ["partnership_share", "dividend"])
        self.assertEqual(list(st["notes"]), ["basis", "flags", "loans", "personal_loans", "family", "gifts",
                                             "gifts_given", "gifts_held", "family_support_held", "owner_capital",
                                             "partnerships", "dividends"])
        self.assertEqual(list(st["supporting"]), ["lines", "bank_statements", "profile_records"])
        self.assertEqual([(s["signer"], s["role"]) for s in st["attestation"]["signers"]], [("taxpayer", "taxpayer")])
        self.assertIs(st["attestation"]["signed"], False)
        self.assertNotIn("partner_shares", st)
        self.assertEqual(st["result_carried"]["text"], "104,450.65")

    def test_owner_capital_and_partnership_rows(self):       # 16 (2025 rows)
        st = statement(load())
        oc = st["notes"]["owner_capital"]
        self.assertEqual([oc[k]["text"] for k in ("opening", "capital_introduced", "result", "drawings", "closing")],
                         ["146,900.75", "0.00", "104,450.65", "40,000.00", "211,351.40"])
        self.assertEqual((oc["gifts_given"]["text"], oc["gifts_given_rows"]), ("5,000.00", ["K93-153"]))
        pt = st["notes"]["partnerships"][0]
        self.assertEqual((pt["share_items"], pt["rows"]), (["PS2"], ["K93-109"]))


class Stops(unittest.TestCase):
    def test_2024_a1(self):                                  # 23.6
        want = re.search(r"### 23\.6 .*?```\n(.*?)```", HT, re.S).group(1).encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            att = write(Path(tmp) / "att.json", json.loads(ATTEST))
            p = cli([K93, "--period", "2024", "--attestation", att, "--out", Path(tmp) / "o"], env=CP)
            self.assertEqual((p.returncode, p.stdout), (3, want))
            self.assertFalse((Path(tmp) / "o").exists())

    def test_ws_cases(self):                                 # 24.4
        rows = {r.split("|")[1].strip(): r for r in sub_rows("24.4 Statement cases")}
        one = signers()[0]
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            cases = {
                "WS2": [K93, "--period", "2025"],
                "WS3": [K93, "--period", "2025", "--attestation", write(t / "a3.json", {"signers": [{**one, "name": " "}]})],
                "WS4": [K93, "--period", "2025", "--attestation",
                        write(t / "a4.json", {"signers": [{**one, "signer": "P2"}]})],
                "WS5": [K93, "--period", "2025", "--attestation", write(t / "a5.json", {"signers": [one]}),
                        "--tax-tests", write(t / "tax.json", {"header": {}, "lines": []})],
            }
            for case, args in cases.items():
                with self.subTest(case=case):
                    p = cli(args + ["--out", t / case])
                    cell = rows[case]
                    if "A4" in cell:
                        lines = p.stdout.decode("utf-8").splitlines()
                        self.assertEqual(p.returncode, 3)
                        self.assertEqual(lines[1:5], ["Stop: A4", f"Reason: {soa.A_REASONS['A4']}",
                                                      f"Row or input: {re.search(r'ref `([^`]+)`', cell).group(1)}",
                                                      f"Detail: {re.search(r'detail `([^`]+)`', cell).group(1)}"])
                    else:
                        self.assertEqual((p.returncode, p.stdout), (1, b""))
                        self.assertEqual(p.stderr.decode().strip(), re.search(r"stderr `([^`]+)`", cell).group(1))
                    self.assertFalse((t / case).exists())


def sub_rows(label):
    text = re.search(rf"^#+ {re.escape(label)}.*?(?=^#+ |\Z)", HT, re.S | re.M).group(0)
    return [l for l in text.splitlines() if l.startswith("| WS")]


class PersonalLoan(unittest.TestCase):                       # addendum P1.4 to P1.6 and P3
    def wp(self):
        d = load()
        d["books_profile"]["loans"][0]["purpose"] = "personal"
        return d

    def test_wp_2025_two_places(self):                       # P3: differs from 23.4 with P5 in two places only
        md = soa.markdown(statement(self.wp()))
        want = expected_2025()
        policy = re.search(r"policy item 4 reads `([^`]+)`", A1T).group(1)
        note = re.search(r"note 5\.2 reads:\n\n```\n(.*?)```", A1T, re.S).group(1)
        old_policy = next(l for l in want.splitlines() if l.startswith("- Loans received are liabilities"))
        old_note = re.search(r"(- L1 \(LND1\): rows in the period K93-105\n- F1: [^\n]+\n)", want).group(1)
        self.assertEqual(md, want.replace(old_policy, f"- {policy}").replace(old_note, note))
        self.assertEqual(soa.markdown(statement(load())), want)

    def test_schedule_counts_personal_interest(self):        # P1.4, on 2024 with K93-013 settled by an adjustment
        rows = [r for r in HT.split("Loan L1 (LND1), principal 100,000.00")[1].splitlines() if r.startswith("| 2024")]
        cells = [c.strip() for c in rows[0].strip("|").split("|")]
        want = [cells[1], cells[2].split()[0], cells[3].split()[0], cells[4].split()[0], cells[5]]
        for d in (load(), self.wp()):
            d["books_profile"]["adjustments"] = [{"row_id": "K93-013", "category": "customer_income",
                                                  "counterparty": "CUS2", "reason": "test (synthetic)",
                                                  "supplied_by": "synthetic", "date": "2026-11-27"}]
            x = statement(d, "2024")["loan_schedule"][0]
            self.assertEqual([x[k]["text"] for k in ("at_start", "received", "principal_repaid", "interest_paid",
                                                     "at_end")], want)


class Variants(unittest.TestCase):
    def test_wl_statement(self):                             # 24.2 in the statement
        d = load()
        d["books_profile"]["partnership_shares"][1]["amount"] = Decimal("-25000.1")
        md = soa.markdown(statement(d))
        self.assertIn("| Partnership PTN1: drawn ahead of share | 8,749.85 |", md)
        self.assertIn("| Share of partnership profit: PTN1, partner P2, 2025-01-01 to 2025-12-31 | -25,000.10 |", md)
        self.assertIn("| **Total income from all sources** | **54,450.45** |", md)
        self.assertIn("| PTN1 | 26,250.25 | -25,000.10 | 10,000.00 | -8,749.85 | PS2 | K93-109 |", md)

    def test_no_share_no_dividend(self):                     # 23.3: the basis sentence, 5.5 items, 5.6 text
        d = load()
        d["books_profile"]["partnership_shares"].pop()
        r = next(x for x in d["rows"] if x["id"] == "K93-104")
        r.update(category="customer_income", counterparty="CUS1")
        md = soa.markdown(statement(d))
        self.assertNotIn("brought in with no bank row (note 5.5)", md)
        self.assertIn("| PTN1 | 26,250.25 | 0.00 | 10,000.00 | 16,250.25 | none | K93-109 |", md)
        self.assertIn("### 5.6 Dividends received\n\nNo dividends received.\n", md)
        self.assertNotIn("Dividends received: DIV1", md)
        self.assertNotIn("Partnership share PS2", md)

    def test_wh_statement_2024_stops(self):                  # 24.3: still A1 in 2024
        d = load()
        next(x for x in d["rows"] if x["id"] == "K93-053")["category"] = "funds_held_out"
        with self.assertRaises(soa.StatementStop) as ctx:
            statement(d, "2024")
        self.assertEqual((ctx.exception.code, ctx.exception.ref), ("A1", "2024: 2300 rows K93-013"))


def r_section(label):
    return re.search(rf"^## {re.escape(label)}.*?(?=^## |\Z)", A3T, re.S | re.M).group(0)


def quoted_rows(text):
    return re.findall(r"`(\| [^`]+ \|)`", text)


def settled(d):
    d["books_profile"]["adjustments"] = [json.loads(re.search(r"`adjustments` gains `(\{[^`]+\})`",
                                                              r_section("R9.")).group(1))]


class Addendum3(unittest.TestCase):
    def test_wd(self):                                       # R5
        d = load()
        for rid, change in (("K93-152", {"category": "drawings", "counterparty": None}),
                            ("K93-107", {"category": "purchases"}), ("K93-154", {"category": "purchases"})):
            next(x for x in d["rows"] if x["id"] == rid).update(change)
        md = soa.markdown(statement(d))
        self.assertIn(quoted_rows(r_section("R5."))[0], md.splitlines())
        self.assertNotIn("Family support received held in equity", md)

    def test_wq(self):                                       # R6
        d = load()
        d["books_profile"]["counterparties"].insert(5, {"code": "PTN2", "role": "partnership",
                                                         "supplied_by": "synthetic", "date": "2026-11-27"})
        st = statement(d)
        self.assertEqual([x["partnership"] for x in st["notes"]["partnerships"]], ["PTN1"])
        self.assertIn("| Partnership PTN2: share not yet drawn | 0.00 |", soa.markdown(st))

    def test_wx(self):                                       # R7
        d = load()
        p = d["books_profile"]
        del p["partnership_shares"]
        p["counterparties"] = [c for c in p["counterparties"] if c["code"] != "PTN1"]
        for x in d["rows"]:
            if x["id"] in ("K93-012", "K93-109"):
                x.update(category="customer_income", counterparty="CUS1")
        md = soa.markdown(statement(d))
        self.assertIn("### 5.5 Partnership shares\n\nNo partnership shares in the period.\n", md)
        self.assertIn("each account's ledger balance equals its statement balance at every month end of the books.\n", md)
        for absent in ("brought in with no bank row (note 5.5)", "| Partnership share", "Share of partnership profit"):
            self.assertNotIn(absent, md)

    def test_wg(self):                                       # R8
        d = load()
        next(x for x in d["rows"] if x["id"] == "K93-153")["counterparty"] = None
        self.assertIn(quoted_rows(r_section("R8."))[0], soa.markdown(statement(d)).splitlines())

    def test_wa_2024(self):                                  # R9
        text = r_section("R9.")
        for purpose in ("business", "personal"):
            d = load()
            settled(d)
            d["books_profile"]["loans"][0]["purpose"] = purpose
            st = statement(d, "2024")
            self.assertEqual(st["loan_schedule"][0]["interest_paid"]["text"], "1,250.00")   # both purposes (R9)
            if purpose == "personal":
                continue
            md = soa.markdown(st).splitlines()
            for line in quoted_rows(text):
                self.assertIn(line, md, line)
            self.assertIn("Gifts held in equity at the period end: 15,000.00.", md)
            self.assertIn("No dividends received.", md)
            self.assertFalse(any(l.startswith("Family support received held in equity") for l in md))
            self.assertEqual(st["income_by_source"]["total"]["text"], "139,900.75")
        d = load()
        settled(d)
        st = statement(d, "2024")
        self.assertEqual((st["profit_and_loss"]["profit"]["text"], st["notes"]["owner_capital"]["closing"]["text"]),
                         ("93,650.50", "164,900.75"))
        self.assertIn("profit 93,650.50", text)


class Addendum4(unittest.TestCase):
    def test_ws6_signer_before_a1(self):                     # T2
        row = next(l for l in A4T.splitlines() if l.startswith("| WS6 |"))
        self.assertIn("`--period 2024`, signer `P2`", row)
        want = re.search(r"stderr `([^`]+)`", row).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            att = write(Path(tmp) / "att.json", {"signers": [{**signers()[0], "signer": "P2"}]})
            p = cli([K93, "--period", "2024", "--attestation", att, "--out", Path(tmp) / "o"])
            self.assertEqual((p.returncode, p.stdout, p.stderr.decode().strip()), (1, b"", want))
            self.assertFalse((Path(tmp) / "o").exists())


if __name__ == "__main__":
    unittest.main()
