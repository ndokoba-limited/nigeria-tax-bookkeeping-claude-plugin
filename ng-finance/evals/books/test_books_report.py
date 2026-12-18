"""B3 tests: books_report.py against the hand files, to the kobo.

Expected values are read from (sha256 pinned below):

    b3-expected.md            the output contract, the K92 cash books, ledgers,
                              cash flows and hand-offs, and the clarification
                              lists for K95 and K92 runs A, B, C, C2
    books-expected.md         K95 sections 9, 12, 14, 15, 18, 19
    opening-expected.md       K92 runs A and B: 5.6, 5.7, 6.4
    opening-expected-r1.md    K92 runs C and C2: 5.5, 5.6, 6.6
    b3-expected-addendum-2.md stdout UTF-8 and LF on a cp1252 console (B3b)

Also: books.py stdout for K95 unchanged (382bb616), two runs byte-identical,
a cp1252 console run, stops and exit codes passed through.

    python -B test_books_report.py         # BOOKS_DIR=<folder> picks the books_report.py under test
"""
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

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
DEFAULT = HERE if (HERE / "books_report.py").is_file() else PLUGIN / "scripts"
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
import books_report  # noqa: E402
from money import load_json  # noqa: E402

HAND = PLUGIN / "evals" / "books" / "hand"
INPUTS = PLUGIN / "evals" / "books" / "inputs"
B3 = next(p for p in (HERE / "b3-expected.md", HERE / "hand" / "b3-expected.md", HAND / "b3-expected.md")
          if p.is_file())
PINS = {
    B3: "7d1f121a62f370f1742acafca5bd6e1b4044aced7741965897afe5a11b25dc2b",
    HAND / "books-expected.md": "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589",
    HAND / "opening-expected.md": "8583e7b089643512289a52431c97060e664440de9870988b6f56470ee92546f7",
    HAND / "opening-expected-r1.md": "803f2426632063af41db459c4e7c804f024f88d7be9455726a7d7045727fc4fa",
    INPUTS / "K95-books-partnership.json": "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    INPUTS / "K92-run-a.json": "93f99a42e3addd4bc4d1e7b157b3c25577c2e15843d8fe34b85c70b6be092eba",
    INPUTS / "K92-run-b.json": "c48389b6157a49c909db11f32677a199e59beaf7e1981c26f47d210bdb956224",
    INPUTS / "K92-run-c.json": "d3e3149d26482b914f580f2fcea85a65a7134b4329dad655a2233131f97cb3ea",
    INPUTS / "K92-run-c2.json": "3e2a72dd3f680265835a46a2c6c2e7f716ab86115e1c54c29d84da209d55f91f",
}
K95_STDOUT_SHA256 = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
FIX = {"K95": INPUTS / "K95-books-partnership.json", "A": INPUTS / "K92-run-a.json", "B": INPUTS / "K92-run-b.json",
       "C": INPUTS / "K92-run-c.json", "C2": INPUTS / "K92-run-c2.json"}
B3T = B3.read_text(encoding="utf-8")
BE = (HAND / "books-expected.md").read_text(encoding="utf-8")
OPEN = (HAND / "opening-expected.md").read_text(encoding="utf-8")
R1 = (HAND / "opening-expected-r1.md").read_text(encoding="utf-8")
AMT = re.compile(r"-?[\d,]+\.\d{2}")
K95P = ["2023", "2024", "2025", "2026", "2027"]
K92P = ["2024", "2025"]


# ---------- reading the hand files ----------

def num(s):
    s = s.replace(",", "").replace("*", "").strip()
    if s in ("-", ""):
        return Fraction(0)
    sign = -1 if s.startswith("-") else 1
    whole, _, frac = s.lstrip("-").partition(".")
    return sign * (Fraction(int(whole)) + (Fraction(int(frac), 10 ** len(frac)) if frac else 0))


def amounts(cell):
    return [num(x) for x in AMT.findall(cell)]


def section(text, number):
    return re.search(rf"^## {number}\. .*?$(.*?)(?=^## \d+\. |\Z)", text, flags=re.M | re.S).group(1)


def sub(text, label):
    return re.search(rf"^### {re.escape(label)} .*?$(.*?)(?=^### |^## |\Z)", text, flags=re.M | re.S).group(1)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def tables(block):
    """Every markdown table in the block as (header, body rows)."""
    lines = block.splitlines()
    sep = re.compile(r"^\s*\|(\s*:?-+:?\s*\|)+\s*$")
    out, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and sep.match(lines[i + 1]):
            head, body, i = cells(lines[i]), [], i + 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                body.append(cells(lines[i]))
                i += 1
            out.append((head, body))
        else:
            i += 1
    return out


def cash_books(block, period=None):
    """{(period, account): (opening, rows, total row)} from cash-book text (books-expected.md 9 or b3 4.1)."""
    out, cur = {}, None
    lines = block.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()
        m = re.match(r"^### \S+ Period (\d{4})", line)
        if m:
            period = m.group(1)
            continue
        m = re.search(r"(?:Period (\d{4})\. )?(BK\d)(?: \(ledger \d+\))?, opening (-?[\d,]+\.\d{2})", line)
        if not m or line.startswith("|"):
            continue
        if m.group(1):
            period = m.group(1)
        key = (period, m.group(2))
        if "no rows; closing" in line:
            out[key] = (num(m.group(3)), [], ["Total", "", "", "0.00", "0.00", AMT.findall(line)[-1]])
            continue
        body = tables("\n".join(lines[i + 1:]))[0][1]
        out[key] = (num(m.group(3)), [r for r in body if r[0] != "Total"], next(r for r in body if r[0] == "Total"))
    return out


def ledger_cell(cell):
    if cell.strip() == "none":
        return []
    out = []
    for part in re.split(r"\. (?=[A-Z]{3}\d+: )", cell.strip()):
        code, rest = part.split(": ", 1)
        out.append((code, [(r, num(v)) for r, v in re.findall(r"(K9\d-\d+) ([\d,]+\.\d{2})", rest)]))
    return out


def flat_cell(cell):
    return [(r, num(v)) for r, v in re.findall(r"(K9\d-\d+) ([\d,]+\.\d{2})", cell)]


def ledger_table(block):
    head, body = next(t for t in tables(block) if t[0][0] == "Period")
    return {r[0]: (ledger_cell(r[1]), flat_cell(r[2]), ledger_cell(r[3]), flat_cell(r[4])) for r in body}


def cash_flow_table(block):
    """{label: {column: value}} for month rows and period total rows."""
    head, body = next(t for t in tables(block) if t[0][0] == "Month")
    return {r[0].strip("*"): {h: num(c) for h, c in zip(head[1:], r[1:])} for r in body}


def handoff_table(block):
    head, body = next(t for t in tables(block) if t[0][0] == "Period")
    return [dict(zip(head, r)) for r in body]


def clar_block(label):
    block = sub(B3T, label)
    listed = next((b for h, b in tables(block) if h[0] == "Row" and len(h) == 7), [])
    resolved = next((b for h, b in tables(block) if h[0] == "Row" and len(h) == 9), [])
    count = re.search(r"Count: `([^`]*)`", block).group(1)
    reasons = dict(re.findall(r"(K9\d-\d+) ([SIHE])", re.search(r"^Reasons: (.*)$", block, flags=re.M).group(1)))
    return listed, resolved, count, reasons


def positions(block):
    out = {}
    for _, body in tables(block):
        for r in body:
            label = r[0].replace("*", "")
            for key in ("Total assets", "Total liabilities", "Total equity"):
                if label.startswith(key):
                    out[key] = [amounts(r[1])[0], amounts(r[2])[0]]
    return out


# ---------- the report under test ----------

REPORTS = {}


def report(run):
    if run not in REPORTS:
        data = load_json(FIX[run].read_text(encoding="utf-8"))
        REPORTS[run] = books_report.run(data)[1]
    return REPORTS[run]


def by_period(run):
    return {p["period"]: p for p in report(run)["periods"]}


def X(obj):
    return Fraction(obj["exact"]) if obj else Fraction(0)


def cli(path, out, env_extra=None):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(PLUGIN / "scripts")]), **(env_extra or {})}
    return subprocess.run([sys.executable, "-B", str(TARGET / "books_report.py"), str(path), "--out", str(out)],
                          capture_output=True, env=env)


def got_cash_book(run):
    out = {}
    for p in report(run)["periods"]:
        for cb in p["cash_book"]:
            rows = [[x["row"], x["date"], ", ".join(x["contra"]), x["receipt"]["text"] if x["receipt"] else "",
                     x["payment"]["text"] if x["payment"] else "", x["balance"]["text"]] for x in cb["rows"]]
            out[(p["period"], cb["account"])] = (X(cb["opening"]), rows,
                                                 ["Total", "", "", cb["receipts"]["text"], cb["payments"]["text"],
                                                  cb["closing"]["text"]])
    return out


def got_ledgers(run):
    out = {}
    for p in report(run)["periods"]:
        def groups(gs):
            return [(g["code"], [(x["row"], X(x["amount"])) for x in g["rows"]]) for g in gs]

        def flat(xs):
            return [(x["row"], X(x["amount"])) for x in xs]
        out[p["period"]] = (groups(p["customer_ledger"]), flat(p["unassigned_receipts"]),
                            groups(p["supplier_ledger"]), flat(p["unassigned_payments"]))
    return out


def got_cash_flow(run):
    out = {}
    for p in report(run)["periods"]:
        cf = p["cash_flow"]
        for m in cf["months"]:
            out[m["month"]] = {k: X(v) for k, v in m.items() if k != "month"}
        out[p["period"]] = {k: X(v) for k, v in cf["total"].items()}
    return out


class Inputs(unittest.TestCase):
    def test_pinned(self):
        for path, want in PINS.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), want, path.name)


class CashBook(unittest.TestCase):
    def test_k95(self):
        want = cash_books(section(BE, 9))
        self.assertEqual(len(want), 10)
        self.assertEqual(got_cash_book("K95"), want)

    def test_k92_a(self):
        want = cash_books(sub(B3T, "4.1"))
        self.assertEqual(len(want), 4)
        self.assertEqual(got_cash_book("A"), want)

    def test_k92_b_contra_changes(self):
        want = cash_books(sub(B3T, "4.1"))
        changes = {"K92-006": "2114", "K92-102": "2114", "K92-009": "2111"}
        text = section(B3T, 5)
        for rid, contra in changes.items():
            self.assertIn(rid, text)
        for key, (opening, rows, total) in want.items():
            want[key] = (opening, [[r[0], r[1], changes.get(r[0], r[2])] + r[3:] for r in rows], total)
        self.assertEqual(got_cash_book("B"), want)

    def test_k92_c_and_c2(self):
        a = cash_books(sub(B3T, "4.1"))
        text = section(B3T, 6)
        books_c = [b for h, b in tables(text) if h[:3] == ["Row", "Date", "Contra"]]
        self.assertIn("**Cash book, BK2 2024** (BK1 is as run A)", text)
        opening_2025 = num(re.search(r"\*\*Cash book, BK2 2025,\*\* opening ([\d,]+\.\d{2})", text).group(1))

        def split(body):
            return [r for r in body if r[0] != "Total"], next(r for r in body if r[0] == "Total")
        rows24, tot24 = split(books_c[0])
        rows25, tot25 = split(books_c[1])
        want = {**a, ("2024", "BK2"): (a[("2024", "BK2")][0], rows24, tot24),
                ("2025", "BK2"): (opening_2025, rows25, tot25)}
        self.assertEqual(got_cash_book("C"), want)
        changes = {"K92-055": "2500:SUP2", "K92-056": "2500:SUP2, 6300"}
        self.assertIn("K92-055 has contra 2500:SUP2", section(B3T, 7))
        self.assertIn("K92-056 has contra 2500:SUP2, 6300", section(B3T, 7))
        want2 = {k: (o, [[r[0], r[1], changes.get(r[0], r[2])] + r[3:] for r in rows], t)
                 for k, (o, rows, t) in want.items()}
        self.assertEqual(got_cash_book("C2"), want2)


class LaterOpening(unittest.TestCase):
    """b3-expected.md 2.1 and 2.5 on opening-expected.md V24: BK2 opened 2024-06-01 with 1,000."""

    def test_o_entry_row_and_opening_column(self):
        self.assertIn("An O entry dated later is a row of its own: its id is the entry (for example `O24-2`), its "
                      "contra is `3160`, and it is a receipt.", sub(B3T, "2.1"))
        d = load_json(FIX["A"].read_text(encoding="utf-8"))
        bk2 = next(a for a in d["books_profile"]["accounts"] if a["code"] == "BK2")
        bk2["opened"], bk2["opening_balance"] = "2024-06-01", 1000
        for r in d["rows"]:
            if r["account"] == "BK2":
                r["balance"] += 1000
        rep = books_report.run(d)[1]
        cb = next(x for x in rep["periods"][0]["cash_book"] if x["account"] == "BK2")
        self.assertEqual(cb["opening"]["text"], "0.00")
        self.assertEqual({k: cb["rows"][0][k] for k in ("row", "date", "contra")},
                         {"row": "O24-2", "date": "2024-06-01", "contra": ["3160"]})
        self.assertEqual((cb["rows"][0]["receipt"]["text"], cb["rows"][0]["payment"], cb["closing"]["text"]),
                         ("1,000.00", None, "5,000.00"))
        bk1 = next(x for x in rep["periods"][0]["cash_book"] if x["account"] == "BK1")
        self.assertEqual(bk1["opening"]["text"], "40,000.00")
        months = {m["month"]: m for m in rep["periods"][0]["cash_flow"]["months"]}
        self.assertEqual((months["2024-03"]["Opening"]["text"], months["2024-06"]["Opening"]["text"]),
                         ("40,000.00", "1,000.00"))
        self.assertEqual(rep["periods"][0]["cash_flow"]["total"]["Closing cash"]["text"], "35,950.00")


def shifted(d, account, after, delta):
    """Shift the statement balance of every row on `account` dated after `after` by `delta`."""
    for r in d["rows"]:
        if r["account"] == account and r["trans_date"] > after:
            r["balance"] += delta


def new_row(base, **kw):
    return {**base, "reference": "SYNTH-REF", "beneficiary": "SYNTH-B", "source": "SYNTH-S", "transfer_pair": None,
            "counterparty": None, **kw}


class RuleCases(unittest.TestCase):
    """Rules of b3-expected.md 2.5 and clarification-expected.md section 1 on invented variants."""

    def test_reversal_across_a_month_end_left_out(self):            # 2.5: 2400 left out
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        next(r for r in d["rows"] if r["id"] == "K95-018")["trans_date"] = "2023-11-30 10:00:00"
        got = got_cash_flow_of(books_report.run(d)[1])
        want = cash_flow_table(section(BE, 18))
        for month in ("2023-11", "2023-12"):
            self.assertEqual((got[month]["Operating"], got[month]["Net"]),
                             (want[month]["Operating"], want[month]["Net"]), month)

    def test_month_with_only_a_pair_not_listed(self):               # 2.5: listed when a column is not nil
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        base = next(r for r in d["rows"] if r["id"] == "K95-202")
        d["rows"] += [new_row(base, id="K95-205", account="BK1", trans_date="2025-04-10 10:00:00", debit=1000,
                              credit=0, balance=load_json("162464.53"), category="own_account_transfer",
                              transfer_pair="T9", remarks="Transfer to own wallet (synthetic)"),
                      new_row(base, id="K95-251", account="BK2", trans_date="2025-04-10 10:00:00", debit=0,
                              credit=1000, balance=load_json("14149.75"), category="own_account_transfer",
                              transfer_pair="T9", remarks="Transfer from own bank (synthetic)")]
        shifted(d, "BK1", "2025-04-10 10:00:00", -1000)
        shifted(d, "BK2", "2025-04-10 10:00:00", 1000)
        rep = books_report.run(d)[1]
        months = [m["month"] for m in {p["period"]: p for p in rep["periods"]}["2025"]["cash_flow"]["months"]]
        self.assertEqual(months, ["2025-03", "2025-06", "2025-09"])
        cb = {x["account"]: x for x in {p["period"]: p for p in rep["periods"]}["2025"]["cash_book"]}
        self.assertIn("K95-205", [x["row"] for x in cb["BK1"]["rows"]])

    def test_suspense_nil_at_period_end_not_listed(self):           # clarification-expected.md 1, reason S
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        base = next(r for r in d["rows"] if r["id"] == "K95-404")
        d["rows"].append(new_row(base, id="K95-405", trans_date="2027-05-10 10:00:00", debit=18000, credit=0,
                                 balance=load_json("203364.58"), category="uncategorized",
                                 remarks="Cash withdrawal (synthetic)"))
        cl = books_report.run(d)[1]["clarifications"]
        self.assertEqual([x["row"] for x in cl["listed"]], ["K95-106", "K95-110"])
        self.assertEqual(cl["counts"]["S"], 0)

    def test_lender_with_a_loan_and_an_estimate(self):              # reason E: the estimate's rows only
        d = load_json(FIX["A"].read_text(encoding="utf-8"))
        base = next(r for r in d["rows"] if r["id"] == "K92-101")
        d["rows"].append(new_row(base, id="K92-107", trans_date="2025-03-01 10:00:00", debit=0, credit=4000,
                                 balance=94950, category="loan_received", counterparty="CHR1",
                                 remarks="Loan from CHR1 (synthetic)"))
        shifted(d, "BK1", "2025-03-01 10:00:00", 4000)
        d["books_profile"]["loans"].append({"id": "L1", "lender": "CHR1", "ledger": "2120", "principal": 4000,
                                            "received_on": "2025-03-01",
                                            "repayments": [{"row_id": "K92-102", "interest": 0}],
                                            "supplied_by": "synthetic", "date": "2026-11-05"})
        next(x for x in d["books_profile"]["opening_debts"] if x["id"] == "OD5")["repayments"] = [
            {"row_id": "K92-006", "interest": 0}]
        cl = books_report.run(d)[1]["clarifications"]
        e_rows = [x["row"] for x in cl["listed"] if "E" in x["reasons"]]
        self.assertEqual(e_rows, ["K92-006"])

    def test_two_reasons_joined(self):                              # clarification-expected.md 1: "; "
        d = load_json(FIX["A"].read_text(encoding="utf-8"))
        next(x for x in d["books_profile"]["opening_debts"] if x["id"] == "OD5")["repayments"] = [
            {"row_id": "K92-102", "interest": 0}]
        cl = books_report.run(d)[1]["clarifications"]
        row = next(x for x in cl["listed"] if x["row"] == "K92-006")
        listed, *_ = clar_block("4.6")
        e = next(r for r in listed if r[0] == "K92-006")
        self.assertEqual(row["reasons"], ["I", "E"])
        self.assertEqual(row["why"], "Interest split not supplied: whole amount treated as principal of OD5 (CHR1); "
                         + e[5])
        self.assertEqual(row["question"], "How much of this 5,000.00 paid to CHR1 was interest?; " + e[6])


def got_cash_flow_of(rep):
    out = {}
    for p in rep["periods"]:
        for m in p["cash_flow"]["months"]:
            out[m["month"]] = {k: X(v) for k, v in m.items() if k != "month"}
    return out


ADDENDUM = next(p for p in (HERE / "b3-expected-addendum.md", HERE / "hand" / "b3-expected-addendum.md",
                            HAND / "b3-expected-addendum.md") if p.is_file())
ADDENDUM_SHA256 = "08067ae4377fde421d927501a8a80b2ffe33bb2134f49f719565df472b46eebf"


class OpeningCreditorsOwing(unittest.TestCase):
    """b3-expected-addendum.md: K92 run A with OD4 (SUP1) confirmed at 40,000, still owing at both period ends."""

    @classmethod
    def setUpClass(cls):
        raw = ADDENDUM.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == ADDENDUM_SHA256, ADDENDUM
        cls.text = raw.decode("utf-8")
        change = re.search(r"OD4 \(SUP1, confirmed\) `amount` ([\d,]+)", section(cls.text, 1)).group(1)
        d = load_json(FIX["A"].read_text(encoding="utf-8"))
        next(x for x in d["books_profile"]["opening_debts"] if x["id"] == "OD4")["amount"] = int(num(change))
        cls.rep = books_report.run(d)[1]
        cls.by = {p["period"]: p for p in cls.rep["periods"]}

    def test_financial_position_every_line(self):
        head, body = tables(section(self.text, 3))[0]
        self.assertEqual(head[1:], ["2024-12-31", "2025-12-31"])
        for r in body:
            label = r[0].replace("*", "")
            label = "Total assets" if label.startswith("Total assets") else label
            for i, period in enumerate(K92P):
                fp = self.by[period]["financial_position"]
                got = {x["name"]: X(x["amount"]) for x in fp["assets"] + fp["liabilities"] + fp["equity"]}
                got.update({"Total assets": X(fp["total_assets"]), "Total liabilities": X(fp["total_liabilities"]),
                            "Net assets": X(fp["net_assets"]), "Total equity": X(fp["total_equity"])})
                self.assertEqual(got[label], num(r[1 + i]), f"{period} {label}")
                self.assertIsNone(fp["rounding_difference"])
        owing = [X(next(x for x in self.by[p]["financial_position"]["liabilities"]
                        if x["name"] == "Opening creditors")["amount"]) for p in K92P]
        self.assertEqual(owing, [17000, 8000])

    def test_rest_of_the_run(self):
        head, body = tables(section(self.text, 4))[0]
        rows = {r[0]: r for r in body}
        for i, period in enumerate(K92P):
            p = self.by[period]
            pl = p["profit_and_loss"]
            lines = {x["name"]: X(x["amount"]) for x in pl["lines"]}
            t = p["cash_flow"]["total"]
            got = {"Purchases and cost of sales": lines["Purchases and cost of sales"],
                   "Total expenses": X(pl["total_expenses"]), "Cash-basis profit": X(pl["profit"]),
                   "Cash flow Operating": X(t["Operating"]), "Cash flow Opening creditors": X(t["Opening creditors"]),
                   "Cash flow closing cash": X(t["Closing cash"])}
            self.assertEqual(got, {k: num(v[1 + i]) for k, v in rows.items()}, period)
            self.assertNotIn("F7", [f["code"] for f in p["flags"]])
            f6 = re.search(r"`(Opening balance not yet attributed: [^`]*)`", section(self.text, 4)).group(1)
            self.assertIn({"code": "F6", "text": f6}, p["flags"])
        self.assertEqual(self.rep["clarifications"]["count_line"], clar_block("4.6")[2])
        self.assertEqual(got_ledgers_of(self.rep), got_ledgers_of(report("A")))


def got_ledgers_of(rep):
    out = {}
    for p in rep["periods"]:
        out[p["period"]] = ([(g["code"], [x["row"] for x in g["rows"]]) for g in p["supplier_ledger"]],
                            [(g["code"], [x["row"] for x in g["rows"]]) for g in p["customer_ledger"]])
    return out


class Ledgers(unittest.TestCase):
    def test_k95(self):
        self.assertEqual(got_ledgers("K95"), ledger_table(section(BE, 12)))

    def test_k92(self):
        a = ledger_table(sub(B3T, "4.2"))
        c = ledger_table(section(B3T, 6))
        for run, want in (("A", a), ("B", a), ("C", c), ("C2", c)):
            self.assertEqual(got_ledgers(run), want, run)

    def test_supplier_ledger_categories_only(self):              # books-expected.md 3.1
        self.assertIn("`fixed_asset_purchase`, grouped by code", BE)
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        fee = next(r for r in d["rows"] if r["id"] == "K95-004")    # a bank fee; bank_fee takes any known code
        fee["counterparty"] = "SUP1"
        rep = books_report.run(d)[1]
        rows = [x["row"] for g in rep["periods"][0]["supplier_ledger"] for x in g["rows"]]
        self.assertNotIn("K95-004", rows)
        self.assertEqual(rows, ["K95-002", "K95-005", "K95-008", "K95-054"])

    def test_ledgers_use_adjusted_categories(self):               # b3-expected.md 2.2
        self.assertIn("read from the categories after adjustments", sub(B3T, "2.2"))
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        d["books_profile"]["adjustments"].append({"row_id": "K95-403", "category": "customer_income",
                                                  "counterparty": "CUS2", "reason": "test (synthetic)",
                                                  "supplied_by": "synthetic", "date": "2026-11-05"})
        rep = books_report.run(d)[1]
        p = {x["period"]: x for x in rep["periods"]}["2027"]
        self.assertEqual([(g["code"], [x["row"] for x in g["rows"]]) for g in p["customer_ledger"]],
                         [("CUS1", ["K95-401"]), ("CUS2", ["K95-403"])])

    def test_totals_printed(self):
        for block, run in ((section(BE, 12), "K95"), (sub(B3T, "4.2"), "A"), (section(B3T, 6), "C")):
            for period, p in by_period(run).items():
                for g in p["customer_ledger"] + p["supplier_ledger"]:
                    self.assertEqual(X(g["total"]), sum(X(x["amount"]) for x in g["rows"]))
            for total in re.findall(r"\(total ([\d,]+\.\d{2})\)", block):
                self.assertIn(total, json.dumps(report(run)))


class ProfitAndLoss(unittest.TestCase):
    def test_k95(self):
        head, body = tables(section(BE, 14))[0]
        for r in body:
            name = r[0].replace("*", "")
            for i, period in enumerate(K95P):
                pl = by_period("K95")[period]["profit_and_loss"]
                got = {x["name"]: X(x["amount"]) for x in pl["lines"]}
                got.update({"Total income": X(pl["total_income"]), "Total expenses": X(pl["total_expenses"]),
                            "Cash-basis profit for the period": X(pl["profit"])})
                self.assertEqual(got[name], num(r[1 + i]), f"{period} {name}")
        self.assertEqual(len(body), 14)

    ALIAS = {"Sales and customer income": "4000", "Purchases": "5000", "Bank charges": "6100", "Rent": "6200",
             "Transport": "6300", "Interest paid": "6800"}

    def check(self, run, block):
        head, body = tables(block)[0]
        seen = 0
        for r in body:
            name = r[0].replace("*", "")
            for i, period in enumerate(K92P):
                pl = by_period(run)[period]["profit_and_loss"]
                lines = {x["account"]: X(x["amount"]) for x in pl["lines"]}
                if name in self.ALIAS:
                    self.assertEqual(lines[self.ALIAS[name]], num(r[1 + i]), f"{run} {period} {name}")
                    seen += 1
                elif name == "Total expenses":
                    self.assertEqual(X(pl["total_expenses"]), num(r[1 + i]))
                    seen += 1
                elif name == "Cash-basis profit":
                    self.assertEqual(X(pl["profit"]), num(r[1 + i]))
                    seen += 1
        self.assertGreater(seen, 8)

    def test_k92(self):
        self.check("A", sub(OPEN, "5.6"))
        self.check("B", sub(OPEN, "5.6"))
        self.check("C", sub(R1, "5.5"))
        _, body = tables(sub(R1, "6.6"))[0]
        rows = {r[0]: r for r in body}
        for i, period in enumerate(K92P):
            pl = by_period("C2")[period]["profit_and_loss"]
            self.assertEqual(X(pl["total_expenses"]), amounts(rows["Total expenses"][1 + i])[0])
            self.assertEqual(X(pl["profit"]), amounts(rows["Cash-basis profit"][1 + i])[0])


class FinancialPosition(unittest.TestCase):
    def test_k95_every_line(self):
        head, body = tables(section(BE, 15))[0]
        for r in body:
            label = r[0].replace("*", "")
            for i, period in enumerate(K95P):
                fp = by_period("K95")[period]["financial_position"]
                got = {x["name"]: X(x["amount"]) for x in fp["assets"] + fp["liabilities"] + fp["equity"]}
                got.update({"Total assets": X(fp["total_assets"]), "Total liabilities": X(fp["total_liabilities"]),
                            "Net assets": X(fp["net_assets"]), "Total equity": X(fp["total_equity"])})
                got[books_report.ROUNDING] = X(fp["rounding_difference"])
                want = num(r[1 + i])
                if label in ("P1 current account", "P2 current account"):
                    self.assertEqual(books.text(got[label]), r[1 + i], f"{period} {label}")
                else:
                    self.assertEqual(got[label], want, f"{period} {label}")
        names = [x["name"] for x in by_period("K95")["2027"]["financial_position"]["liabilities"]]
        self.assertEqual(names, ["Loan L1 (LND1)", "Funds held for others", "Suspense", "Reversals clearing"])

    def test_rounding_line_only_2027(self):
        for period, p in by_period("K95").items():
            diff = p["financial_position"]["rounding_difference"]
            self.assertEqual(diff["text"] if diff else None, "-0.01" if period == "2027" else None)

    def test_k92_totals(self):
        for run, block in (("A", sub(OPEN, "5.7")), ("B", sub(OPEN, "6.4")), ("C", sub(R1, "5.6")),
                           ("C2", sub(R1, "6.6"))):
            want = positions(block)
            for i, period in enumerate(K92P):
                fp = by_period(run)[period]["financial_position"]
                self.assertEqual((X(fp["total_assets"]), X(fp["total_liabilities"]), X(fp["total_equity"])),
                                 (want["Total assets"][i], want["Total liabilities"][i], want["Total equity"][i]),
                                 f"{run} {period}")
                self.assertEqual(X(fp["net_assets"]), X(fp["total_equity"]))
                self.assertIsNone(fp["rounding_difference"])
        names = [x["name"] for x in by_period("A")["2024"]["financial_position"]["liabilities"]]
        self.assertEqual(names, ["Opening debt OD1 (IND1)", "Opening debt OD2 (BNK1)", "Opening debt OD3 (APP1)",
                                 "Opening debt OD5 (CHR1)", "Funds held for others", "Suspense", "Reversals clearing",
                                 "Opening creditors", "Repaid, opening balance not supplied"])
        eq = {x["name"]: X(x["amount"]) for x in by_period("A")["2024"]["financial_position"]["equity"]}
        self.assertEqual(eq["Opening balance, not yet attributed"], -122000)


class CashFlow(unittest.TestCase):
    def compare(self, got, want, label):
        for key, cols in want.items():
            for col, v in cols.items():
                self.assertEqual(got[key][col], v, f"{label} {key} {col}")
        for key, cols in got.items():
            for col, v in cols.items():
                if col not in next(iter(want.values())) and col not in ("Net", "Closing cash"):
                    self.assertEqual(v, 0, f"{label} {key} {col} not nil")

    def test_k95(self):
        want = cash_flow_table(section(BE, 18))
        got = got_cash_flow("K95")
        self.assertEqual(set(got), set(want))
        self.compare(got, want, "K95")

    def test_k92_a(self):
        want = cash_flow_table(sub(B3T, "4.4"))
        got = got_cash_flow("A")
        self.assertEqual(set(got), set(want))
        self.compare(got, want, "A")

    def test_k92_b(self):
        want = cash_flow_table(sub(B3T, "4.4"))
        text = section(B3T, 5)
        p_sep = num(re.search(r"Unsettled out nil, and Principal ([\d,]+\.\d{2})", text).group(1))
        p_2024 = num(re.search(r"Principal ([\d,]+\.\d{2}) and Unsettled out nil", text).group(1))
        want["2024-09"].update({"Unsettled out": 0, "Principal": p_sep})
        want["2024"].update({"Unsettled out": 0, "Principal": p_2024})
        self.compare(got_cash_flow("B"), want, "B")

    def run_c(self):
        want = cash_flow_table(sub(B3T, "4.4"))
        self.assertIn("The months 2024-03 to 2024-06 are as run A.", sub(B3T, "6.1"))
        changed = cash_flow_table(sub(B3T, "6.1"))
        for k in [k for k in want if k >= "2024-07"]:
            del want[k]
        want.update(changed)
        return want

    def test_k92_c(self):
        want = self.run_c()
        got = got_cash_flow("C")
        self.assertEqual(set(got), set(want))
        self.compare(got, want, "C")

    def test_k92_c2(self):
        want = self.run_c()
        text = section(B3T, 7)
        jul = num(re.search(r"\*\*2024-07:\*\* Opening creditors ([\d,]+\.\d{2})", text).group(1))
        op_oct, oc_oct = map(num, re.search(r"\*\*2024-10:\*\* Operating ([\d,]+\.\d{2}) and Opening creditors "
                                            r"([\d,]+\.\d{2})", text).groups())
        op_y, oc_y = map(num, re.search(r"\*\*2024 totals:\*\* Operating ([\d,]+\.\d{2}) and Opening creditors "
                                        r"([\d,]+\.\d{2})", text).groups())
        want["2024-07"]["Opening creditors"] = jul
        want["2024-10"].update({"Operating": op_oct, "Opening creditors": oc_oct})
        want["2024"].update({"Operating": op_y, "Opening creditors": oc_y})
        self.compare(got_cash_flow("C2"), want, "C2")

    def test_operating_plus_interest_is_expenses_and_cash_ties(self):
        for run in FIX:
            for period, p in by_period(run).items():
                t = p["cash_flow"]["total"]
                self.assertEqual(X(t["Operating"]) + X(t["Interest"]), X(p["profit_and_loss"]["total_expenses"]))
                banks = sum(X(cb["closing"]) for cb in p["cash_book"])
                self.assertEqual(X(t["Closing cash"]), banks, f"{run} {period}")


class Handoff(unittest.TestCase):
    def check(self, run, rows):
        got = report(run)["handoff"]
        self.assertEqual(len(got), len(rows))
        for h, w in zip(got, rows):
            self.assertEqual(f"{h['start']} to {h['end']}", w["Period"])
            self.assertEqual(h["profit"]["text"], w["Cash-basis profit"])
            self.assertEqual({k: v["text"] for k, v in h["shares"].items()}, {"P1": w["P1"], "P2": w["P2"]})
            self.assertEqual(h["rounding_difference"]["text"] if h["rounding_difference"] else "none",
                             w["Rounding difference"])

    def test_all(self):
        self.check("K95", handoff_table(section(BE, 19)))
        self.check("A", handoff_table(sub(B3T, "4.5")))
        self.check("B", handoff_table(sub(B3T, "4.5")))
        self.check("C", handoff_table(sub(B3T, "6.2")))
        self.check("C2", handoff_table(sub(B3T, "7.1")))


class Clarifications(unittest.TestCase):
    BLOCKS = {"K95": "3.1", "A": "4.6", "B": "5.1", "C": "6.3", "C2": "7.2"}

    def test_lists(self):
        for run, label in self.BLOCKS.items():
            listed, resolved, count, reasons = clar_block(label)
            cl = report(run)["clarifications"]
            got = [[x["row"], x["date"], x["account"], f"{x['amount']['text']} {x['side']}", x["narration"],
                    x["why"], x["question"]] for x in cl["listed"]]
            self.assertEqual(got, listed, run)
            got = [[x["row"], x["date"], x["account"], f"{x['amount']['text']} {x['side']}", x["narration"],
                    x["flag"], x["reason"], x["supplied_by"], x["date_supplied"]] for x in cl["resolved"]]
            self.assertEqual(got, resolved, run)
            self.assertEqual(cl["count_line"], count, run)
            self.assertEqual({x["row"]: "".join(x["reasons"]) for x in cl["listed"]}, reasons, run)

    def test_markdown_tables(self):
        for run, label in self.BLOCKS.items():
            listed, resolved, count, _ = clar_block(label)
            md = books_report.markdown(report(run))
            part = md.split("## Transactions needing clarification")[1]
            got = tables(part)
            self.assertEqual([b for h, b in got if len(h) == 7] or [[]], [listed] if listed else [[]], run)
            self.assertEqual([b for h, b in got if len(h) == 9] or [[]], [resolved] if resolved else [[]], run)
            self.assertEqual(part.strip().splitlines()[-1], count)


class Contract(unittest.TestCase):
    def test_first_lines_and_sections(self):
        for run in FIX:
            rep = report(run)
            self.assertEqual(next(iter(rep)), "status_line")
            md = books_report.markdown(rep)
            self.assertEqual(md.splitlines()[0], books.STATUS_LINE)
            heads = [h for h in md.splitlines() if h.startswith("#")]
            per = ["### Cash book", "### Customer and supplier ledgers", "### Profit and loss account (cash basis)",
                   "### Statement of financial position", "### Monthly cash flow (lender view)", "### Flags"]
            want = []
            for p in rep["periods"]:
                want += [f"## Period {p['period']} ({p['start']} to {p['end']})"] + per
            want += ["## Hand-off to the accountant", "## Transactions needing clarification",
                     "### Resolved by adjustment"]
            self.assertEqual(heads[1:], want, run)
            self.assertEqual(list(rep["periods"][0]), ["period", "start", "end", "cash_book", "customer_ledger",
                                                        "unassigned_receipts", "supplier_ledger",
                                                        "unassigned_payments", "profit_and_loss",
                                                        "financial_position", "cash_flow", "flags"])

    def test_markdown_cash_book_matches_hand(self):
        md = books_report.markdown(report("K95"))
        want = cash_books(section(BE, 9))
        got = {}
        for block in md.split("## Period ")[1:]:
            period = block[:4]
            got.update(cash_books(block.split("### Customer")[0], period=period))
        self.assertEqual(got, want)

    def test_markdown_cash_flow_cells_match_hand(self):           # "-" is nil, as in books-expected.md 18
        head, body = next(t for t in tables(section(BE, 18)) if t[0][0] == "Month")
        md = books_report.markdown(report("K95"))
        got = {}
        for h, b in tables(md):
            if h[0] == "Month":
                got.update({r[0]: dict(zip(h, r)) for r in b})
        for r in body:
            for col, cell in zip(head, r):
                self.assertEqual(got[r[0]][col], cell, f"{r[0]} {col}")

    def test_json_file_key_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(cli(FIX["A"], Path(tmp)).returncode, 0)
            raw = (Path(tmp) / "books-report.json").read_text(encoding="utf-8")
        keys = list(json.loads(raw))
        self.assertEqual(keys, ["status_line", "client_code", "client_name", "periods", "handoff", "clarifications"])

    def test_flags_are_the_books_flags(self):
        r = books.run(load_json(FIX["C"].read_text(encoding="utf-8")))
        self.assertEqual([p["flags"] for p in report("C")["periods"]], [p["flags"] for p in r["periods"]])

    def test_cli_byte_identical_cp1252_and_books_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            one, two = Path(tmp) / "one", Path(tmp) / "two"
            p1 = cli(FIX["K95"], one)
            p2 = cli(FIX["K95"], two, {"PYTHONIOENCODING": "cp1252"})
            self.assertEqual((p1.returncode, p2.returncode), (0, 0), p2.stderr)
            for name in ("books-report.md", "books-report.json"):
                self.assertEqual((one / name).read_bytes(), (two / name).read_bytes(), name)
            out = p2.stdout.decode("cp1252").splitlines()
            self.assertEqual(out[0], books.STATUS_LINE)
            self.assertEqual(out[-1], clar_block("3.1")[2])
            self.assertTrue(out[1].startswith("Wrote ") and out[1].endswith("books-report.md"))
            rep = json.loads((one / "books-report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep, json.loads(json.dumps(report("K95"))))
            self.assertEqual((one / "books-report.md").read_text(encoding="utf-8"),
                             books_report.markdown(report("K95")))
        env = {**os.environ, "PYTHONPATH": str(PLUGIN / "scripts")}
        p = subprocess.run([sys.executable, "-B", str(PLUGIN / "scripts" / "books.py"), str(FIX["K95"])],
                           capture_output=True, env=env)
        self.assertEqual(hashlib.sha256(p.stdout).hexdigest(), K95_STDOUT_SHA256)

    def test_stop_and_errors(self):
        d = load_json(FIX["A"].read_text(encoding="utf-8"))
        next(r for r in d["rows"] if r["id"] == "K92-103")["debit"] = 23000
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            text = json.dumps(d, default=str)
            src.write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")
            p = cli(src, Path(tmp) / "out")
            env = {**os.environ, "PYTHONPATH": str(PLUGIN / "scripts")}
            q = subprocess.run([sys.executable, "-B", str(PLUGIN / "scripts" / "books.py"), str(src)],
                               capture_output=True, env=env)
            self.assertEqual((p.returncode, p.stdout), (3, q.stdout))
            self.assertFalse((Path(tmp) / "out").exists())
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(PLUGIN / "scripts")])}
            r = subprocess.run([sys.executable, "-B", str(TARGET / "books_report.py"), str(FIX["A"])],
                               capture_output=True, env=env)
            self.assertEqual(r.returncode, 1)
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            self.assertEqual(cli(bad, Path(tmp) / "o2").returncode, 1)


# ---------- B3b: b3-expected-addendum-2.md, stdout UTF-8 and LF on a cp1252 console ----------

ADDENDUM2 = next(p for p in (HERE / "b3-expected-addendum-2.md", HERE / "hand" / "b3-expected-addendum-2.md")
                 if p.is_file())
ADDENDUM2_SHA256 = "625b1410f94a49ba65cca63c8fbb572ba3152b8335c9c53d1d339bd949f0461a"
A2T = ADDENDUM2.read_text(encoding="utf-8")
CP = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(PLUGIN / "scripts")]), "PYTHONIOENCODING": "cp1252"}
PLUGIN_ENV = {**os.environ, "PYTHONPATH": str(PLUGIN / "scripts"), "PYTHONIOENCODING": "utf-8"}


def a2(pattern):
    return re.search(pattern, A2T, re.M).group(1)


def run_cp(args):
    return subprocess.run([sys.executable, "-B", str(TARGET / "books_report.py")] + [str(a) for a in args],
                          capture_output=True, env=CP)


def books_cp(args):
    return subprocess.run([sys.executable, "-B", str(PLUGIN / "scripts" / "books.py")] + [str(a) for a in args],
                          capture_output=True, env=CP)


def write_input(d, path):
    text = json.dumps(d, default=str, ensure_ascii=False)
    path.write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")


class Encoding(unittest.TestCase):
    """b3-expected-addendum-2.md B1 and B2: stdout UTF-8 and LF, as books.py; the files do not change."""

    def test_pinned(self):
        self.assertEqual(hashlib.sha256(ADDENDUM2.read_bytes()).hexdigest(), ADDENDUM2_SHA256)

    def success(self, out_name):
        with tempfile.TemporaryDirectory() as tmp:
            out, ref = Path(tmp) / out_name, Path(tmp) / "ref"
            got = run_cp([FIX["K95"], "--out", out])
            plug = subprocess.run([sys.executable, "-B", str(PLUGIN / "scripts" / "books_report.py"), str(FIX["K95"]),
                                   "--out", str(ref)], capture_output=True, env=PLUGIN_ENV)
            self.assertEqual((got.returncode, plug.returncode), (0, 0), got.stderr)
            self.assertEqual(got.stderr, b"")
            count = a2(r"is the K95 count of `b3-expected.md` section 3\.1: `([^`]+)`")
            self.assertEqual(count, clar_block("3.1")[2])
            want = "".join(line + "\n" for line in (books.STATUS_LINE, f"Wrote {out / 'books-report.md'}",
                                                    f"Wrote {out / 'books-report.json'}", count))
            self.assertEqual(got.stdout, want.encode("utf-8"))
            self.assertNotIn(b"\r", got.stdout)
            for name in ("books-report.md", "books-report.json"):          # the K95 books report does not change
                self.assertEqual((out / name).read_bytes(), (ref / name).read_bytes(), name)

    def test_a_plain_out(self):
        self.assertIn("| a | K95, `--out` a folder `out` ", A2T)
        self.success("out")

    def test_b_out_folder_outside_cp1252(self):
        name = a2(r"^\| b \| K95, `--out` a folder named `([^`]+)`")
        self.assertEqual(name, "Ọ-out")
        self.success(name)

    def test_c_nested_out(self):
        parts = a2(r"^\| c \| K95, `--out` a nested folder `([^`]+)`").split("/")
        self.assertEqual(parts, ["n1", "n2", "Ọ-out"])
        self.success(str(Path(*parts)))

    def stop_case(self, category):
        d = load_json(FIX["K95"].read_text(encoding="utf-8"))
        row = next(r for r in d["rows"] if r["id"] == "K95-008")
        self.assertEqual(row["category"], "rent")
        row["category"] = category
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            write_input(d, src)
            got = run_cp([src, "--out", Path(tmp) / "o"])
            ref = books_cp([src])
            self.assertEqual((got.returncode, ref.returncode), (3, 3), got.stderr)
            self.assertEqual(got.stdout, ref.stdout)
            self.assertEqual(got.stderr, b"")
            self.assertFalse((Path(tmp) / "o").exists())
        self.assertIn(b"Row or input: K95-008\n", got.stdout)
        self.assertIn(f"Detail: category '{category}' has no account\n".encode("utf-8"), got.stdout)
        self.assertNotIn(b"\r", got.stdout)
        return got.stdout

    def test_d_naira_stop(self):
        out = self.stop_case(a2(r"^\| d \| K95 with row K95-008's category `rent` changed to `([^`]+)`"))
        self.assertIn(b"\xe2\x82\xa6'", out)

    def test_e_accent_stop(self):
        out = self.stop_case(a2(r"^\| e \| K95 with row K95-008's category changed to `([^`]+)`"))
        self.assertIn(b"r\xc3\xa9nt", out)

    def test_f_g_input_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(a2(r"^\| f \| an input file whose whole text is `([^`]+)`"), encoding="utf-8")
            for src in (bad, Path(tmp) / "missing.json"):
                got = run_cp([src, "--out", Path(tmp) / "o"])
                ref = books_cp([src])
                self.assertEqual((got.returncode, got.stdout), (1, b""), src)
                self.assertEqual(got.stderr, ref.stderr, src)
                self.assertTrue(got.stderr.startswith(b"input error: "), got.stderr)
                self.assertFalse((Path(tmp) / "o").exists())

    def test_h_help(self):
        got = run_cp(["--help"])
        self.assertEqual((got.returncode, got.stderr), (0, b""))
        self.assertTrue(got.stdout.startswith(b"usage: books_report.py"))


if __name__ == "__main__":
    print(f"books_report.py under test: {TARGET / 'books_report.py'}")
    unittest.main()
