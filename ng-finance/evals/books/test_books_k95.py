"""B2 test: books.py on K95 against the hand file, to the kobo.

Expected values are read from evals/books/hand/books-expected.md (sha256
pinned below): section 0 (first line), 7 (periods and shares), 8 (flags),
10 (journal), 11.1 (balance-sheet ledgers), 13 (trial balance) and 17
(month-end tie-out). Exact values are compared; printed text only where the
hand file prints it. Reads the fixture and the hand file; writes nothing.

    python -B test_books_k95.py            # BOOKS_DIR=<folder> picks the books.py under test
"""
import hashlib
import os
import re
import sys
import unittest
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
DEFAULT = HERE if (HERE / "books.py").is_file() else PLUGIN / "scripts"
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
from money import load_json  # noqa: E402

FIXTURE = PLUGIN / "evals" / "books" / "inputs" / "K95-books-partnership.json"
HAND = PLUGIN / "evals" / "books" / "hand" / "books-expected.md"
FIXTURE_SHA256 = "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb"
HAND_SHA256 = "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589"
PERIODS = ["2023", "2024", "2025", "2026", "2027"]


def num(s):
    """Exact value of a printed figure such as '-6,142.74' or '97,267.155'."""
    s = s.replace(",", "").strip()
    sign = -1 if s.startswith("-") else 1
    s = s.lstrip("-")
    whole, _, frac = s.partition(".")
    return sign * (Fraction(int(whole)) + (Fraction(int(frac), 10 ** len(frac)) if frac else 0))


def exact(obj):
    return Fraction(obj["exact"])


def signed(bal):
    return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * exact(bal)


def section(text, number):
    m = re.search(rf"^## {number}\. .*?$(.*?)(?=^## \d+\. |\Z)", text, flags=re.M | re.S)
    return m.group(1)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_rows(block):
    """Body rows of every markdown table in the block (header and separator lines skipped)."""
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


def expand(label):
    """'2024 to 2027' -> ['2024', ..., '2027']; 'every period' -> all."""
    if label == "every period":
        return list(PERIODS)
    m = re.fullmatch(r"(\d{4}) to (\d{4})", label)
    if m:
        return [str(y) for y in range(int(m.group(1)), int(m.group(2)) + 1)]
    return [label]


def months(label):
    """'2025-09 to 2026-01' or '2023-05, 2023-06' -> list of YYYY-MM."""
    m = re.fullmatch(r"(\d{4})-(\d{2}) to (\d{4})-(\d{2})", label)
    if m:
        y, mo, y2, mo2 = map(int, m.groups())
        out = []
        while (y, mo) <= (y2, mo2):
            out.append(f"{y}-{mo:02d}")
            y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
        return out
    return [x.strip() for x in label.split(",")]


def parse_side(cell, amount):
    if not cell or cell.startswith("none"):
        return []
    out = []
    for part in re.split(r";(?![^()]*\))", cell):
        part = part.strip()
        m = re.fullmatch(r"(\S+)(?:\s+(-?[\d,]+\.\d+))?(?:\s*\(exact ([\d,]+)/(\d+); printed [\d,.]+\))?", part)
        assert m, part
        acc, value, top, bottom = m.groups()
        if top:
            v = Fraction(int(top.replace(",", "")), int(bottom))
        elif value:
            v = num(value)
        else:
            v = amount
        out.append((acc, v))
    return out


def parse_balance(cell):
    cell = re.sub(r"\s*\(printed [^)]*\)", "", cell).strip()
    if cell in ("0.00", ""):
        return Fraction(0)
    side, value = cell.split()
    return (1 if side == "Dr" else -1) * num(value)


class K95Books(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture_bytes = FIXTURE.read_bytes()
        cls.hand_bytes = HAND.read_bytes()
        cls.hand = cls.hand_bytes.decode("utf-8")
        cls.result = books.run(load_json(cls.fixture_bytes.decode("utf-8")))
        cls.by_period = {p["period"]: p for p in cls.result["periods"]}

    def test_inputs_unchanged(self):
        self.assertEqual(hashlib.sha256(self.fixture_bytes).hexdigest(), FIXTURE_SHA256)
        self.assertEqual(hashlib.sha256(self.hand_bytes).hexdigest(), HAND_SHA256)

    def test_first_line(self):
        line = re.search(r"^> (.*)$", section(self.hand, 0), flags=re.M).group(1)
        self.assertEqual(next(iter(self.result)), "status_line")
        self.assertEqual(self.result["status_line"], line)

    def test_periods_and_shares(self):
        rows = table_rows(section(self.hand, 7))
        self.assertEqual([r[0] for r in rows], PERIODS)
        for r in rows:
            p = self.by_period[r[0]]
            self.assertEqual((p["start"], p["end"]), (r[1], r[2]))
            want = dict(re.findall(r"(P\d) (\d+/\d+)", r[4]))
            self.assertEqual(p["shares"], want)

    def test_journal(self):
        block = section(self.hand, 10)
        parts = re.split(r"^### 10\.\d Period (\d{4})$", block, flags=re.M)
        checked = 0
        for label, body in zip(parts[1::2], parts[2::2]):
            want = []
            for r in table_rows(body):
                amount = num(r[4])
                rows = [x.strip() for x in r[1].split(",")]
                want.append((r[0], rows, parse_side(r[2], amount), parse_side(r[3], amount), amount))
            got = []
            for e in self.by_period[label]["journal"]:
                dr = [(l["account"], exact(l["dr"])) for l in e["lines"] if l["dr"]]
                cr = [(l["account"], exact(l["cr"])) for l in e["lines"] if l["cr"]]
                got.append((e["entry"], e["rows"], dr, cr, exact(e["amount"])))
            self.assertEqual(got, want, label)
            checked += len(want)
        self.assertEqual(checked, 27 + 23 + 7 + 8 + 7)

    def test_balance_sheet_ledgers(self):
        account = None
        checked = 0
        for r in table_rows(section(self.hand, 11).split("### 11.2")[0]):
            if r[0]:
                account = r[0].split()[0]
            for label in expand(r[1]):
                led = {x["account"]: x for x in self.by_period[label]["ledgers"]}.get(account)
                got_open = signed(led["opening"]) if led else Fraction(0)
                got_close = signed(led["closing"]) if led else Fraction(0)
                self.assertEqual((got_open, got_close), (parse_balance(r[2]), parse_balance(r[4])),
                                 f"{account} {label}")
                if account != "3900":
                    want = [] if r[3] == "none" else [tuple(p.split()) for p in r[3].split("; ")]
                    want = [(e, s, num(v)) for e, s, v in want]
                    got = [(p["entry"], "Dr" if p["dr"] else "Cr", exact(p["dr"] or p["cr"]))
                           for p in (led["postings"] if led else [])]
                    self.assertEqual(got, want, f"{account} {label}")
                checked += 1
        self.assertEqual(checked, 55)    # 11 accounts x 5 periods

    def test_result_account_nil_and_cleared(self):
        for label in PERIODS:
            led = {x["account"]: x for x in self.by_period[label]["ledgers"]}["3900"]
            self.assertEqual((signed(led["opening"]), signed(led["closing"])), (0, 0))

    def test_trial_balance(self):
        block = section(self.hand, 13)
        total = None
        want = {label: {} for label in PERIODS}
        for r in table_rows(block):
            if r[0].startswith("**Total"):
                total = [num(c.strip("*")) for c in r[1:]]
                continue
            acc = r[0].split()[0]
            for i, label in enumerate(PERIODS):
                dr, cr = r[1 + 2 * i], r[2 + 2 * i]
                want[label][acc] = (num(dr) if dr else 0) - (num(cr) if cr else 0)
        for i, label in enumerate(PERIODS):
            p = self.by_period[label]
            got = {line["account"]: signed(line["balance"]) for line in p["trial_balance"]}
            for acc, v in want[label].items():
                self.assertEqual(got.get(acc, Fraction(0)), v, f"{label} {acc}")
            for acc, v in got.items():
                if v:
                    self.assertIn(acc, want[label], f"{label} {acc} not in the hand trial balance")
            totals = p["trial_balance_totals"]
            self.assertEqual((exact(totals["dr"]), exact(totals["cr"])), (total[2 * i], total[2 * i + 1]), label)

    def test_month_end_tie_out(self):
        want, account = {}, None
        for r in table_rows(section(self.hand, 17)):
            if r[0]:
                account = r[0]
            value = num(r[2].split(" (")[0])
            for m in months(r[1]):
                want[(account, m)] = value
        got = {(t["account"], t["month_end"][:7]): (exact(t["ledger"]), exact(t["statement"]))
               for t in self.result["tie_out"]}
        self.assertEqual(len(got), 112)
        last = {}
        for (acc, m) in sorted(got, key=lambda k: (k[0], k[1])):
            last[acc] = want.get((acc, m), last.get(acc))
            self.assertEqual(got[(acc, m)], (last[acc], last[acc]), f"{acc} {m}")

    def test_flags(self):
        want = {
            "2023": [],
            "2024": [
                "F4 Adjustment applied: row K95-107, uncategorized to gift_received, supplied by synthetic on 2026-11-04",
                "F1 Interest split not supplied: loan L1, row K95-106, whole amount 50,000.00 treated as principal",
                "F2 Funds held out above the held balance: row K95-110, 12,000.00 posted as family support to the "
                "drawings of P1",
                "F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant",
            ],
            "2025": ["F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant"],
            "2026": ["F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant"],
            "2027": ["F3 Suspense not nil at the period end: 18,000.00, rows K95-403",
                     "F5 Gifts received of 25,000.00 are held in equity and not allocated to partners: for the accountant"],
        }
        for label in PERIODS:
            got = [f"{f['code']} {f['text']}" for f in self.by_period[label]["flags"]]
            self.assertEqual(got, want[label], label)

    def test_c27_share_printed(self):
        c2 = next(e for e in self.by_period["2027"]["journal"] if e["entry"] == "C27-2")
        printed = {l["account"]: (l["cr"]["text"], l["cr"]["exact"]) for l in c2["lines"] if l["cr"]}
        self.assertEqual(printed, {"3210": ("7,485.02", "1497003/200"), "3220": ("17,465.04", "3493007/200")})

    def test_entries_balance(self):
        for p in self.result["periods"]:
            for e in p["journal"]:
                dr = sum(exact(l["dr"]) for l in e["lines"] if l["dr"])
                cr = sum(exact(l["cr"]) for l in e["lines"] if l["cr"])
                self.assertEqual(dr, cr, e["entry"])


if __name__ == "__main__":
    print(f"books.py under test: {TARGET / 'books.py'}")
    unittest.main()
