"""B7 tests: the individual books (books.py, books_profile.py, books_report.py, books_partners.py) for K93.

Expected values are read from the hand files (sha256 pinned below):

    individual-expected.md            sections 10 to 20 and 24 (variants W1 to W17, WL, WH; 24.5)
    individual-expected-addendum.md   P1 to P5 (loan purpose, variant WP, cases WP1 to WP5, F11)
    individual-expected-addendum-2.md Q2 (case W18), Q4 (no dividend line without a dividend)
    individual-expected-addendum-3.md R1 to R6 and R10 (shapes, W19 to W21, WN, WZ, WD, WQ, names, hand-off)
    individual-expected-addendum-4.md T1 (variant WE: a share ending on a period's first day)

Also: the K95, K94 and K92 run A, B, C and C2 books stdout and books reports are equal to the hashes pinned here
(the plugin's outputs before B7; K95 stdout 382bb616); stdout is UTF-8 and LF under a cp1252 console.

    python -B test_books_individual.py      # BOOKS_DIR=<folder> picks the scripts under test
"""
import copy
import hashlib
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
DEFAULT = HERE if (HERE / "books.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
import books_report  # noqa: E402
from books_profile import BooksStop, check_profile  # noqa: E402
from money import load_json  # noqa: E402

HAND = next(p for p in (HERE / "individual-expected.md", HERE / "hand" / "individual-expected.md") if p.is_file())
AD1, AD2 = HAND.with_name("individual-expected-addendum.md"), HAND.with_name("individual-expected-addendum-2.md")
AD3 = HAND.with_name("individual-expected-addendum-3.md")
AD4 = HAND.with_name("individual-expected-addendum-4.md")
INPUTS = next(p for p in (HERE / "K93-books-individual.json", HERE / "inputs" / "K93-books-individual.json")
              if p.is_file()).parent
K93 = INPUTS / "K93-books-individual.json"
OTHER = next(p for p in (HERE / "inputs", PLUGIN / "evals" / "books" / "inputs") if (p / "K95-books-partnership.json").is_file())
K95, K94 = OTHER / "K95-books-partnership.json", OTHER / "K94-books-company.json"
PINS = {
    HAND: "6d151d5086d1f0b8f010dddb4ae0b32e35412eb4cfd2c799c2386ac5bc9a50c2",
    AD1: "adf876071927c66996dc4a9101a77d023df90fa279a8bb049d5a784933587ff5",
    AD2: "7b6f3a714920fcedc907b606c13fb07655b83c4e1a27c9e9b6e80948a89a1a5a",
    AD3: "b96302c01d3c3f9afc878de8a227d694b0d5156dfc4ff9eb88cdbf4c575d2054",
    AD4: "05f6b037c882cfb80ae35ebc053c097750a8f3b3ed29460aa7aa341d06aa6845",
    K93: "a2c4423c1db2e2dd22cad60c3d986931062d0b3232e5d2b8ba30bcead458b443",
    K95: "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    K94: "aba7e4dea92b2d326c4ec2b306baedc6c34c3afaa266b2d0fd6144a754ffb5c7",
}
# books.py stdout, books-report.md, books-report.json of the plugin before B7 (placed B6 scripts)
UNCHANGED = {
    "K95-books-partnership": ("382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8",
                              "b358ec00958d53e8895577872369150985fdf22d25c7e10cc95b6fe232971ba4",
                              "a0730296355c00e22a83a204d32214d675f9795420a70932ba53f1c1ec3eb187"),
    "K94-books-company": ("d0d189f20abadcfa0f11d590e4c042520b0bffcdc84570a760054fa0473583dc",
                          "6d67855cdedc127c26faf56c8ccb62ca3038161f1ae4aa6247f75ce3930b640c",
                          "30b8e6da981ca1e3eb84ada87fe2671ad0b834a6ab7cb15da1136dea5d50c9ee"),
    "K92-run-a": ("91a709d43ae3cc380f626e477cd49b57db33700f6386eb68829ca07ef8dad6ea",
                  "636343e5a4635036853995db89722acf19331db126a7658c250f321868eb9eee",
                  "c5ef7b3f42621235a429b6ec435cd5043f22cde80f6ab470c782ba793989f90e"),
    "K92-run-b": ("87d0d3a11b92a2b99d48026d8058ba0adbf9370d826314b7cec15d2cef60fd45",
                  "37ac47b4b97cd36a49cb0de2b550adf791a46def95bf7b8303971794aba11674",
                  "ae7cd59878eb644c4fe23e0bc098f49e02899e09a8969e918104aa675ae2f9c0"),
    "K92-run-c": ("284e9664ea1df083cc48ded6bc7609467a57e03318241f8d19b180c5c33b35e4",
                  "16c094de9d7f3cf27c961984ad28042d76f7276ef102890d7a566d1fc55e3100",
                  "498588244b8bff236e5e2d9e68906eef0186f2abe3803a3467916a529188506a"),
    "K92-run-c2": ("e83042bc74135c697d9d0c472baf3b3413fbf0705954dd0559a8aa0c5d8e21ff",
                   "81d78dd24c8e68741aaf018deba38fa89c2b226e63f66989ebbff4cca9a2af1c",
                   "12f77810ae7d33a045672b8336ddd9f6957402cd7d33a3bae65afc7121e91451"),
}
HT = HAND.read_text(encoding="utf-8")
A1T = AD1.read_text(encoding="utf-8")
A2T = AD2.read_text(encoding="utf-8")
A3T = AD3.read_text(encoding="utf-8")
A4T = AD4.read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sub(text, label):
    """The section whose heading starts with label, up to the next heading of the same or a higher level."""
    m = re.search(rf"^(#+) {re.escape(label)}.*?$", text, re.M)
    level = len(m.group(1))
    rest = text[m.end():]
    end = re.search(rf"^#{{1,{level}}} ", rest, re.M)
    return rest[:end.start()] if end else rest


def tables(text):
    out, cur = [], []
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip()[1:-1].split("|")]
            if not all(set(c) <= set("-") and c for c in cells):
                cur.append(cells)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def plain(cell):
    return cell.replace("**", "").strip()


def load(path=K93):
    return load_json(Path(path).read_text(encoding="utf-8"))


def bp(d):
    return d["books_profile"]


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def stop_of(d):
    try:
        books.run(d)
    except BooksStop as err:
        return err
    raise AssertionError("no stop")


def period(result, label):
    return next(p for p in result["periods"] if p["period"] == label)


def side(e, s):
    found = [(l["account"], l[s]["text"]) for l in e["lines"] if l[s]]
    if not found:
        return None
    if e["entry"][0] != "C" and len(found) == 1:
        return found[0][0]
    return "; ".join(f"{a} {t}" for a, t in found)


def cli(args, env=ENV, script="books.py"):
    return subprocess.run([sys.executable, "-B", str(TARGET / script), *map(str, args)], capture_output=True, env=env)


RESULT = books.run(load())
REPORT = books_report.report(load(), bp(load()), RESULT)


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, digest in PINS.items():
            self.assertEqual(sha(path), digest, path)

    def test_target(self):
        self.assertEqual(Path(books.__file__).resolve().parent, TARGET)
        self.assertEqual(Path(books_report.__file__).resolve().parent, TARGET)


class Books(unittest.TestCase):
    def test_journal(self):                                  # section 10
        for label, title in (("2024", "10.1 Period 2024"), ("2025", "10.2 Period 2025")):
            want = tables(sub(HT, title))[0][1:]
            got = period(RESULT, label)["journal"]
            self.assertEqual([w[0] for w in want], [e["entry"] for e in got])
            for w, e in zip(want, got):
                self.assertEqual(w[1], ", ".join(e["rows"]), e["entry"])
                dr, cr = side(e, "dr"), side(e, "cr")
                if dr is None and cr is None:
                    self.assertTrue(w[2].startswith("none") and w[3] == "", e["entry"])
                else:
                    self.assertEqual((w[2], w[3]), (dr, cr), e["entry"])
                self.assertEqual(w[4], e["amount"]["text"], e["entry"])

    def test_trial_balance(self):                            # section 12
        want = tables(sub(HT, "12. Trial balance"))[0][1:]
        for col, label in ((1, "2024"), (3, "2025")):
            p = period(RESULT, label)
            got = {x["account"]: x["balance"] for x in p["trial_balance"]}
            self.assertEqual([w[0].split()[0] for w in want[:-1]], list(got))
            for w in want[:-1]:
                dr, cr = w[col], w[col + 1]
                b = got[w[0].split()[0]]
                value = dr or cr
                self.assertEqual(b["text"], value, (label, w[0]))
                self.assertEqual(b["side"], "nil" if value == "0.00" else "Dr" if dr else "Cr", (label, w[0]))
            self.assertEqual(plain(want[-1][col]), p["trial_balance_totals"]["dr"]["text"])
            self.assertEqual(plain(want[-1][col + 1]), p["trial_balance_totals"]["cr"]["text"])

    def test_ledgers(self):                                  # section 11
        want = tables(sub(HT, "11. Ledgers"))[0][1:]
        for w in want:
            if w[1] == "each":
                continue
            p = period(RESULT, w[1])
            led = {x["account"]: x for x in p["ledgers"]}
            acc = w[0].split()[0]
            got = led[acc]["closing"] if acc in led else {"side": "nil", "text": "0.00"}
            self.assertEqual(w[4], "nil" if got["side"] == "nil" else f"{got['side']} {got['text']}", w)

    def test_flags(self):                                    # section 17 with addendum P5
        want = {r[0]: re.findall(r"`([^`]+)`", r[1]) for r in tables(sub(HT, "17. Flags"))[0][1:]}
        want["2025"] = re.findall(r"^  - `([^`]+)`$", sub(A1T, "P5."), re.M)
        self.assertEqual(len(want["2025"]), 4)
        for label in ("2024", "2025"):
            self.assertEqual(want[label], [f"{f['code']}: {f['text']}" for f in period(RESULT, label)["flags"]])

    def test_tie_out(self):                                  # section 18
        want = tables(sub(HT, "18. Month-end tie-out"))[0][1:]
        got = {(t["account"], t["month_end"]): t["ledger"]["text"] for t in RESULT["tie_out"]}
        self.assertEqual(len(got), 42)
        for w in want:
            self.assertEqual(got[("BK1", w[0])], w[1].split()[0])
            self.assertEqual(got[("BK2", w[0])], w[2].split()[0])

    def test_share_counted_once(self):                       # section 14
        text = sub(HT, "14. Income by source")
        self.assertIn("income from PTN1 is 71,250.35, cash received 30,000.00", text)
        shares = sum(books_report.X(s["amount"]) for p in REPORT["periods"] for s in p["income_by_source"]["sources"]
                     if s["kind"] == "partnership_share")
        cash = sum(books_report.X(p["cash_flow"]["total"]["Partnership drawings"]) for p in REPORT["periods"])
        self.assertEqual((books.text(shares), books.text(cash)), ("71,250.35", "30,000.00"))
        led = {x["account"]: x for x in period(RESULT, "2025")["ledgers"]}
        self.assertEqual(led["1600:PTN1"]["closing"]["text"], books.text(shares - cash))


class Report(unittest.TestCase):
    def rp(self, label):
        return next(p for p in REPORT["periods"] if p["period"] == label)

    def test_profit_and_loss(self):                          # section 13
        want = tables(sub(HT, "13. Profit and loss account"))[0][1:]
        for col, label in ((1, "2024"), (2, "2025")):
            pl = self.rp(label)["profit_and_loss"]
            got = [(x["name"], x["amount"]["text"]) for x in pl["lines"][:2]] + [("Total income", pl["total_income"]["text"])]
            got += [(x["name"], x["amount"]["text"]) for x in pl["lines"][2:]]
            got += [("Total expenses", pl["total_expenses"]["text"]),
                    ("Cash-basis profit of the business", pl["profit"]["text"])]
            self.assertEqual([(plain(w[0]), plain(w[col])) for w in want], got)

    def test_income_by_source(self):                         # section 14 and addendum 2 Q4
        t1, t2 = tables(sub(HT, "14. Income by source"))[:2]
        for col, label in ((1, "2024"), (2, "2025")):
            ib = self.rp(label)["income_by_source"]
            self.assertEqual(plain(t1[1][col]), ib["business"]["text"])
            shares = [s for s in ib["sources"] if s["kind"] == "partnership_share"]
            divs = [s for s in ib["sources"] if s["kind"] == "dividend"]
            self.assertEqual([s["amount"]["text"] for s in shares], [t1[2][col]])
            self.assertEqual(t1[3][col], books.text(sum((books_report.X(s["amount"]) for s in divs), 0)))
            self.assertEqual(len(divs), 0 if t1[3][col] == "0.00" else 1)      # Q4: no line without a dividend
            self.assertEqual(plain(t1[4][col]), ib["total"]["text"])
            got = [x["amount"]["text"] for x in ib["not_income"]]
            self.assertEqual([w[col].split()[0] for w in t2[1:]], got)
            self.assertEqual([w[0].split(" (")[0] for w in t2[1:]], [x["line"].split(" (")[0] for x in ib["not_income"]])
        self.assertEqual(self.rp("2025")["income_by_source"]["sources"][0]["detail"],
                         "PTN1, partner P2, 2025-01-01 to 2025-12-31")
        self.assertEqual(self.rp("2025")["income_by_source"]["sources"][1]["detail"], "DIV1")

    def test_financial_position(self):                       # section 15
        want = tables(sub(HT, "15. Statement of financial position"))[0][1:]
        for col, label in ((1, "2024"), (2, "2025")):
            fp = self.rp(label)["financial_position"]
            got = [(x["name"], x["amount"]["text"]) for x in fp["assets"]] + [("Total assets", fp["total_assets"]["text"])]
            got += [(x["name"], x["amount"]["text"]) for x in fp["liabilities"]]
            got += [("Total liabilities", fp["total_liabilities"]["text"]), ("Net assets", fp["net_assets"]["text"])]
            got += [(x["name"], x["amount"]["text"]) for x in fp["equity"]] + [("Total equity", fp["total_equity"]["text"])]
            self.assertEqual([(plain(w[0]), plain(w[col])) for w in want], got)
            self.assertIsNone(fp["rounding_difference"])

    def test_cash_flow(self):                                # section 19
        want = tables(sub(HT, "19. Monthly cash flow"))[0]
        head = want[0]
        months = {m["month"]: m for p in REPORT["periods"] for m in p["cash_flow"]["months"]}
        totals = {p["period"]: p["cash_flow"]["total"] for p in REPORT["periods"]}
        self.assertEqual(list(totals["2024"]), list(books_report.IND_IN + books_report.IND_OUT) + ["Net", "Closing cash"])
        seen = []
        for w in want[1:]:
            key = plain(w[0])
            got = totals[key] if key in totals else months[key]
            seen.append(key)
            for name, cell in zip(head[1:], w[1:]):
                self.assertEqual(plain(cell), books_report.dash(got[name]), (key, name))
            shown = {c for c in got if c not in head and c != "month" and books_report.X(got[c]) != 0}
            self.assertEqual(shown, set(), key)
        self.assertEqual(sorted(k for k in seen if "-" in k), sorted(months))

    def test_ledgers_handoff_clarifications(self):           # section 20
        text = sub(HT, "20. B3 report")
        cust = re.search(r"\*\*Customer ledger:\*\* (.*)", text).group(1)
        supp = re.search(r"\*\*Supplier ledger:\*\* (.*)", text).group(1)
        for label in ("2024", "2025"):
            p = self.rp(label)
            part = lambda s: s.split(" 2025 ")[0 if label == "2024" else 1]   # noqa: E731
            self.assertEqual(re.findall(r"(CUS\d) (K93-\d+) ([\d,]+\.\d\d)", part(cust)),
                             [(g["code"], x["row"], x["amount"]["text"]) for g in p["customer_ledger"] for x in g["rows"]])
            self.assertEqual(re.findall(r"(SUP\d) (K93-\d+) ([\d,]+\.\d\d)", part(supp)),
                             [(g["code"], x["row"], x["amount"]["text"]) for g in p["supplier_ledger"] for x in g["rows"]])
            self.assertEqual((p["unassigned_receipts"], p["unassigned_payments"]), ([], []))
        hand = tables(text)[0][1:]
        self.assertEqual([[w[0], w[1], w[2], w[3], w[4]] for w in hand],
                         [[f"{h['start']} to {h['end']}", h["profit"]["text"], h["partnership_shares"]["text"],
                           h["dividends"]["text"], h["total_income"]["text"]] for h in REPORT["handoff"]])
        cl = REPORT["clarifications"]
        self.assertEqual(tables(text)[1][1:], [[x["row"], x["date"], x["account"], f"{x['amount']['text']} {x['side']}",
                                                x["narration"], x["why"], x["question"]] for x in cl["listed"]])
        self.assertEqual(re.search(r"Count: `([^`]+)`", text).group(1), cl["count_line"])
        self.assertEqual(cl["resolved"], [])

    def test_markdown_sections(self):                        # the B3 markdown gains income by source (set here)
        md = books_report.markdown(REPORT)
        self.assertEqual(md.count("### Income by source"), 2)
        self.assertIn("| **Cash-basis profit of the business for the period** | **70,450.55** |", md)
        self.assertIn("| Dividends received: DIV1 | 9,000.00 |", md)
        self.assertIn("| 2025-01-01 to 2025-12-31 | 70,450.55 | 25,000.10 | 9,000.00 | 104,450.65 |", md)
        self.assertIn("| Own-account transfers received (left out: money moved between own accounts) | 30,000.00 |", md)


def expected(cell):
    code = cell.split(",")[0].strip()
    ref = re.search(r"ref `([^`]+)`", cell)
    det = re.search(r"detail `([^`]+)`", cell)
    first = re.search(r"`([^`]+)`", cell)
    return code, ref.group(1) if ref else None, det.group(1) if det else first.group(1)


def w_case(case):
    """The change of each 24.1 case (and addendum 2 Q2's W18), applied to a fresh input."""
    d = load(K95) if case in ("W4", "W12a", "W12b", "W12c", "W12d", "W16") else load(K94) if case == "W12e" else load()
    p = bp(d)
    one = {"supplied_by": "synthetic", "date": "2026-11-27"}
    if case == "W1":
        p["partners"] = [{"code": "P1", "share": "1", "from": "2024-04-01", "to": None, **one}]
    elif case == "W2":
        p["directors"] = [{"code": "D1", "from": "2024-04-01", "to": None, **one}]
    elif case == "W3":
        next(c for c in p["counterparties"] if c["code"] == "FAM1")["drawings_partner"] = "P1"
    elif case == "W4":
        p["partnership_shares"] = []
    elif case == "W5":
        p["partnership_shares"][0]["start"] = "2025-01-01"
    elif case == "W6":
        p["partnership_shares"][1]["id"] = "PS1"
    elif case == "W7":
        p["partnership_shares"][0]["amount"] = Decimal("46250.255")
    elif case == "W8":
        p["partnership_shares"][1].update(start="2026-01-01", end="2026-12-31")
    elif case == "W9":
        p["partnership_shares"][0]["partnership"] = "PTN9"
    elif case == "W10":
        p["partnership_shares"][0]["partnership"] = "CUS1"
    elif case == "W11":
        row(d, "K93-011")["counterparty"] = "FAM1"
    elif case in ("W12a", "W12b", "W12c"):
        row(d, "K95-103")["category"] = {"W12a": "capital_introduced", "W12b": "dividend_received",
                                         "W12c": "partnership_drawing"}[case]
    elif case == "W12d":
        row(d, "K95-105")["category"] = "gift_given"
    elif case == "W12e":
        row(d, "K94-101")["category"] = "capital_introduced"
    elif case == "W13":
        row(d, "K93-014")["category"] = "capital_introduced"
    elif case == "W14":
        row(d, "K93-012")["counterparty"] = "CUS1"
    elif case == "W15":
        row(d, "K93-104")["counterparty"] = None
    elif case == "W16":
        row(d, "K95-010")["category"] = "family_support"
    elif case == "W17":
        row(d, "K93-152")["category"] = "gift_given"
    elif case == "W18":
        row(d, "K93-153")["counterparty"] = "GFT9"
    else:
        raise AssertionError(case)
    return d


class Variants(unittest.TestCase):
    def test_w_cases(self):                                  # 24.1 and addendum 2 Q2
        rows = tables(sub(HT, "24.1 Profile and books stops"))[0][1:] + tables(sub(A2T, "Q2."))[0][1:]
        self.assertEqual([r[0] for r in rows], ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W10", "W11",
                                                "W12a", "W12b", "W12c", "W12d", "W12e", "W13", "W14", "W15", "W16",
                                                "W17", "W18"])
        for case, _, cell in rows:
            with self.subTest(case=case):
                code, ref, detail = expected(cell)
                err = stop_of(w_case(case))
                self.assertEqual((err.code, err.ref, err.reason), (code, ref, detail))

    def test_wl_loss_share(self):                            # 24.2
        text = sub(HT, "24.2 Variant WL")
        d = load()
        bp(d)["partnership_shares"][1]["amount"] = Decimal("-25000.1")
        r = books.run(d)
        rep = books_report.report(d, bp(d), r)
        p, q = period(r, "2025"), rep["periods"][1]
        n = next(e for e in p["journal"] if e["entry"] == "N25-1")
        self.assertEqual((side(n, "dr"), side(n, "cr")), ("4200", "1600:PTN1"))
        self.assertIn("total 54,450.45", text)
        self.assertEqual(q["income_by_source"]["total"]["text"], "54,450.45")
        self.assertEqual(q["income_by_source"]["sources"][0]["amount"]["text"], "-25,000.10")
        fp = q["financial_position"]
        self.assertIn("`Partnership PTN1: drawn ahead of share` 8,749.85", text)
        self.assertIn(("Partnership PTN1: drawn ahead of share", "8,749.85"),
                      [(x["name"], x["amount"]["text"]) for x in fp["liabilities"]])
        self.assertEqual(fp["liabilities"][-1]["name"], "Partnership PTN1: drawn ahead of share")
        self.assertNotIn("Partnership PTN1: share not yet drawn", [x["name"] for x in fp["assets"]])
        self.assertEqual((fp["total_assets"]["text"], fp["total_liabilities"]["text"], fp["net_assets"]["text"]),
                         ("246,101.05", "57,749.85", "188,351.20"))
        self.assertEqual(fp["equity"][-1]["amount"]["text"], "161,351.20")
        c1 = next(e for e in p["journal"] if e["entry"] == "C25-1")
        self.assertIn(f"C25-1: Dr 4000 120,000.00; Dr 4300 9,000.00 | Cr 4200 25,000.10; Cr 5000 35,000.00; 6100 50.00; "
                      "6300 4,500.00; 6400 9,999.45; 3900 54,450.45", text)
        self.assertEqual((side(c1, "dr"), side(c1, "cr")),
                         ("4000 120,000.00; 4300 9,000.00",
                          "4200 25,000.10; 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45; 3900 54,450.45"))
        f10 = re.search(r"F10 for 2025: `([^`]+)`", text).group(1)
        self.assertIn(f10, [f"{f['code']}: {f['text']}" for f in p["flags"]])
        self.assertEqual(period(r, "2024")["journal"], period(RESULT, "2024")["journal"])

    def test_wh_held_out(self):                              # 24.3
        text = sub(HT, "24.3 Variant WH")
        d = load()
        row(d, "K93-053")["category"] = "funds_held_out"
        r = books.run(d)
        flags = [f"{f['code']}: {f['text']}" for f in period(r, "2024")["flags"]]
        self.assertEqual(flags[0], re.search(r"2024 flags: `([^`]+)`", text).group(1))
        self.assertEqual(flags[1:], [f"{f['code']}: {f['text']}" for f in period(RESULT, "2024")["flags"]])
        self.assertEqual(period(r, "2024")["trial_balance"], period(RESULT, "2024")["trial_balance"])
        cl = books_report.report(d, bp(d), r)["clarifications"]
        first = cl["listed"][0]
        self.assertEqual((first["row"], first["reasons"]), ("K93-053", ["H"]))
        quoted = re.findall(r"`([^`]+)`", text.split("B3 clarification list:")[1])
        self.assertEqual((first["why"], first["question"], cl["count_line"]), tuple(quoted[:3]))

    def test_partner_report_refuses(self):                   # 24.5
        want = re.search(r"stderr `([^`]+)`", sub(HT, "24.5 Partner report")).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            p = cli([K93, "--out", Path(tmp) / "o"], script="books_partners.py")
            self.assertEqual((p.returncode, p.stdout, p.stderr.decode().strip()), (1, b"", want))
            self.assertFalse((Path(tmp) / "o").exists())


class Purpose(unittest.TestCase):                            # addendum P1 to P4
    def wp(self):
        d = load()
        bp(d)["loans"][0]["purpose"] = "personal"
        return d

    def test_k93_change_is_purpose_only(self):              # P2
        d = load()
        self.assertEqual(bp(d)["loans"][0]["purpose"], "business")

    def test_wp_2024(self):                                  # P3
        d = self.wp()
        r = books.run(d)
        rep = books_report.report(d, bp(d), r)
        p, q = period(r, "2024"), rep["periods"][0]
        want = {w[0]: w[2] for w in tables(sub(A1T, "P3."))[0][1:]}
        j = next(e for e in p["journal"] if e["entry"] == "J24-10")
        self.assertEqual(want["J24-10"], f"Dr 2101 25,000.00; Dr 3300 1,250.00; Cr 1010 {j['amount']['text']}")
        self.assertEqual(side(j, "dr"), "2101 25,000.00; 3300 1,250.00")
        tb = {x["account"]: x["balance"]["text"] for x in p["trial_balance"]}
        self.assertEqual((tb["6800"], tb["3300"]), (want["6800 Interest paid (TB and P&L)"],
                                                    want["3300 Drawings before closing"].split()[1]))
        self.assertEqual(p["trial_balance_totals"]["dr"]["text"], "331,250.75")
        pl = q["profit_and_loss"]
        self.assertEqual((pl["total_expenses"]["text"], pl["profit"]["text"]),
                         (want["Total expenses of the business"], want["Cash-basis profit of the business"]))
        ib = q["income_by_source"]
        self.assertEqual((ib["business"]["text"], ib["total"]["text"]),
                         (want["Income by source: business"], plain(want["**Total income from all sources**"])))
        c = {e["entry"]: e for e in p["journal"]}
        self.assertIn(f"3900 {side(c['C24-1'], 'cr').split('3900 ')[1]}", want["C24-1"])
        self.assertNotIn("6800", side(c["C24-1"], "cr"))
        self.assertIn("123,150.75", want["C24-2 `result`"])
        self.assertEqual(side(c["C24-2"], "cr"), "3200 123,150.75")
        self.assertEqual(side(c["C24-3"], "cr"), "3200 50,000.00")
        self.assertEqual(side(c["C24-4"], "dr"), "3200 26,250.00")
        led = {x["account"]: x for x in p["ledgers"]}
        self.assertEqual(led["3200"]["closing"]["text"], want["Owner's capital: closing"])
        self.assertEqual([f["code"] for f in p["flags"]], ["F3", "F5", "F10"])
        flow = q["cash_flow"]
        aug = next(m for m in flow["months"] if m["month"] == "2024-08")
        self.assertEqual((aug["Interest"]["text"], aug["Drawings"]["text"], aug["Net"]["text"]),
                         ("0.00", "1,250.00", "-11,250.00"))
        self.assertEqual((flow["total"]["Interest"]["text"], flow["total"]["Drawings"]["text"],
                          flow["total"]["Operating"]["text"], flow["total"]["Net"]["text"]),
                         ("0.00", "26,250.00", "50,100.00", "228,650.50"))
        h = rep["handoff"][0]
        self.assertIn(f"`2024-04-01 to 2024-12-31 | {h['profit']['text']} | {h['partnership_shares']['text']} | "
                      f"{h['dividends']['text']} | {h['total_income']['text']}`", A1T)
        self.assertEqual(period(r, "2025")["journal"], period(RESULT, "2025")["journal"])     # 2025 does not move
        self.assertEqual(rep["periods"][1]["financial_position"], REPORT["periods"][1]["financial_position"])
        self.assertEqual(q["financial_position"], REPORT["periods"][0]["financial_position"])

    def test_wp_cases(self):                                 # P4
        rows = {r[0]: r[2] for r in tables(sub(A1T, "P4."))[0][1:]}
        changes = {r[0]: r[1] for r in tables(sub(A1T, "P4."))[0][1:]}
        d = load()
        del bp(d)["loans"][0]["purpose"]
        self.assertEqual(expected(rows["WP1"]), self.stop(d))
        d = load()
        bp(d)["loans"][0]["purpose"] = "car"
        self.assertEqual(expected(rows["WP2"]), self.stop(d))
        self.assertIsNone(check_profile(bp(load(K95))))      # WP3
        self.assertIsNone(check_profile(bp(load(K94))))      # WP4
        p = bp(load(K94))
        p["loans"] = [load_json(re.search(r"\(`(\{.*?\})`\)", changes["WP4"]).group(1))]
        self.assertIsNone(check_profile(p))
        d = load(K95)
        bp(d)["loans"][0]["purpose"] = "business"
        self.assertEqual(expected(rows["WP5"]), self.stop(d))

    def stop(self, d):
        with self.assertRaises(BooksStop) as ctx:
            check_profile(bp(d))
        return ctx.exception.code, ctx.exception.ref, ctx.exception.reason

    def test_personal_loan_with_no_split(self):              # P1.3: F1 unchanged
        d = self.wp()
        r = books.run(d)
        self.assertEqual(period(r, "2025")["flags"], period(RESULT, "2025")["flags"])


class CommandLine(unittest.TestCase):
    def test_k93_stdout(self):                               # UTF-8 and LF under a cp1252 console; two runs identical
        a, b = cli([K93], env=CP), cli([K93])
        self.assertEqual((a.returncode, a.stderr), (0, b""))
        self.assertEqual(a.stdout, b.stdout)
        self.assertNotIn(b"\r\n", a.stdout)
        self.assertEqual(a.stdout.decode("utf-8"), books.to_json(RESULT))

    def test_report_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            outs = []
            for n in (1, 2):
                p = cli([K93, "--out", Path(tmp) / str(n)], env=CP, script="books_report.py")
                self.assertEqual(p.returncode, 0, p.stderr)
                outs.append(((Path(tmp) / str(n) / "books-report.md").read_bytes(),
                             (Path(tmp) / str(n) / "books-report.json").read_bytes()))
                self.assertEqual(p.stdout.decode("utf-8").splitlines()[-1], REPORT["clarifications"]["count_line"])
            self.assertEqual(outs[0], outs[1])

    def test_unchanged_outputs(self):                        # section 27: K95, K94, K92 byte-identical
        inputs = next(p for p in (HERE / "inputs", PLUGIN / "evals" / "books" / "inputs") if (p / "K92-run-a.json").is_file())
        with tempfile.TemporaryDirectory() as tmp:
            for name, (out, md, js) in UNCHANGED.items():
                src = inputs / f"{name}.json"
                p = cli([src])
                self.assertEqual((p.returncode, hashlib.sha256(p.stdout).hexdigest()), (0, out), name)
                q = cli([src, "--out", Path(tmp) / name], script="books_report.py")
                self.assertEqual(q.returncode, 0, name)
                self.assertEqual((sha(Path(tmp) / name / "books-report.md"), sha(Path(tmp) / name / "books-report.json")),
                                 (md, js), name)


class Addendum3(unittest.TestCase):
    def test_shapes_and_rows(self):                          # R1 and R2
        rows = tables(sub(A3T, "R1."))[0][1:] + tables(sub(A3T, "R2."))[0][1:]
        changes = {"S1": ("id", 5), "S2": ("partner", ""), "S3": ("source", " "), "S4": ("partnership", None),
                   "S5": ("start", "2024-13-01"), "S6": ("end", "31-12-2024"), "S7": ("amount", "46250.25")}
        self.assertEqual([r[0] for r in rows], list(changes) + ["W19", "W20", "W21"])
        for case, _, cell in rows:
            with self.subTest(case=case):
                d = load()
                if case in changes:
                    key, value = changes[case]
                    bp(d)["partnership_shares"][0][key] = value
                elif case == "W19":
                    row(d, "K93-012")["counterparty"] = None
                else:
                    row(d, "K93-014").update(category="dividend_received" if case == "W20" else "partnership_drawing",
                                             counterparty="DIV1" if case == "W20" else "PTN1")
                err = stop_of(d)
                self.assertEqual((err.code, err.ref, err.reason), expected(cell))

    def run2025(self, change):
        d = load()
        change(d)
        r = books.run(d)
        return r, books_report.report(d, bp(d), r)["periods"][1], {e["entry"]: e for e in period(r, "2025")["journal"]}

    def test_wn_loss_year(self):                             # R3
        text = sub(A3T, "R3.")
        r, q, j = self.run2025(lambda d: bp(d)["partnership_shares"][1].update(amount=Decimal("-200000")))
        self.assertIn("total -120,549.45", text)
        self.assertEqual(q["income_by_source"]["total"]["text"], "-120,549.45")
        self.assertIn("C25-1: Dr 4000 120,000.00; 4300 9,000.00; 3900 120,549.45 / Cr 4200 200,000.00; 5000 35,000.00; "
                      "6100 50.00; 6300 4,500.00; 6400 9,999.45", text)
        self.assertEqual((side(j["C25-1"], "dr"), side(j["C25-1"], "cr")),
                         ("4000 120,000.00; 4300 9,000.00; 3900 120,549.45",
                          "4200 200,000.00; 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45"))
        self.assertEqual((side(j["C25-2"], "dr"), side(j["C25-2"], "cr")), ("3200 120,549.45", "3900 120,549.45"))
        fp = q["financial_position"]
        self.assertEqual((fp["equity"][-1]["name"], fp["equity"][-1]["amount"]["text"]),
                         ("Owner's capital account", "-13,648.70"))
        self.assertEqual((fp["liabilities"][-1]["name"], fp["liabilities"][-1]["amount"]["text"]),
                         ("Partnership PTN1: drawn ahead of share", "183,749.75"))
        self.assertEqual((fp["total_assets"]["text"], fp["total_liabilities"]["text"], fp["net_assets"]["text"]),
                         ("246,101.05", "232,749.75", "13,351.30"))

    def test_wz_nil_result(self):                            # R4
        r, q, j = self.run2025(lambda d: bp(d)["partnership_shares"][1].update(amount=Decimal("-79450.55")))
        self.assertEqual(q["income_by_source"]["total"]["text"], "0.00")
        self.assertEqual((side(j["C25-1"], "dr"), side(j["C25-1"], "cr")),
                         ("4000 120,000.00; 4300 9,000.00",
                          "4200 79,450.55; 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45"))
        self.assertIn("C25-2 `result`: no lines.", sub(A3T, "R4."))
        self.assertEqual(j["C25-2"]["lines"], [])
        self.assertEqual(q["financial_position"]["equity"][-1]["amount"]["text"], "106,900.75")

    @staticmethod
    def wd(d):
        row(d, "K93-152").update(category="drawings", counterparty=None)
        row(d, "K93-107")["category"] = "purchases"
        row(d, "K93-154")["category"] = "purchases"

    def test_wd_drawings_in_credit(self):                    # R5
        r, q, j = self.run2025(self.wd)
        self.assertEqual((q["profit_and_loss"]["total_expenses"]["text"], q["profit_and_loss"]["profit"]["text"]),
                         ("84,549.45", "35,450.55"))
        self.assertEqual(q["income_by_source"]["total"]["text"], "69,450.65")
        self.assertEqual((side(j["C25-4"], "dr"), side(j["C25-4"], "cr")), ("3300 7,000.00", "3200 7,000.00"))
        self.assertEqual([f["code"] for f in period(r, "2025")["flags"]], ["F1", "F5", "F10"])
        self.assertEqual([(x["name"], x["amount"]["text"]) for x in q["financial_position"]["equity"]],
                         [("Gifts received", "15,000.00"), ("Family support received", "0.00"),
                          ("Owner's capital account", "223,351.40")])
        t = q["cash_flow"]["total"]
        self.assertEqual((t["Operating"]["text"], t["Drawings"]["text"], t["Family support in"]["text"], t["Net"]["text"]),
                         ("84,549.45", "-7,000.00", "0.00", "17,450.55"))

    def test_wq_nil_partnership(self):                       # R6
        d = load()
        bp(d)["counterparties"].insert(5, {"code": "PTN2", "role": "partnership", "supplied_by": "synthetic",
                                           "date": "2026-11-27"})
        r = books.run(d)
        rep = books_report.report(d, bp(d), r)
        for n, q in enumerate(rep["periods"]):
            names = [(x["name"], x["amount"]["text"]) for x in q["financial_position"]["assets"]]
            self.assertEqual(names[-2:], [("Partnership PTN1: share not yet drawn", ("26,250.25", "41,250.35")[n]),
                                          ("Partnership PTN2: share not yet drawn", "0.00")])
            self.assertEqual(q["financial_position"]["total_assets"],
                             REPORT["periods"][n]["financial_position"]["total_assets"])

    def test_names_and_handoff(self):                        # R10.2, R10.3 and section 2
        names = {r[0]: r[1] for r in tables(sub(HT, "2. Chart of accounts"))[0][1:]}
        tb = {x["account"]: x["name"] for x in period(RESULT, "2025")["trial_balance"]}
        for code in ("1600", "3100", "3170", "3200", "3300", "4200", "4300"):
            self.assertEqual(tb[code], names[code], code)
        led = {x["account"]: x["name"] for x in period(RESULT, "2025")["ledgers"]}
        self.assertEqual(led["1600:PTN1"], "Partnership PTN1: share not yet drawn")
        self.assertEqual([h["rounding_difference"] for h in REPORT["handoff"]], [None, None])
        self.assertEqual([list(h["shares"]) for h in REPORT["handoff"]], [[], []])
        self.assertEqual(len(REPORT["handoff"]), 2)
        md = books_report.markdown(REPORT)
        self.assertIn("| Share of partnership profit: PTN1, partner P2, 2025-01-01 to 2025-12-31 | 25,000.10 |", md)


class Addendum4(unittest.TestCase):
    def test_we_share_ends_on_the_first_day(self):          # T1
        text = re.search(r"^## T1\..*?(?=^## )", A4T, re.S | re.M).group(0)
        d = load()
        bp(d)["partnership_shares"][1].update(start="2025-01-01", end="2025-01-01")
        r = books.run(d)
        self.assertEqual(period(r, "2025")["journal"], period(RESULT, "2025")["journal"])
        self.assertEqual(period(r, "2025")["trial_balance"], period(RESULT, "2025")["trial_balance"])
        self.assertEqual(period(r, "2024"), period(RESULT, "2024"))
        want = [f"{f['code']}: {f['text']}" for f in period(RESULT, "2025")["flags"]]
        want[2] = re.search(r"F10 text differs: `([^`]+)`", text).group(1)
        self.assertEqual([f"{f['code']}: {f['text']}" for f in period(r, "2025")["flags"]], want)


if __name__ == "__main__":
    unittest.main()
