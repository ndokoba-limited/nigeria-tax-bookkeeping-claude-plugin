"""B6 tests: the company books (books.py, books_profile.py, books_report.py, books_partners.py) for K94.

Expected values are read from the hand files (sha256 pinned below):

    company-expected.md            sections 5, 8 to 19 and 21.4 to 21.5a
    company-expected-addendum.md   G1 (directors' loan accounts by the side of the balance)
    company-expected-addendum-2.md H1 (share_capital outside a company), H3 (the replaced profile test)
    company-expected-addendum-3.md J2 (the individual input error keeps its text)
    company-expected-erratum.md    K1 (the V10 count line)
    company-expected-addendum-4.md L1 (variant VZ: a loss year with no income)
    company-expected-addendum-5.md M4.3 (variant VN: a nil-result year), M5 (company F5, variant VGC)

Also: the K95 books stdout (382bb616), the K95 books report (md b358ec00, json a0730296) and every K92 run's
books and report outputs are equal to the plugin's own scripts; stdout is UTF-8 and LF under a cp1252 console.

    python -B test_books_company.py        # BOOKS_DIR=<folder> picks the scripts under test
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
DEFAULT = HERE if (HERE / "books.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
import books_profile  # noqa: E402
import books_report  # noqa: E402
from books_profile import BooksStop, check_profile  # noqa: E402
from money import load_json  # noqa: E402

HAND = next(p for p in (HERE / "company-expected.md", HERE / "hand" / "company-expected.md") if p.is_file())
AD1, AD2, AD3 = (HAND.with_name(f"company-expected-addendum{s}.md") for s in ("", "-2", "-3"))
ERRATUM = HAND.with_name("company-expected-erratum.md")
AD4 = HAND.with_name("company-expected-addendum-4.md")
AD5 = HAND.with_name("company-expected-addendum-5.md")
INPUTS = next(p for p in (HERE / "K94-books-company.json", HERE / "inputs" / "K94-books-company.json")
              if p.is_file()).parent
K94 = INPUTS / "K94-books-company.json"
PLUGIN_INPUTS = PLUGIN / "evals" / "books" / "inputs"
K95 = PLUGIN_INPUTS / "K95-books-partnership.json"
PINS = {
    HAND: "b59e05d86292086de299abd5d0541f9f5785936dfd7097a069dcc9543a0bf75b",
    AD1: "3249b028508223874c382f61f0463f2d4929490fed7e599ff78b3e96aa3a6fd6",
    AD2: "32a93e3ecc53ab688c0d1a609044bdc7b4af526cf6605478a5b9e0d60b0ccf8c",
    AD3: "8266eb77fc098c1d91fb95aab12672a9ba029a65b4e9080b507c1fc58b4efdf4",
    ERRATUM: "826e9c5e3ff57b7583a0c75ad3269e3291b1345a3bbd7d4485aa711e0cac21d1",
    AD4: "302ea368984af4a6f52a0050735c973ae988df4582aba9dcbbeab8d113a6cedb",
    AD5: "3cc79f858f69b6ca7158701d5eed2dc99826dea38ecff1d23c2ca62824427b15",
    K94: "aba7e4dea92b2d326c4ec2b306baedc6c34c3afaa266b2d0fd6144a754ffb5c7",
    K95: "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    PLUGIN / "evals" / "books" / "hand" / "books-expected.md":
        "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589",
}
K95_STDOUT_SHA256 = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
K95_REPORT = {"books-report.md": "b358ec00", "books-report.json": "a0730296"}
HT = HAND.read_text(encoding="utf-8")
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
PLUGIN_ENV = {**os.environ, "PYTHONPATH": str(SCRIPTS)}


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


def run_script(name, args, env=ENV, where=None):
    script = (where or TARGET) / name
    return subprocess.run([sys.executable, "-B", str(script)] + [str(a) for a in args], capture_output=True, env=env)


def side_text(bal):
    return "nil" if bal["side"] == "nil" else f"{bal['side']} {bal['text']}"


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, want in PINS.items():
            self.assertEqual(sha(path), want, path)

    def test_target(self):
        self.assertEqual(Path(books.__file__).resolve().parent, TARGET)
        self.assertEqual(Path(books_report.__file__).resolve().parent, TARGET)
        print(f"books.py under test: {TARGET / 'books.py'}", file=sys.stderr)


class K94Books(unittest.TestCase):
    """company-expected.md sections 8 to 18 and addendum G1."""

    @classmethod
    def setUpClass(cls):
        cls.d = load()
        cls.result = books.run(cls.d)
        cls.rep = books_report.report(cls.d, cls.d["books_profile"], cls.result)
        cls.p = {p["period"]: p for p in cls.result["periods"]}
        cls.r = {p["period"]: p for p in cls.rep["periods"]}

    def test_journal(self):                                   # section 9
        for label in ("2025", "2026"):
            want = md_tables(sub(HT, f"9.{1 if label == '2025' else 2}"))[0][1:]

            def side(e, key):
                xs = [(l["account"], l[key]["text"]) for l in e["lines"] if l[key]]
                if e["entry"].startswith("C") or len(xs) > 1:
                    return "; ".join(f"{a} {t}" for a, t in xs)
                return xs[0][0]
            got = [[e["entry"], ", ".join(e["rows"]), side(e, "dr"), side(e, "cr"), e["amount"]["text"]]
                   for e in self.p[label]["journal"]]
            self.assertEqual(got, want, label)

    def test_no_c3_and_shares(self):                         # section 4
        for p in self.result["periods"]:
            self.assertEqual(p["shares"], {})
            self.assertEqual([e["entry"][4:] for e in p["journal"] if e["entry"][0] == "C"], ["1", "2"])

    def test_cash_book(self):                                # section 8
        for label, n in (("2025", "8.1"), ("2026", "8.2")):
            want = md_tables(sub(HT, n))[0][1:]
            cb = self.r[label]["cash_book"][0]
            got = [[x["row"], x["date"], ", ".join(x["contra"]), x["receipt"]["text"] if x["receipt"] else "",
                    x["payment"]["text"] if x["payment"] else "", x["balance"]["text"]] for x in cb["rows"]]
            got.append(["Total", "", "", cb["receipts"]["text"], cb["payments"]["text"], cb["closing"]["text"]])
            self.assertEqual(got, want, label)

    def test_ledgers(self):                                  # section 10
        for r in md_tables(sub(HT, "10."))[0][1:]:
            acc, label, closing = r[0].split()[0], r[1], r[4]
            name = r[0][len(acc) + 1:]
            for lab in (("2025", "2026") if label == "each" else (label,)):
                led = {x["account"]: x for x in self.p[lab]["ledgers"]}
                if acc in led:
                    self.assertEqual(side_text(led[acc]["closing"]), closing, (acc, lab))
                    if name:
                        self.assertEqual(led[acc]["name"], name, (acc, lab))
                else:
                    self.assertEqual(closing, "nil", (acc, lab))
        self.assertNotIn("2700:D2", {x["account"] for p in self.result["periods"] for x in p["ledgers"]})

    def test_trial_balance(self):                            # section 11
        t = md_tables(sub(HT, "11."))[0]
        for r in t[1:]:
            if "," in r[0] or r[0].startswith("**"):
                continue
            acc = r[0].split()[0]
            for lab, dr, cr in (("2025", r[1], r[2]), ("2026", r[3], r[4])):
                tb = {x["account"]: x["balance"] for x in self.p[lab]["trial_balance"]}
                want = "nil" if "0.00" in (dr, cr) else (f"Dr {dr}" if dr else f"Cr {cr}")
                self.assertEqual(side_text(tb[acc]), want, (acc, lab))
        order = [x["account"] for x in self.p["2026"]["trial_balance"]]
        self.assertEqual(order[:8], ["1010", "1500", "2200", "2300", "2400", "2700", "3010", "3150"])
        self.assertEqual(order[8], "3800")
        totals = t[-1]
        for lab, dr in (("2025", totals[1]), ("2026", totals[3])):
            self.assertEqual(f"**{self.p[lab]['trial_balance_totals']['dr']['text']}**", dr)
            self.assertEqual(self.p[lab]["trial_balance_totals"]["dr"], self.p[lab]["trial_balance_totals"]["cr"])

    def test_profit_and_loss(self):                          # section 12
        for r in md_tables(sub(HT, "12."))[0][1:]:
            name = r[0].strip("*")
            for lab, want in (("2025", r[1].strip("*")), ("2026", r[2].strip("*"))):
                pl = self.r[lab]["profit_and_loss"]
                got = {x["name"]: x["amount"]["text"] for x in pl["lines"]}
                got.update({"Total income": pl["total_income"]["text"], "Total expenses": pl["total_expenses"]["text"],
                            "Cash-basis profit": pl["profit"]["text"]})
                self.assertEqual(got[name], want, (name, lab))

    def test_financial_position(self):                       # addendum G1 (replaces section 13)
        t = md_tables(AD1.read_text(encoding="utf-8").split("Section 13 becomes:")[1])[0]
        for col, lab in ((1, "2025"), (2, "2026")):
            want = [(r[0].strip("*"), r[col].strip("*")) for r in t[1:] if r[col] != "(not listed)"]
            fp = self.r[lab]["financial_position"]
            got = ([(x["name"], x["amount"]["text"]) for x in fp["assets"]] + [("Total assets", fp["total_assets"]["text"])]
                   + [(x["name"], x["amount"]["text"]) for x in fp["liabilities"]]
                   + [("Total liabilities", fp["total_liabilities"]["text"]), ("Net assets", fp["net_assets"]["text"])]
                   + [(x["name"], x["amount"]["text"]) for x in fp["equity"]]
                   + [("Total equity", fp["total_equity"]["text"])])
            self.assertEqual(got, want, lab)
            self.assertIsNone(fp["rounding_difference"])
        owed = next(x for x in self.r["2026"]["financial_position"]["assets"] if x["name"].startswith("Owed"))
        self.assertEqual(owed["account"], "2700:D1")

    def test_flags(self):                                    # section 15
        for r in md_tables(sub(HT, "15."))[0][1:]:
            want = re.findall(r"`([^`]+)`", r[1])
            self.assertEqual([f"{f['code']}: {f['text']}" for f in self.p[r[0]]["flags"]], want, r[0])

    def test_tie_out(self):                                  # section 16
        want = {}
        for r in md_tables(sub(HT, "16."))[0][1:]:
            for d, v in ((r[0], r[1]), (r[2], r[3])):
                if d:
                    want[d] = v
        got = {x["month_end"]: x["ledger"]["text"] for x in self.result["tie_out"]}
        self.assertEqual(got, want)
        self.assertTrue(all(x["ledger"] == x["statement"] for x in self.result["tie_out"]))
        self.assertEqual(len(want), int(re.search(r"(\d+) month ends, one account", HT).group(1)))

    def test_cash_flow(self):                                # section 17
        order = re.search(r"\*\*Company columns \(set here\).\*\* The order is ([^.]+)\.", HT).group(1)
        cols = [c.strip() for c in order.split(",")]
        self.assertEqual(list(self.r["2025"]["cash_flow"]["total"]), cols)
        t = md_tables(sub(HT, "17."))[0]
        head = t[0]
        for r in t[1:]:
            label = r[0].strip("*")
            lab = label[:4]
            cf = self.r[lab]["cash_flow"]
            got = cf["total"] if label == lab else next(m for m in cf["months"] if m["month"] == label)
            for c, v in zip(head[1:], r[1:]):
                self.assertEqual(books_report.dash(got[c]), v.strip("*"), (label, c))
            for c in cols:
                if c not in head:
                    self.assertEqual(got[c]["text"], "0.00", (label, c))
        self.assertEqual(sum(len(self.r[lab]["cash_flow"]["months"]) for lab in ("2025", "2026")), len(t) - 3)

    def test_handoff(self):                                  # section 18
        want = md_tables(sub(HT, "18."))[0]
        md = books_report.markdown(self.rep)
        self.assertIn("\n".join(["| " + " | ".join(r) + " |" for r in want[:1]] + ["|---|---|"]
                                + ["| " + " | ".join(r) + " |" for r in want[1:]]), md)
        for h in self.rep["handoff"]:
            self.assertEqual((h["shares"], h["rounding_difference"]), ({}, None))

    def test_b3_ledgers_and_clarifications(self):            # section 19
        s19 = sub(HT, "19.")

        def entries(head):                                   # "SUP1 K94-004 120,000.00, K94-008 25,000.00"
            block = s19.split(f"- **{head}:**")[1].split("- **")[0]
            out = []
            for line in block.splitlines():
                if "unassigned" in line:
                    continue
                code = None
                for tok in re.finditer(r"(CUS\d|SUP\d)? ?(K94-\d+) ([\d,]+\.\d\d)", line):
                    code = tok.group(1) or code
                    out.append((code, tok.group(2), tok.group(3)))
            return out
        cust, supp = entries("Customer ledger"), entries("Supplier ledger")
        got_c = [(g["code"], x["row"], x["amount"]["text"]) for lab in ("2025", "2026")
                 for g in self.r[lab]["customer_ledger"] for x in g["rows"]]
        got_s = [(g["code"], x["row"], x["amount"]["text"]) for lab in ("2025", "2026")
                 for g in self.r[lab]["supplier_ledger"] for x in g["rows"]]
        self.assertEqual((got_c, got_s), (cust, supp))
        for lab in ("2025", "2026"):
            self.assertEqual((self.r[lab]["unassigned_receipts"], self.r[lab]["unassigned_payments"]), ([], []))
        cl = self.rep["clarifications"]
        self.assertEqual(cl["listed"], [])
        self.assertEqual([(x["row"], x["reason"]) for x in cl["resolved"]],
                         [("K94-001", re.search(r"reason `([^`]+)`", s19).group(1))])

    def test_report_cli_cp1252_and_two_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            outs = [Path(tmp) / "Ọ-a", Path(tmp) / "b"]
            ps = [run_script("books_report.py", [K94, "--out", o], env={**ENV, "PYTHONIOENCODING": "cp1252"})
                  for o in outs]
            for p in ps:
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertNotIn(b"\r", p.stdout)
            self.assertIn(f"Wrote {outs[0] / 'books-report.md'}\n".encode("utf-8"), ps[0].stdout)
            for name in ("books-report.md", "books-report.json"):
                self.assertEqual((outs[0] / name).read_bytes(), (outs[1] / name).read_bytes())


class Unchanged(unittest.TestCase):
    """company-expected.md section 23: K95 and K92 outputs equal the plugin's own scripts."""

    def test_k95(self):
        self.assertEqual(hashlib.sha256(run_script("books.py", [K95]).stdout).hexdigest(), K95_STDOUT_SHA256)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run_script("books_report.py", [K95, "--out", Path(tmp) / "r"]).returncode, 0)
            for name, want in K95_REPORT.items():
                self.assertEqual(sha(Path(tmp) / "r" / name)[:8], want, name)

    def test_k92_runs(self):
        for run in ("a", "b", "c", "c2"):
            src = PLUGIN_INPUTS / f"K92-run-{run}.json"
            self.assertEqual(run_script("books.py", [src]).stdout,
                             run_script("books.py", [src], env=PLUGIN_ENV, where=SCRIPTS).stdout, run)
            with tempfile.TemporaryDirectory() as tmp:
                run_script("books_report.py", [src, "--out", Path(tmp) / "t"])
                run_script("books_report.py", [src, "--out", Path(tmp) / "p"], env=PLUGIN_ENV, where=SCRIPTS)
                for name in ("books-report.md", "books-report.json"):
                    self.assertEqual((Path(tmp) / "t" / name).read_bytes(), (Path(tmp) / "p" / name).read_bytes(),
                                     (run, name))


def stop_of(d):
    try:
        books.run(d)
    except BooksStop as err:
        return err
    raise AssertionError("no stop")


class Checks(unittest.TestCase):
    """company-expected.md 5 and 21.4, addendum 2 H1, addendum 3 J2."""

    def v(self, n):
        r = next(r for r in md_tables(sub(HT, "21.4"))[0][1:] if r[0] == f"V{n}")
        code = r[2].split(",")[0].split()[0]
        ref = re.search(r"ref `([^`]+)`", r[2])
        detail = [x for x in re.findall(r"`([^`]+)`", r[2]) if not ref or x != ref.group(1)]
        return code, (ref.group(1) if ref else None), (detail[0] if detail else None)

    def s5(self, n):
        return [x.strip("`") for x in md_tables(sub(HT, "5."))[0][n]]

    def check(self, d, code, ref, detail):
        err = stop_of(d)
        self.assertEqual((err.code, err.ref if ref is not None else None), (code, ref))
        if detail is not None:
            self.assertEqual(err.reason, detail)

    def test_v1_v2_v3(self):
        d = load()
        del d["books_profile"]["directors"]
        code, ref, _ = self.v(1)
        self.check(d, code, ref, self.s5(1)[2])
        k95 = load(K95)
        k95["books_profile"]["directors"] = load()["books_profile"]["directors"]
        code, ref, _ = self.v(2)
        self.check(k95, code, ref, self.s5(2)[2])
        d = load()
        d["books_profile"]["directors"].append(dict(d["books_profile"]["directors"][0]))
        self.check(d, *self.v(3))

    def test_v4_to_v7(self):
        for n, rid, change in ((4, "K94-009", {"counterparty": "SH1"}), (6, "K94-012", {"category": "share_capital",
                                                                                         "counterparty": "SH1"}),
                               (7, "K94-002", {"counterparty": "CUS1"})):
            d = load()
            row(d, rid).update(change)
            code, ref, detail = self.v(n)
            self.check(d, code, ref, detail)
        d = load()
        next(c for c in d["books_profile"]["counterparties"] if c["code"] == "FAM1")["drawings_partner"] = "SH1"
        self.check(d, *self.v(5))

    def test_v8_individual_and_v9(self):
        d = load()                                           # B7: individual-expected.md section 26
        d["books_profile"]["entity"]["value"] = "individual"
        del d["books_profile"]["directors"]
        self.check(d, "B1", "books_profile.counterparties[6].drawings_partner",
                   "drawings_partner is not used for an individual")
        d = load()
        d["books_profile"]["partners"] = [{"code": "D1", "share": "1", "from": "2025-04-01", "to": None,
                                           "supplied_by": "synthetic", "date": "2026-11-27"}]
        self.check(d, *self.v(9))

    def test_h1_share_capital_outside_a_company(self):
        r = next(r for r in md_tables(AD2.read_text(encoding="utf-8"))[0][1:] if r[0] == "V11")
        d = load(K95)
        row(d, "K95-103")["category"] = "share_capital"
        self.check(d, "B4", re.search(r"ref `([^`]+)`", r[2]).group(1), re.search(r"detail `([^`]+)`", r[2]).group(1))

    def test_profile_partners_and_directors(self):           # addendum 2 H3, replaces test_partners_only_...
        p = load(K95)["books_profile"]
        p["entity"]["value"] = "company"
        with self.assertRaises(BooksStop) as ctx:
            check_profile(p)
        self.assertEqual(ctx.exception.ref, "books_profile.partners")
        del p["partners"]
        with self.assertRaises(BooksStop) as ctx:
            check_profile(p)
        self.assertEqual(ctx.exception.ref, "books_profile.directors")
        p["entity"]["value"] = "individual"
        for c in p["counterparties"]:                        # B7: individual-expected.md section 26
            c.pop("drawings_partner", None)
        for loan in p["loans"]:                              # B7: individual-expected-addendum-2.md Q1
            loan["purpose"] = "business"
        self.assertIsNone(check_profile(p))
        q = load()["books_profile"]
        q["directors"][0]["to"] = "2026-13-01"
        with self.assertRaises(BooksStop) as ctx:
            check_profile(q)
        self.assertEqual((ctx.exception.code, ctx.exception.ref), ("B1", "books_profile.directors[1].to"))
        q = load()["books_profile"]
        q["directors"][0]["code"] = 7
        with self.assertRaises(BooksStop) as ctx:
            check_profile(q)
        self.assertEqual(ctx.exception.ref, "books_profile.directors[1].code")
        q = load()["books_profile"]
        q["directors"][0]["from"] = None
        with self.assertRaises(BooksStop) as ctx:
            check_profile(q)
        self.assertEqual(ctx.exception.ref, "books_profile.directors[1].from")
        self.assertIn("shareholder", books_profile.ROLES)

    def test_v10_held_out_excess(self):                       # 21.5a
        s = sub(HT, "21.5a")
        d = load()
        row(d, "K94-109")["category"] = "funds_held_out"
        result = books.run(d)
        p26 = result["periods"][1]
        want_f2 = re.search(r"2026 flags: `([^`]+)`", s).group(1)
        self.assertEqual([f"{f['code']}: {f['text']}" for f in p26["flags"]][0], want_f2)
        self.assertEqual(p26["flags"][1]["code"], "F9")
        rep = books_report.report(d, d["books_profile"], result)
        cl = rep["clarifications"]
        why, question = re.findall(r"reason H, `([^`]+)`, question `([^`]+)`", s)[0]
        self.assertEqual([(x["row"], x["reasons"], x["why"], x["question"]) for x in cl["listed"]],
                         [("K94-109", ["H"], why, question)])
        self.assertEqual(cl["count_line"], re.search(r"Corrected count line: `([^`]+)`",
                                                     ERRATUM.read_text(encoding="utf-8")).group(1))   # erratum K1
        base = books.run(load())
        self.assertEqual(p26["trial_balance"], base["periods"][1]["trial_balance"])

    def test_vz_loss_year(self):                              # addendum 4, L1
        t = AD4.read_text(encoding="utf-8")
        d = load()
        row(d, "K94-101")["category"], row(d, "K94-101")["counterparty"] = "share_capital", "SH1"
        result = books.run(d)
        p26 = result["periods"][1]
        jr = {e["entry"]: e for e in p26["journal"]}
        c1 = re.search(r"C26-1 \(`close`\): Dr 3900 ([\d,.]+); Cr (.+?)\. Amount ([\d,.]+)\.", t)
        self.assertEqual([(l["account"], l["dr"]["text"]) for l in jr["C26-1"]["lines"] if l["dr"]], [("3900", c1.group(1))])
        self.assertEqual("; ".join(f"{l['account']} {l['cr']['text']}" for l in jr["C26-1"]["lines"] if l["cr"]),
                         c1.group(2).replace(", ", "; "))
        c2 = re.search(r"C26-2 \(`retain`\): Dr 3800 ([\d,.]+), Cr 3900 ([\d,.]+)\.", t)
        self.assertEqual([(l["account"], (l["dr"] or l["cr"])["text"], bool(l["dr"])) for l in jr["C26-2"]["lines"]],
                         [("3800", c2.group(1), True), ("3900", c2.group(2), False)])
        self.assertEqual(jr["C26-2"]["rows"], ["retain"])
        led = {x["account"]: x for x in p26["ledgers"]}
        self.assertEqual(side_text(led["3010"]["closing"]), "Cr " + re.search(r"= Cr ([\d,.]+)\.\n- 3800", t).group(1))
        self.assertEqual(side_text(led["3800"]["closing"]), "Cr " + re.search(r"3800 Retained result: .* = Cr ([\d,.]+)\.",
                                                                              t).group(1))
        rep = books_report.report(d, d["books_profile"], result)
        fp = rep["periods"][1]["financial_position"]
        eq = re.search(r"equity: share capital ([\d,.]+), gifts ([\d,.]+), retained result ([\d,.]+); total ([\d,]+\.\d\d)",
                       t).groups()
        self.assertEqual(tuple(x["amount"]["text"] for x in fp["equity"]) + (fp["total_equity"]["text"],), eq)
        tot = rep["periods"][1]["cash_flow"]["total"]
        self.assertEqual((tot["Sales"]["text"], tot["Share capital"]["text"], tot["Net"]["text"]),
                         re.search(r"Sales ([\d,.]+); Share capital ([\d,.]+); .*Net ([\d,.]+);", t).groups())

    def test_vn_nil_result_year(self):                        # addendum 5, M4.3
        t = AD5.read_text(encoding="utf-8").split("3. **A nil-result company year, case VN.**")[1].split("\n4. ")[0]
        d = load()
        row(d, "K94-101")["category"], row(d, "K94-101")["counterparty"] = "share_capital", "SH1"
        for rid in re.findall(r"K94-1\d\d", t.split("as `drawings`")[0].split("SH1;")[1]):
            row(d, rid)["category"], row(d, rid)["counterparty"] = "drawings", "D1"
        p26 = books.run(d)["periods"][1]
        jr = {e["entry"]: e for e in p26["journal"]}
        for c in ("C26-1", "C26-2"):
            self.assertEqual((jr[c]["lines"], jr[c]["amount"]["text"]), ([], "0.00"), c)
        self.assertEqual(jr["C26-2"]["rows"], ["retain"])
        led = {x["account"]: x for x in p26["ledgers"]}
        self.assertEqual(side_text(led["3800"]["closing"]), re.search(r"3800 at 2026-12-31: (Cr [\d,.]+\d)", t).group(1))
        self.assertEqual(side_text(led["3010"]["closing"]), re.search(r"3010: (Cr [\d,.]+\d)", t).group(1))
        self.assertEqual(side_text(led["2700:D1"]["closing"]), re.search(r"= (Dr [\d,.]+\d)", t).group(1))
        self.assertEqual([f"{f['code']}: {f['text']}" for f in p26["flags"]], re.findall(r"`(F9: [^`]+)`", t))

    def test_vgc_company_gift_flag(self):                     # addendum 5, M5
        t = AD5.read_text(encoding="utf-8").split("**Case VGC.**")[1]
        d = load()
        d["books_profile"]["counterparties"].append({"code": "GFT1", "role": "gift_giver", "supplied_by": "synthetic",
                                                     "date": "2026-11-27"})
        row(d, "K94-010")["category"], row(d, "K94-010")["counterparty"] = "gift_received", "GFT1"
        result = books.run(d)
        p25, p26 = result["periods"]
        f5 = re.search(r"then `(F5: [^`]+)`", t).group(1)
        self.assertEqual([f"{f['code']}: {f['text']}" for f in p25["flags"]][1:], [f5])
        self.assertEqual([f"{f['code']}: {f['text']}" for f in p26["flags"]][0], f5)
        rep = books_report.report(d, d["books_profile"], result)
        self.assertEqual(rep["periods"][0]["profit_and_loss"]["profit"]["text"],
                         re.search(r"profit ([\d,]+\.\d\d)\.", t).group(1))
        k95 = books.run(load(K95))                            # the partnership text is unchanged
        self.assertTrue(any(f["code"] == "F5" and f["text"].endswith("not allocated to partners: for the accountant")
                            for p in k95["periods"] for f in p["flags"]))

    def test_partner_report_refuses_a_company(self):         # 21.5
        with tempfile.TemporaryDirectory() as tmp:
            p = run_script("books_partners.py", [K94, "--out", Path(tmp) / "o"])
            self.assertEqual((p.returncode, p.stdout), (1, b""))
            self.assertEqual(p.stderr.decode("utf-8").strip(), re.search(r"stderr `([^`]+)`", sub(HT, "21.5")).group(1))
            self.assertFalse((Path(tmp) / "o").exists())


if __name__ == "__main__":
    unittest.main()
