"""B2 tests: every books.py stop by code, reason, ref and detail, the stop
order, and the command line (exit 0, 3 and 1).

Each case is one invented change to K95, made in memory (temporary files only
for the command-line tests). Expected code, ref and detail are read from
stops-expected.md (sha256 pinned below); each Reason line must be the final
wording of books-expected.md section 5 (B4 and B7 as amended in stops-expected-r1.md,
then in opening-expected.md section 9.2 for job B2b, sha256 pinned below),
without markdown backticks.

    python -B test_books_stops.py          # BOOKS_DIR=<folder> picks the books.py under test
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
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
DEFAULT = HERE if (HERE / "books.py").is_file() else PLUGIN / "scripts"
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
from books_profile import BooksStop  # noqa: E402
from money import load_json  # noqa: E402

FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
HAND = PLUGIN / "evals" / "books" / "hand" / "books-expected.md"
STOPS = next(p for p in (HERE / "stops-expected.md", HERE / "hand" / "stops-expected.md") if p.is_file())
STOPS_SHA256 = "88b1f9a2a45b2ff43013859bc37e1b48dc8b41aab401168310d105bf978b8226"
OPENING = next(p for p in (HERE / "opening-expected.md", HERE / "hand" / "opening-expected.md") if p.is_file())
OPENING_SHA256 = "8583e7b089643512289a52431c97060e664440de9870988b6f56470ee92546f7"
CODES = [f"B{n}" for n in range(1, 12)]


def k95():
    return load_json(FIXTURE.read_text(encoding="utf-8"))


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def bp(d):
    return d["books_profile"]


def cp(d, code):
    return next(c for c in bp(d)["counterparties"] if c["code"] == code)


def dumps(obj):
    """JSON text with Decimals written as plain numbers (never floats)."""
    text = json.dumps(obj, default=lambda x: f"@@{x}@@", ensure_ascii=False)
    return re.sub(r'"@@(-?[0-9.]+)@@"', r"\1", text)


def s23(d):
    bp(d)["partners"][0]["to"] = "2026-06-30"
    bp(d)["partners"][1]["to"] = "2026-06-30"


def s24(d):
    s23(d)
    bp(d)["partners"][2]["from"] = "2026-07-01"
    bp(d)["partners"][3]["from"] = "2026-07-01"


def s51(d):
    row(d, "K95-013")["balance"] = Decimal("62407.50")


def s52(d):
    s51(d)
    row(d, "K95-052")["balance"] = Decimal("17500.01")


def s39(d):
    bp(d)["loans"].append({"id": "L2", "lender": "LND1", "ledger": "2102", "principal": 250000,
                           "received_on": "2023-05-31", "repayments": [], "supplied_by": "synthetic",
                           "date": "2026-11-05"})


def set_row(rid, **kw):
    def f(d):
        row(d, rid).update(kw)
    return f


def set_bp(path, value):
    def f(d):
        node = bp(d)
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
    return f


CHANGES = {
    "S01": lambda d: d.pop("books_profile"),
    "S02": set_bp(["loans", 0, "rate"], "10%"),
    "S03": lambda d: bp(d)["accounts"][1].pop("supplied_by"),
    "S04": set_bp(["entity", "value"], "trust"),
    "S05": set_bp(["assets", 0, "cost"], Decimal("180000.005")),
    "S06": set_row("K95-005", debit=Decimal("40000.001")),
    "S07": set_row("K95-020", credit=-3200),
    "S08": set_row("K95-055", balance=Decimal("-5249.75")),
    "S09": set_row("K95-004", credit=50),
    "S10": set_row("K95-004", debit=0),
    "S11": set_row("K95-052", id="K95-051"),
    "S12": set_row("K95-052", account="BK3"),
    "S13": set_bp(["year_end", "value"], "06-30"),
    "S14": set_bp(["periods", 0, "start"], "2023-06-01"),
    "S15": set_bp(["periods", 4, "end"], "2027-06-30"),
    "S16": lambda d: (set_bp(["commencement_date", "value"], "2022-12-31")(d),
                      set_bp(["periods", 0, "start"], "2022-12-31")(d)),
    "S17": set_bp(["periods", 1, "start"], "2025-01-01"),
    "S18": set_bp(["periods", 2, "start"], "2025-01-02"),
    "S19": lambda d: bp(d)["periods"][2].update({"start": "2024-06-01", "end": "2024-12-31"}),
    "S20": lambda d: bp(d)["periods"].pop(4),
    "S21": set_bp(["partners", 1, "share"], "1/3"),
    "S22": set_bp(["partners", 2, "from"], "2026-12-01"),
    "S23": s23,
    "S24": s24,
    "S25": set_row("K95-055", category="office_supplies"),
    "S26": set_row("K95-010", category="funds_held_out"),
    "S27": set_row("K95-003", counterparty="CUS9"),
    "S28": set_row("K95-003", counterparty="SUP1"),
    "S29": set_row("K95-016", counterparty=None),
    "S30": set_row("K95-016", counterparty="CUS1"),
    "S31": set_row("K95-009", counterparty="CUS1"),
    "S32": set_bp(["assets", 0, "row_id"], "K95-099"),
    "S33": set_bp(["assets", 0, "cost"], 175000),
    "S34": set_bp(["adjustments", 0, "row_id"], "K95-999"),
    "S35": lambda d: bp(d)["adjustments"].append(dict(bp(d)["adjustments"][0])),
    "S36": lambda d: cp(d, "FAM2").update(drawings_partner="P9"),
    "S37": lambda d: cp(d, "FAM1").update(drawings_partner="P9"),
    "S38": set_bp(["loans", 0, "lender"], "LND2"),
    "S39": s39,
    "S40": set_bp(["loans", 0, "principal"], 200000),
    "S41": set_bp(["loans", 0, "repayments", 0, "interest"], 45001),
    "S42": set_row("K95-106", debit=250000),
    "S43": set_row("K95-009", transfer_pair=None),
    "S44": set_row("K95-051", category="uncategorized", transfer_pair=None),
    "S45": set_row("K95-112", transfer_pair="T1"),
    "S46": set_row("K95-051", category="uncategorized"),
    "S47": set_row("K95-051", account="BK1"),
    "S48": set_row("K95-051", debit=20000, credit=0),
    "S49": set_row("K95-051", credit=20001),
    "S50": set_row("K95-051", trans_date="2023-07-10 12:01:00"),
    "S51": s51,
    "S52": s52,
}
ORDER = {"O1": ["S02", "S04"], "O2": ["S06", "S12"], "O3": ["S12", "S27"], "O4": ["S27", "S38"], "O5": ["S49"]}
UNIT = {"S53", "S54"}


def ticks(cell):
    m = re.fullmatch(r"`(.*)`", cell.strip())
    return m.group(1) if m else cell.strip()


def hand_tables():
    text = STOPS.read_text(encoding="utf-8")
    cases, order = {}, {}
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if re.fullmatch(r"S\d\d", c[0]) and len(c) == 5:
            cases[c[0]] = (c[2], ticks(c[3]), ticks(c[4]))
        elif re.fullmatch(r"O\d", c[0]) and len(c) == 4:
            order[c[0]] = (c[2], ticks(c[3]))
    return cases, order


def final_wording():
    text = HAND.read_text(encoding="utf-8")
    block = re.search(r"^## 5\. .*?(?=^## 6\.)", text, flags=re.M | re.S).group(0)
    out = {}
    for line in block.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 4 and re.fullmatch(r"B\d+", c[1]):
            out[c[1]] = c[2].replace("`", "")
    # Revision 1 amends B4 and B7 (stops-expected-r1.md section 1, sha256 pinned there and in test_books_r1.py).
    r1 = next(p for p in (HERE / "stops-expected-r1.md", HERE / "hand" / "stops-expected-r1.md") if p.is_file())
    block = re.search(r"^## 1\. .*?(?=^## 2\.)", r1.read_text(encoding="utf-8"), flags=re.M | re.S).group(0)
    for line in block.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 4 and re.fullmatch(r"B\d+", c[1]):
            out[c[1]] = c[2].replace("`", "")
    # Job B2b replaces B4 and B7 (opening-expected.md section 9.2, accepted 2026-11-05).
    raw = OPENING.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == OPENING_SHA256, OPENING
    block = re.search(r"^### 9\.2 .*?(?=^### 9\.3)", raw.decode("utf-8"), flags=re.M | re.S).group(0)
    for line in block.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 3 and c[0] in ("B4", "B7"):
            out[c[0]] = c[2].strip('"')
    return out


def run_stop(d):
    try:
        books.run(d)
    except BooksStop as err:
        return err
    raise AssertionError("no stop")


class Stops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.order = hand_tables()

    def test_hand_file_unchanged(self):
        self.assertEqual(hashlib.sha256(STOPS.read_bytes()).hexdigest(), STOPS_SHA256)

    def test_every_case_has_a_change(self):
        self.assertEqual(set(self.cases), set(CHANGES) | UNIT)
        self.assertEqual(len(self.cases), 54)
        self.assertEqual(set(self.order), set(ORDER))

    def test_every_b_stop_is_covered(self):
        self.assertEqual({code for code, _, _ in self.cases.values()}, set(CODES))

    def test_reasons_are_the_final_wording(self):
        self.assertEqual({k: v for k, v in books.REASONS.items()}, final_wording())

    def test_single_change_cases(self):
        for case, change in CHANGES.items():
            with self.subTest(case=case):
                d = k95()
                change(d)
                err = run_stop(d)
                self.assertEqual((err.code, err.ref, err.reason), self.cases[case])

    def test_order_cases(self):
        for case, parts in ORDER.items():
            with self.subTest(case=case):
                d = k95()
                for p in parts:
                    CHANGES[p](d)
                err = run_stop(d)
                self.assertEqual((err.code, err.ref), self.order[case])

    def test_b11_unit(self):
        with self.assertRaises(BooksStop) as cm:
            books.check_trial_balance("2023", Decimal("100.00"), Decimal("99.99"))
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason), self.cases["S53"])
        with self.assertRaises(BooksStop) as cm:
            books.check_financial_position("2023", Decimal("100.00"), Decimal("99.99"))
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason), self.cases["S54"])
        self.assertIsNone(books.check_trial_balance("2023", 5, 5))
        self.assertIsNone(books.check_financial_position("2023", 5, 5))

    def test_stop_text(self):
        d = k95()
        CHANGES["S12"](d)
        out = books.render_stop(run_stop(d))
        self.assertEqual(out.splitlines(), [
            books.STATUS_LINE, "Stop: B2", f"Reason: {final_wording()['B2']}",
            "Row or input: K95-052", "Detail: account 'BK3' is not in books_profile.accounts"])


class CommandLine(unittest.TestCase):
    def cli(self, data, *extra, raw=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(raw if raw is not None else dumps(data), encoding="utf-8")
            args = [a.replace("{tmp}", tmp) for a in extra]
            for name, body in getattr(self, "_files", {}).items():
                (Path(tmp) / name).write_text(body, encoding="utf-8")
            p = subprocess.run([sys.executable, "-B", str(TARGET / "books.py"), str(path), *args],
                               capture_output=True, env={**os.environ, "PYTHONPATH": str(PLUGIN / "scripts")})
        return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8")

    def setUp(self):
        self._files = {}

    def test_exit_0_and_first_line(self):
        code, out, err = self.cli(k95())
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        self.assertEqual(next(iter(result)), "status_line")
        self.assertEqual(result["status_line"], books.STATUS_LINE)

    def test_exit_3_prints_only_the_stop(self):
        d = k95()
        CHANGES["S51"](d)
        code, out, err = self.cli(d)
        self.assertEqual(code, 3, err)
        self.assertEqual(out.splitlines(), [
            books.STATUS_LINE, "Stop: B3", f"Reason: {final_wording()['B3']}",
            "Row or input: BK1 2023-09-30: ledger 62,407.51, statement 62,407.50",
            "Detail: ledger balance differs from the statement balance"])

    def test_profile_from_client_file(self):
        d = k95()
        profile = d.pop("books_profile")
        self._files = {"K95.local.md": ("# K95 (synthetic)\n\n## Categorise register\n\n```json\n{}\n```\n\n"
                                        f"## Books profile\n\n```json\n{dumps(profile)}\n```\n")}
        code, out, err = self.cli(d, "--profile", "{tmp}/K95.local.md")
        self.assertEqual(code, 0, err)
        code2, embedded, _ = self.cli(k95())
        self.assertEqual(out, embedded)

    def test_exit_1_cases(self):
        d = k95()
        del d["rows"][0]["source"]
        self.assertEqual(self.cli(d)[0], 1)
        d = k95()
        d["books_profile"]["accounts"][0]["ledger"] = "1500"     # B7: individual-expected.md section 26
        code, _, err = self.cli(d)
        self.assertEqual((code, err.startswith("input error: books_profile.accounts[1].ledger")), (1, True), err)
        d = k95()
        d["books_profile"]["accounts"][1]["opening_balance"] = 100     # B2b: no longer an input error (E9)
        for r in d["rows"]:
            if r["account"] == "BK2":
                r["balance"] += 100
        code, out, err = self.cli(d)
        self.assertEqual((code, '"entry": "O23-1"' in out), (0, True), err)
        self._files = {"K95.local.md": "## Books profile\n\n```json\n{}\n```\n"}
        code, _, err = self.cli(k95(), "--profile", "{tmp}/K95.local.md")
        self.assertEqual((code, err.startswith("usage error:")), (1, True), err)
        self.assertEqual(self.cli(None, raw="{not json")[0], 1)


if __name__ == "__main__":
    print(f"books.py under test: {TARGET / 'books.py'}")
    unittest.main()
