"""B2b tests: the opening position (Step 5.5, job B2b, phase 2).

Expected values are read from the hand files in this folder, each pinned by
sha256 below:

    opening-expected.md     runs A and B: opening entry, journals, trial
                            balances, creditor tables, positions, tie-out;
                            the B4 and B7 Reason wording (9.2)
    opening-expected-r1.md  F6 wording, the supplier estimate (run C and C2),
                            full flag text for every run (section 7), the
                            stop and no-stop cases V1 to V26 (section 8)

The K92 fixtures (inputs/, pinned) are written from section 4 of the
original and sections 4 and 6.1 of r1. Every stop case is an invented change
to run A, made in memory. K95 is checked unchanged (stdout sha256).

    python -B test_books_b2b.py            # BOOKS_DIR=<folder> picks the books.py under test
"""
import contextlib
import copy
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
TARGET = Path(os.environ.get("BOOKS_DIR", PLUGIN / "scripts")).resolve()
HAND = PLUGIN / "evals" / "books" / "hand"
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
from books_profile import BooksStop, check_profile, load_books_profile  # noqa: E402
from money import load_json  # noqa: E402

PINS = {
    HAND / "opening-expected.md": "8583e7b089643512289a52431c97060e664440de9870988b6f56470ee92546f7",
    HAND / "opening-expected-r1.md": "803f2426632063af41db459c4e7c804f024f88d7be9455726a7d7045727fc4fa",
    HAND / "clarification-expected.md": "4907fce9a02911de323524afdedf6dad4fc9ec445333856849316648e663ff5b",
    HAND / "clarification-expected-r1.md": "12b7fa92dd977e5a39d3a467c00bf44af3fbd5d8f9e6cfbf6bf1f75144d5b8bc",
    HERE / "inputs" / "K92-run-a.json": "93f99a42e3addd4bc4d1e7b157b3c25577c2e15843d8fe34b85c70b6be092eba",
    HERE / "inputs" / "K92-run-b.json": "c48389b6157a49c909db11f32677a199e59beaf7e1981c26f47d210bdb956224",
    HERE / "inputs" / "K92-run-c.json": "d3e3149d26482b914f580f2fcea85a65a7134b4329dad655a2233131f97cb3ea",
    HERE / "inputs" / "K92-run-c2.json": "3e2a72dd3f680265835a46a2c6c2e7f716ab86115e1c54c29d84da209d55f91f",
    PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json":
        "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    PLUGIN / "evals" / "books" / "hand" / "books-expected.md":
        "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589",
}
K95_STDOUT_SHA256 = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
K95 = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
OPEN = (HAND / "opening-expected.md").read_text(encoding="utf-8")
R1 = (HAND / "opening-expected-r1.md").read_text(encoding="utf-8")
BOOKS_EXPECTED = (PLUGIN / "evals" / "books" / "hand" / "books-expected.md").read_text(encoding="utf-8")
PERIODS = ["2024", "2025"]
AMT = re.compile(r"-?[\d,]+\.\d{2}")


# ---------- reading the hand files ----------

def num(s):
    s = s.replace(",", "").strip()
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


def table_rows(block):
    lines = block.splitlines()
    sep = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")
    out = []
    for i, line in enumerate(lines):
        if not line.startswith("|") or sep.match(line):
            continue
        if i + 1 < len(lines) and sep.match(lines[i + 1]):
            continue
        out.append(cells(line))
    return out


def ticks(cell):
    return re.sub(r"`([^`]*)`", r"\1", cell.strip())


def parse_side(cell, amount):
    cell = cell.replace("**", "")
    if not cell or cell.startswith("none"):
        return []
    out = []
    for part in cell.split(";"):
        m = re.fullmatch(r"(\S+)(?:\s+([\d,]+\.\d{2}))?", part.strip())
        assert m, part
        out.append((m.group(1), num(m.group(2)) if m.group(2) else amount))
    return out


def journal_table(block, o_entry=None):
    out = []
    for r in table_rows(block):
        entry, rows, dr, cr, amount = r[:5]
        amount = num(amount)
        if dr.startswith("as "):
            out.append(o_entry)
            continue
        out.append((entry, [x.strip() for x in rows.split(",")], parse_side(dr, amount), parse_side(cr, amount),
                    amount))
    return out


def o_entry_51():
    r = table_rows(sub(OPEN, "5.1"))[0]
    amount = num(r[4])
    return (r[0], ["opening"], parse_side(r[2], amount), parse_side(r[3], amount), amount)


def run_a_journal():
    o = o_entry_51()
    return {"2024": journal_table(sub(OPEN, "5.2"), o), "2025": journal_table(sub(OPEN, "5.3"))}


def run_b_journal():
    """Run A's journal with the changes of opening-expected.md 6.1."""
    want = copy.deepcopy(run_a_journal())
    for r in table_rows(sub(OPEN, "6.1")):
        item, run_b = r[0], r[2].replace("**", "")
        entry = item.split()[0]
        period = "20" + entry[1:3]
        k = next(i for i, e in enumerate(want[period]) if e[0] == entry)
        e = want[period][k]
        if entry.startswith("O"):
            left, right = run_b.split("; Cr ")
            dr = [(a, num(v)) for a, v in re.findall(r"(\S+) Dr ([\d,]+\.\d{2})", left)]
            right, amount = right.split("; amount ")
            cr = [(a, num(v)) for a, v in re.findall(r"(\S+) ([\d,]+\.\d{2})", right)]
            want[period][k] = (e[0], e[1], dr, cr, num(amount))
        else:
            dr = [(a, num(v)) for a, v in re.findall(r"Dr (\S+) ([\d,]+\.\d{2})", run_b)]
            want[period][k] = (e[0], e[1], dr, e[3], e[4])
    return want


def run_c_journal():
    return {"2024": journal_table(sub(R1, "5.1")), "2025": journal_table(sub(R1, "5.2"))}


def run_c2_journal():
    assert "As run C, 5.2, entry for entry" in sub(R1, "6.3")
    return {"2024": journal_table(sub(R1, "6.2")), "2025": run_c_journal()["2025"]}


def tb_table(block):
    want, order, total = {p: {} for p in PERIODS}, [], None
    for r in table_rows(block):
        if r[0].startswith("**Total"):
            total = [amounts(c)[0] for c in r[1:5]]
            continue
        accs = re.match(r"(\d{4}(?:, \d{4})*)", r[0]).group(1).split(", ")
        for acc in accs:
            order.append(acc)
            for i, p in enumerate(PERIODS):
                dr, cr = amounts(r[1 + 2 * i]), amounts(r[2 + 2 * i])
                want[p][acc] = (dr[0] if dr else 0) - (cr[0] if cr else 0)
    return want, order, total


def creditor_table(rows, roles):
    """{(period, id): expected} from creditor table rows (opening-expected.md 5.5 layout)."""
    out = {}
    for r in rows:
        period, cid, code, basis, opening, paid, interest, principal, owed = r[:9]
        lender = roles[code] == "lender"
        confirmed = basis.startswith("confirmed")
        est = re.search(r"estimate ([\d,]+\.\d{2})", basis + " " + opening)
        p = amounts(principal)
        want = {
            "basis": basis.split()[0],
            "owner_estimate": num(est.group(1)) if est else None,
            "opening": amounts(opening)[0] if confirmed else None,
            "paid": amounts(paid)[0],
            "interest": None if not lender else (Fraction(0) if interest.startswith("not supplied")
                                                 else amounts(interest)[0]),
            "unsplit": lender and interest.startswith("not supplied"),
            "principal": p[0],
            "excess": None if lender else (p[1] if len(p) > 1 else Fraction(0)),
            "still_owed": amounts(owed)[0] if confirmed else None,
            "estimate_still_owed": None if confirmed else amounts(owed)[-1],
        }
        m = re.search(r"repaid to date ([\d,]+\.\d{2})", owed)
        if m:
            want["repaid_to_date"] = num(m.group(1))
        out[(period, cid)] = want
    return out


def positions(block):
    """{label: [2024, 2025]} for Total assets, Total liabilities, Total equity."""
    out = {}
    for r in table_rows(block):
        label = r[0].replace("*", "")
        for key in ("Total assets", "Total liabilities", "Total equity"):
            if label.startswith(key):
                out[key] = [amounts(r[1])[0], amounts(r[2])[0]]
    return out


def months(label):
    m = re.fullmatch(r"(\d{4})-(\d{2}) to (\d{4})-(\d{2})", label)
    if m:
        y, mo, y2, mo2 = map(int, m.groups())
        out = []
        while (y, mo) <= (y2, mo2):
            out.append(f"{y}-{mo:02d}")
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
        return out
    return [x.strip() for x in label.split(",")]


def tie_table(block, only=None):
    want, account = {}, None
    for r in table_rows(block):
        if r[0]:
            account = r[0]
        if only and account != only:
            continue
        for m in months(r[1]):
            want[(account, m)] = amounts(r[2])[0]
    return want


def r1_flags():
    out, key = {}, None
    for line in section(R1, 7).splitlines():
        line = line.strip()
        m = re.fullmatch(r"Run (\w+), (\d{4}):", line)
        if m:
            key = (m.group(1), m.group(2))
            out[key] = []
            continue
        m = re.fullmatch(r"- `(F\d .*)`", line)
        if m and key:
            out[key].append(m.group(1))
    return out


def r1_cases():
    out = {}
    for r in table_rows(section(R1, 8)):
        if re.fullmatch(r"V\d+", r[0]):
            out[r[0]] = (r[2], ticks(r[3]), ticks(r[4]) if r[4].startswith("`") and r[4].endswith("`") else r[4])
    return out


def final_wording():
    block = re.search(r"^## 5\. .*?(?=^## 6\.)", BOOKS_EXPECTED, flags=re.M | re.S).group(0)
    out = {}
    for line in block.splitlines():
        c = cells(line)
        if len(c) == 4 and re.fullmatch(r"B\d+", c[1]):
            out[c[1]] = c[2].replace("`", "")
    for r in table_rows(sub(OPEN, "9.2")):
        if r[0] in ("B4", "B7"):
            out[r[0]] = r[2].strip('"')
    return out


# ---------- the books under test ----------

def fixture(run):
    return load_json((HERE / "inputs" / f"K92-run-{run.lower()}.json").read_text(encoding="utf-8"))


def k95():
    return load_json(K95.read_text(encoding="utf-8"))


def bp(d):
    return d["books_profile"]


def od(d, i):
    return next(x for x in bp(d)["opening_debts"] if x["id"] == i)


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def exact(obj):
    return Fraction(obj["exact"])


def signed(bal):
    return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * exact(bal)


def got_journal(period):
    out = []
    for e in period["journal"]:
        dr = [(l["account"], exact(l["dr"])) for l in e["lines"] if l["dr"]]
        cr = [(l["account"], exact(l["cr"])) for l in e["lines"] if l["cr"]]
        out.append((e["entry"], e["rows"], dr, cr, exact(e["amount"])))
    return out


def dumps(obj):
    text = json.dumps(obj, default=lambda x: f"@@{x}@@", ensure_ascii=False)
    return re.sub(r'"@@(-?[0-9.]+)@@"', r"\1", text)


def cli(data):
    """Run books.py under test as a command; returns (exit code, stdout, stderr)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "in.json"
        path.write_text(dumps(data) if not isinstance(data, Path) else data.read_text(encoding="utf-8"),
                        encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": str(PLUGIN / "scripts")}
        p = subprocess.run([sys.executable, "-B", str(TARGET / "books.py"), str(path)], capture_output=True, env=env)
    return p.returncode, p.stdout, p.stderr.decode("utf-8")


RESULTS = {}


def result(run):
    if run not in RESULTS:
        r = books.run(fixture(run))
        RESULTS[run] = (r, {p["period"]: p for p in r["periods"]})
    return RESULTS[run]


class Inputs(unittest.TestCase):
    def test_pinned_files_unchanged(self):
        for path, want in PINS.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), want, path.name)

    def test_fixture_a_matches_section_4(self):
        d = fixture("A")
        want = table_rows(sub(OPEN, "4.2"))
        self.assertEqual([r["id"] for r in d["rows"]], [r[0] for r in want])
        for r, w in zip(d["rows"], want):
            self.assertEqual((r["account"], r["trans_date"], r["remarks"], r["debit"], r["credit"], r["balance"],
                              r["category"], r["counterparty"] or "", r["transfer_pair"] or ""),
                             (w[1], w[2], w[3], int(num(w[4])), int(num(w[5])), int(num(w[6])), w[7], w[8], w[9]))
        debts = table_rows(section(OPEN, 4).split("### 4.2")[0])
        debts = [x for x in debts if re.fullmatch(r"OD\d", x[0])]
        got = [(x["id"], x["counterparty"], x["opening_basis"], x["amount"], x.get("owner_estimate"),
                x.get("ledger"), [(rep["row_id"], rep["interest"]) for rep in x.get("repayments", [])])
               for x in bp(d)["opening_debts"]]
        want = []
        for x in debts:
            reps = re.findall(r"(K92-\d+) interest ([\d,]+)", x[6])
            want.append((x[0], x[1], x[2], None if x[3] == "null" else int(num(x[3])),
                         int(num(x[4])) if x[4] else None, x[5] or None, [(a, int(num(b))) for a, b in reps]))
        self.assertEqual(got, want)

    def test_run_b_c_c2_are_the_stated_changes(self):
        a, b, c, c2 = fixture("A"), fixture("B"), fixture("C"), fixture("C2")
        self.assertEqual(a["rows"], b["rows"])
        self.assertEqual((od(b, "OD5")["opening_basis"], od(b, "OD5")["amount"], od(b, "OD5")["owner_estimate"]),
                         ("confirmed", 13000, 15000))
        self.assertEqual([x["row_id"] for x in bp(b)["adjustments"]], ["K92-009"])
        self.assertEqual({r["id"] for r in c["rows"]} - {r["id"] for r in a["rows"]},
                         {"K92-054", "K92-055", "K92-056", "K92-152"})
        added = {w[0]: w for w in table_rows(sub(R1, "4.2"))}
        for rid, w in added.items():
            r = row(c, rid)
            self.assertEqual((r["account"], r["trans_date"], r["remarks"], r["debit"], r["credit"], r["balance"],
                              r["category"], r["counterparty"]),
                             (w[1], w[2], w[3], int(num(w[4])), int(num(w[5])), int(num(w[6])), w[7], w[8]))
            self.assertEqual(c["rows"][c["rows"].index(r) - 1]["id"], w[9])
        self.assertEqual(row(c, "K92-053")["balance"], 13500)
        self.assertEqual(od(c, "OD6"), {"id": "OD6", "counterparty": "SUP2", "opening_basis": "estimate",
                                        "amount": None, "owner_estimate": 10000, "supplied_by": "synthetic",
                                        "date": "2026-11-05"})
        self.assertEqual((od(c2, "OD6")["opening_basis"], od(c2, "OD6")["amount"]), ("confirmed", 12000))
        self.assertEqual(c["rows"], c2["rows"])


class Runs(unittest.TestCase):
    JOURNALS = {"A": run_a_journal, "B": run_b_journal, "C": run_c_journal, "C2": run_c2_journal}

    def test_journals(self):
        for run, make in self.JOURNALS.items():
            want = make()
            _, by = result(run)
            for p in PERIODS:
                self.assertEqual(got_journal(by[p]), want[p], f"run {run} {p}")

    def test_trial_balances(self):
        blocks = {"A": sub(OPEN, "5.4"), "B": sub(OPEN, "6.2"), "C": sub(R1, "5.3"), "C2": sub(R1, "6.4")}
        for run, block in blocks.items():
            want, order, total = tb_table(block)
            _, by = result(run)
            for i, p in enumerate(PERIODS):
                tb = by[p]["trial_balance"]
                got = {line["account"]: signed(line["balance"]) for line in tb}
                for acc, v in want[p].items():
                    self.assertEqual(got[acc], v, f"run {run} {p} {acc}")
                for acc, v in got.items():
                    if v:
                        self.assertIn(acc, want[p], f"run {run} {p} {acc} not in the hand trial balance")
                self.assertEqual([line["account"] for line in tb if line["account"] in order], order, f"{run} order")
                totals = by[p]["trial_balance_totals"]
                self.assertEqual((exact(totals["dr"]), exact(totals["cr"])), (total[2 * i], total[2 * i + 1]),
                                 f"run {run} {p}")

    def creditor_rows(self, run):
        if run == "A":
            return table_rows(sub(OPEN, "5.5"))
        if run == "B":
            return table_rows(sub(OPEN, "6.3"))
        if run == "C":
            return table_rows(sub(R1, "5.4"))
        return [r for r in table_rows(sub(R1, "5.4")) if r[1] != "OD6"] + table_rows(sub(R1, "6.5"))

    def test_creditor_tables(self):
        for run in ("A", "B", "C", "C2"):
            roles = {c["code"]: c["role"] for c in bp(fixture(run))["counterparties"]}
            want = creditor_table(self.creditor_rows(run), roles)
            _, by = result(run)
            seen = 0
            for p in PERIODS:
                got_ids = [c["id"] for c in by[p]["creditors"]]
                self.assertEqual(got_ids, [k[1] for k in want if k[0] == p], f"run {run} {p}")
                for c in by[p]["creditors"]:
                    w = want[(p, c["id"])]

                    def val(key):
                        return None if c[key] is None else exact(c[key])
                    got = {"basis": c["basis"], "owner_estimate": val("owner_estimate"), "opening": val("opening"),
                           "paid": val("paid"), "interest": val("interest"),
                           "unsplit": bool(c["interest_not_supplied"]), "principal": val("principal"),
                           "excess": val("excess"), "still_owed": val("still_owed"),
                           "estimate_still_owed": val("estimate_still_owed")}
                    if "repaid_to_date" in w:
                        got["repaid_to_date"] = val("repaid_to_date")
                    self.assertEqual(got, w, f"run {run} {p} {c['id']}")
                    seen += 1
            self.assertEqual(seen, 10 if run in ("A", "B") else 12)

    def test_creditor_accounts_and_rows(self):
        _, by = result("C")
        c = {x["id"]: x for x in by["2024"]["creditors"]}
        self.assertEqual({k: v["account"] for k, v in c.items()},
                         {"OD1": "2111", "OD2": "2112", "OD3": "2113", "OD4": "2500:SUP1", "OD5": "2600:CHR1",
                          "OD6": "2600:SUP2"})
        self.assertEqual(c["OD6"]["rows"], ["K92-055", "K92-056"])
        self.assertEqual(c["OD3"]["interest_not_supplied"], ["K92-052", "K92-053"])
        self.assertEqual(c["OD4"]["interest_not_supplied"], [])
        self.assertEqual([x["rows"] for x in by["2025"]["creditors"] if x["id"] in ("OD4", "OD6")], [[], []])

    def test_flags(self):
        want = r1_flags()
        self.assertEqual(len(want), 8)
        for (run, p), flags in want.items():
            _, by = result(run)
            self.assertEqual([f"{f['code']} {f['text']}" for f in by[p]["flags"]], flags, f"run {run} {p}")

    def test_positions(self):
        blocks = {"A": sub(OPEN, "5.7"), "B": sub(OPEN, "6.4"), "C": sub(R1, "5.6"), "C2": sub(R1, "6.6")}
        for run, block in blocks.items():
            want = positions(block)
            _, by = result(run)
            for i, p in enumerate(PERIODS):
                closing = {x["account"]: signed(x["closing"]) for x in by[p]["ledgers"]}
                got = {"Total assets": sum(v for a, v in closing.items() if a.startswith("1")),
                       "Total liabilities": -sum(v for a, v in closing.items() if a.startswith("2")),
                       "Total equity": -sum(v for a, v in closing.items() if a.startswith("3"))}
                self.assertEqual(got, {k: v[i] for k, v in want.items()}, f"run {run} {p}")

    def test_tie_out(self):
        a = tie_table(sub(OPEN, "5.9"))
        c = {**tie_table(sub(OPEN, "5.9"), only="BK1"), **tie_table(sub(R1, "5.7"))}
        for run, want in (("A", a), ("B", a), ("C", c), ("C2", c)):
            r, _ = result(run)
            got = {(t["account"], t["month_end"][:7]): (exact(t["ledger"]), exact(t["statement"]))
                   for t in r["tie_out"]}
            self.assertEqual(len(got), 44, run)
            self.assertEqual(got, {k: (v, v) for k, v in want.items()}, run)

    def test_entries_balance_and_nothing_else_in_profit(self):
        for run in ("A", "B", "C", "C2"):
            _, by = result(run)
            for p in PERIODS:
                for e in by[p]["journal"]:
                    dr = sum(exact(l["dr"]) for l in e["lines"] if l["dr"])
                    cr = sum(exact(l["cr"]) for l in e["lines"] if l["cr"])
                    self.assertEqual(dr, cr, f"{run} {e['entry']}")
                closed = {x["account"]: signed(x["closing"]) for x in by[p]["ledgers"]}
                self.assertEqual(closed.get("3900", 0), 0)

    def test_3160_and_2600_carry_forward_unshared(self):
        _, by = result("C")
        for p in PERIODS:
            c2 = next(e for e in by[p]["journal"] if e["entry"].endswith("-2") and e["rows"] == ["share"])
            self.assertEqual({l["account"] for l in c2["lines"]}, {"3900", "3210", "3220"})
        led = {x["account"]: x for x in by["2025"]["ledgers"]}
        self.assertEqual(signed(led["3160"]["opening"]), 122000)
        self.assertEqual(led["3160"]["postings"], [])


class Cases(unittest.TestCase):
    CHANGES = {
        "V1": lambda d: bp(d)["accounts"][0].__setitem__("opening_balance", -100),
        "V2": lambda d: od(d, "OD1").__setitem__("amount", -1),
        "V3": lambda d: od(d, "OD3").__setitem__("amount", Decimal("12000.005")),
        "V4": lambda d: od(d, "OD5").__setitem__("owner_estimate", -1),
        "V5": lambda d: od(d, "OD1").__setitem__("rate", 1),
        "V6": lambda d: od(d, "OD1").__setitem__("opening_basis", "agreed"),
        "V7": lambda d: od(d, "OD1").__setitem__("amount", None),
        "V8": lambda d: od(d, "OD5").__setitem__("amount", 15000),
        "V9": lambda d: od(d, "OD5").pop("owner_estimate"),
        "V10": lambda d: bp(d)["opening_debts"].append(copy.deepcopy(od(d, "OD1"))),
        "V11": lambda d: od(d, "OD1").__setitem__("counterparty", "XX9"),
        "V12": lambda d: od(d, "OD1").__setitem__("counterparty", "CUS1"),
        "V13": lambda d: od(d, "OD1").pop("ledger"),
        "V14": lambda d: od(d, "OD4").__setitem__("ledger", "2115"),
        "V15": lambda d: bp(d)["opening_debts"].append(
            {"id": "OD6", "counterparty": "IND1", "opening_basis": "confirmed", "amount": 1000, "ledger": "2115",
             "repayments": [], "supplied_by": "synthetic", "date": "2026-11-05"}),
        "V17": lambda d: row(d, "K92-103").__setitem__("debit", 23000),
        "V18": lambda d: od(d, "OD2")["repayments"][0].__setitem__("interest", 13000),
        "V19": lambda d: od(d, "OD1")["repayments"].append({"row_id": "K92-001", "interest": 0}),
        "V20": lambda d: (bp(d)["loans"].append(
            {"id": "L1", "lender": "IND1", "ledger": "2120", "principal": 5000, "received_on": "2024-03-01",
             "repayments": [], "supplied_by": "synthetic", "date": "2026-11-05"}),
            od(d, "OD1")["repayments"].pop(0)),
        "V21": lambda d: bp(d)["opening_debts"].remove(od(d, "OD2")),
        "V22": lambda d: od(d, "OD3").__setitem__("ledger", "2112"),
        "V23": lambda d: od(d, "OD3").__setitem__("ledger", "2500"),
    }

    @classmethod
    def setUpClass(cls):
        cls.cases = r1_cases()

    def changed(self, case):
        d = fixture("A")
        self.CHANGES[case](d)
        return d

    def test_every_case_is_covered(self):
        stops = {k for k, v in self.cases.items() if v[0] != "no stop"}
        self.assertEqual(stops, set(self.CHANGES))
        self.assertNotIn("V16", self.cases)
        self.assertEqual({k for k, v in self.cases.items() if v[0] == "no stop"}, {"V24", "V25", "V26"})

    def test_stops(self):
        for case in self.CHANGES:
            code, ref, detail = self.cases[case]
            if code == "exit 1":
                continue
            with self.subTest(case=case), self.assertRaises(BooksStop) as cm:
                books.run(self.changed(case))
            err = cm.exception
            self.assertEqual((err.code, err.ref, err.reason), (code, ref, detail), case)

    def test_exit_1(self):
        for case in ("V22", "V23"):
            code, _, detail = self.cases[case]
            self.assertEqual(code, "exit 1")
            with self.assertRaises(books.InputError) as cm:
                books.run(self.changed(case))
            self.assertEqual(str(cm.exception), detail)

    def test_command_line(self):
        code, out, err = cli(self.changed("V22"))
        self.assertEqual((code, err.strip(), out), (1, self.cases["V22"][2], b""))
        code, out, _ = cli(self.changed("V17"))
        self.assertEqual(code, 3)
        self.assertEqual(out.decode("utf-8").splitlines(), [
            books.STATUS_LINE, "Stop: B7", f"Reason: {final_wording()['B7']}", "Row or input: K92-103",
            f"Detail: {self.cases['V17'][2]}"])
        code, out, _ = cli(HERE / "inputs" / "K92-run-a.json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.decode("utf-8")), json.loads(books.to_json(result("A")[0])))
        d = k95()                                            # the B2 exit-1 cases, kept (test_exit_1_cases)
        del d["rows"][0]["source"]
        self.assertEqual(cli(d)[0], 1)
        d = k95()
        bp(d)["accounts"][0]["ledger"] = "1500"              # B7: individual-expected.md section 26
        code, _, err = cli(d)
        self.assertEqual((code, err.startswith("input error: books_profile.accounts[1].ledger")), (1, True), err)

    def test_reasons(self):
        self.assertEqual(books.REASONS, final_wording())

    def v_block(self, case):
        return re.search(rf"^\*\*{case} .*?(?=^\*\*V\d+ |^## |\Z)", section(R1, 8), flags=re.M | re.S).group(0)

    def o24_1(self, block):
        m = re.search(r"O24-1: Dr (.*?); Cr (.*?)\. Amount ([\d,]+\.\d{2})", block)
        dr = [(a, num(v)) for a, v in re.findall(r"(\S+) ([\d,]+\.\d{2})", m.group(1))]
        cr = [(a, num(v)) for a, v in re.findall(r"(\S+) ([\d,]+\.\d{2})", m.group(2))]
        return dr, cr, num(m.group(3))

    def totals(self, block):
        line = next(x for x in block.splitlines() if x.startswith("- Trial balance totals"))
        return amounts(line)

    def shifted(self, account, opening, shift):
        d = fixture("A")
        a = next(x for x in bp(d)["accounts"] if x["code"] == account)
        a["opening_balance"] = opening
        for r in d["rows"]:
            if r["account"] == account:
                r["balance"] += shift
        return d

    def test_v24_later_opened_account(self):
        d = self.shifted("BK2", 1000, 1000)
        next(x for x in bp(d)["accounts"] if x["code"] == "BK2")["opened"] = "2024-06-01"
        self.assertEqual([row(d, r)["balance"] for r in ("K92-051", "K92-052", "K92-053", "K92-151")],
                         [11000, 7000, 5000, 2000])
        r = books.run(d)
        by = {p["period"]: p for p in r["periods"]}
        detail = next(x for x in table_rows(section(OPEN, 7)) if x[0] == "V24")[4]
        o2 = re.search(r"O24-2 dated (\S+), Dr (\d{4}) ([\d,]+\.\d{2}), Cr (\d{4}) ([\d,]+\.\d{2})", detail)
        j = got_journal(by["2024"])
        self.assertEqual([e[0] for e in j[:3]], ["O24-1", "O24-2", "J24-01"])
        self.assertEqual(j[1][2:], ([(o2.group(2), num(o2.group(3)))], [(o2.group(4), num(o2.group(5)))],
                                    num(o2.group(3))))
        posted = [p for p in r["periods"][0]["ledgers"] if p["account"] == "1020"][0]["postings"]
        self.assertEqual(posted[0]["entry"], "O24-2")
        three = num(re.search(r"3160 Dr ([\d,]+\.\d{2})", detail).group(1))
        f6 = re.search(r"`(Opening balance not yet attributed: deficit[^`]*)`", self.cases["V24"][2]).group(1)
        totals = amounts(detail.split("trial balance totals unchanged")[1])
        for i, p in enumerate(PERIODS):
            tb = {x["account"]: signed(x["balance"]) for x in by[p]["trial_balance"]}
            self.assertEqual(tb["3160"], three)
            self.assertIn({"code": "F6", "text": f6}, by[p]["flags"])
            self.assertEqual(exact(by[p]["trial_balance_totals"]["dr"]), totals[i])
            self.assertEqual(exact(by[p]["trial_balance_totals"]["cr"]), totals[i])
        bk2 = [t for t in r["tie_out"] if t["account"] == "BK2"]
        self.assertEqual((len(bk2), bk2[0]["month_end"]), (int(re.search(r"\((\d+) month ends\)", detail).group(1)),
                                                           "2024-06-30"))
        j2 = next(e for e in j if e[0] == "J24-08")
        self.assertEqual(j2[1], ["K92-008", "K92-051"])

    def check_opening_variant(self, case, opening, shift, f6_word):
        block = self.v_block(case)
        d = self.shifted("BK1", opening, shift)
        r = books.run(d)
        by = {p["period"]: p for p in r["periods"]}
        dr, cr, amount = self.o24_1(block)
        self.assertEqual(got_journal(by["2024"])[0], ("O24-1", ["opening"], dr, cr, amount))
        totals = self.totals(block)
        flags_a = r1_flags()
        for i, p in enumerate(PERIODS):
            self.assertEqual(exact(by[p]["trial_balance_totals"]["dr"]), totals[i])
            self.assertEqual(exact(by[p]["trial_balance_totals"]["cr"]), totals[i])
            got = [f"{f['code']} {f['text']}" for f in by[p]["flags"]]
            base = [f for f in flags_a[("A", p)] if not f.startswith("F6")]
            if f6_word is None:
                self.assertEqual(got, base)
            else:
                f6 = re.search(r"`(Opening balance not yet attributed: [^`]*)`", block).group(1)
                self.assertIn(f6_word, f6)
                self.assertEqual(got, base[:base.index(next(f for f in base if f.startswith("F8")))] + ["F6 " + f6]
                                 + [f for f in base if f.startswith("F8")])
        bk1 = {t["month_end"][:7]: exact(t["ledger"]) for t in r["tie_out"] if t["account"] == "BK1"}
        base = {k[1]: v for k, v in tie_table(sub(OPEN, "5.9")).items() if k[0] == "BK1"}
        self.assertEqual(bk1, {m: v + shift for m, v in base.items()})
        return by

    def test_v25_surplus(self):
        self.check_opening_variant("V25", 200000, 160000, "surplus of")
        self.assertIn("2024-03 is 237,500.00", self.v_block("V25"))

    def test_v26_nil(self):
        by = self.check_opening_variant("V26", 162000, 122000, None)
        for p in PERIODS:
            tb = {x["account"]: signed(x["balance"]) for x in by[p]["trial_balance"]}
            self.assertEqual(tb["3160"], 0)


class Rules(unittest.TestCase):
    """Rules stated in opening-expected-r1.md without a hand table of their own."""

    def test_supplier_credit_posts_as_normal(self):             # r1 2.1, last paragraph
        d = fixture("C")
        d["rows"].append({**row(d, "K92-152"), "id": "K92-153", "trans_date": "2025-12-31 23:30:00", "debit": 0,
                          "credit": 500, "balance": 1500, "remarks": "Refund SUP2 (synthetic)"})
        r = books.run(d)
        p = r["periods"][1]
        e = next(e for e in got_journal(p) if e[1] == ["K92-153"])
        self.assertEqual(e[2:], ([("1020", 500)], [("5000", 500)], 500))
        held = {x["account"]: signed(x["closing"]) for x in p["ledgers"]}
        self.assertEqual(held["2600:SUP2"], 10000)

    def test_f8_with_no_rows(self):                               # r1 3.4
        d = fixture("A")
        bp(d)["counterparties"].append({"code": "EST9", "role": "lender", "supplied_by": "synthetic",
                                        "date": "2026-11-05"})
        bp(d)["opening_debts"].append({"id": "OD7", "counterparty": "EST9", "opening_basis": "estimate",
                                       "amount": None, "owner_estimate": 1000, "ledger": "2119", "repayments": [],
                                       "supplied_by": "synthetic", "date": "2026-11-05"})
        r = books.run(d)
        for p in r["periods"]:
            self.assertEqual(p["flags"][-1]["text"], "Opening amount is an estimate, to be confirmed with the "
                                                     "creditor: OD7 EST9, owner's estimate 1,000.00, repaid to "
                                                     "date 0.00 (no rows)")
            self.assertEqual(p["creditors"][-1]["estimate_still_owed"]["text"], "1,000.00")

    def test_receipt_from_a_lender_with_only_an_opening_debt(self):   # r1 section 8, note after V26
        d = fixture("A")
        d["rows"].append({**row(d, "K92-001"), "id": "K92-013", "trans_date": "2024-03-04 10:00:00",
                          "category": "loan_received", "counterparty": "IND1"})
        with self.assertRaises(BooksStop) as cm:
            books.run(d)
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason),
                         ("B7", "K92-013", "no loan for lender 'IND1' in books_profile.loans"))

    def test_k95_with_an_opening_balance(self):                   # replaces B2's opening-balance input error
        d = k95()
        a = next(x for x in bp(d)["accounts"] if x["code"] == "BK2")
        a["opening_balance"] = 100
        for r in d["rows"]:
            if r["account"] == "BK2":
                r["balance"] += 100
        r = books.run(d)
        first = got_journal(r["periods"][0])[0]
        self.assertEqual(first, ("O23-1", ["opening"], [("1020", 100)], [("3160", 100)], 100))
        for p in r["periods"]:
            self.assertIn({"code": "F6", "text": "Opening balance not yet attributed: surplus of 100.00 (the cash "
                                                 "exceeds the debts), for the accountant"}, p["flags"])
            self.assertEqual(p["creditors"], [])

    def test_estimate_lender_has_no_balance_check(self):         # opening-expected.md rule 2.5
        d = fixture("A")                                     # K92-102 pays 40,000, above the 15,000 estimate
        later = False
        for r in d["rows"]:
            if r["id"] == "K92-102":
                r["debit"], later = 40000, True
            if later and r["account"] == "BK1":
                r["balance"] -= 36000
        r = books.run(d)
        p = r["periods"][1]
        self.assertEqual(p["flags"][-1]["text"], "Opening amount is an estimate, to be confirmed with the creditor: "
                                                 "OD5 CHR1, owner's estimate 15,000.00, repaid to date 45,000.00 "
                                                 "(rows K92-006, K92-102)")
        od5 = p["creditors"][4]
        self.assertEqual((od5["repaid_to_date"]["exact"], od5["estimate_still_owed"]["exact"]), ("45000", "-30000"))


class K95Unchanged(unittest.TestCase):
    def test_stdout_hash_and_no_new_keys(self):
        code, out, _ = cli(K95)
        self.assertEqual((code, hashlib.sha256(out).hexdigest()), (0, K95_STDOUT_SHA256))
        r = json.loads(out.decode("utf-8"))
        self.assertTrue(all("creditors" not in p for p in r["periods"]))
        self.assertFalse(any(e["entry"].startswith("O") for p in r["periods"] for e in p["journal"]))


class Loader(unittest.TestCase):
    def test_client_file_and_templates(self):
        d = fixture("C")
        profile = d.pop("books_profile")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "K92.local.md"
            path.write_text("# K92 (synthetic)\n\n## Categorise register\n\n```json\n{}\n```\n\n"
                            f"## Books profile\n\n```json\n{dumps(profile)}\n```\n", encoding="utf-8")
            loaded = load_books_profile(path)
        self.assertEqual(json.loads(dumps(loaded)), json.loads(dumps(profile)))
        for template in (PLUGIN / "clients" / "_template.local.md", PLUGIN / "clients" / "_template.local.md"):
            self.assertIsNotNone(load_books_profile(template), template)
        t = load_books_profile(PLUGIN / "clients" / "_template.local.md")
        self.assertEqual([(x["id"], x["opening_basis"]) for x in t["opening_debts"]],
                         [("OD1", "confirmed"), ("OD2", "estimate"), ("OD3", "confirmed")])

    def test_owner_estimate_must_be_a_number(self):           # opening-expected.md 1.1: a number in naira
        for debt in ("OD5", "OD1"):                          # an estimate, and a confirmed item keeping history
            p = bp(fixture("A"))
            next(x for x in p["opening_debts"] if x["id"] == debt)["owner_estimate"] = "15000"
            with self.assertRaises(BooksStop) as cm:
                check_profile(p)
            n = [x["id"] for x in p["opening_debts"]].index(debt) + 1
            self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason),
                             ("B1", f"books_profile.opening_debts[{n}].owner_estimate", "must be a number in naira"))

    def test_profile_without_opening_debts_passes(self):
        p = bp(fixture("A"))
        p.pop("opening_debts")
        self.assertIsNone(check_profile(p))

    def test_estimate_may_not_have_an_amount_but_confirmed_may_keep_an_estimate(self):
        p = bp(fixture("B"))
        self.assertIsNone(check_profile(p))                  # OD5 confirmed with owner_estimate kept
        p["opening_debts"][4]["repayments"][0]["interest"] = Decimal("0.001")
        with self.assertRaises(BooksStop) as cm:
            check_profile(p)
        self.assertEqual((cm.exception.code, cm.exception.ref),
                         ("B10", "books_profile.opening_debts[5].repayments[1].interest"))


if __name__ == "__main__":
    print(f"books.py under test: {TARGET / 'books.py'}")
    unittest.main()
