"""B2 revision 1 tests (Anthony's review of 2026-11-05), against
stops-expected-r1.md (sha256 pinned below):

    W1 to W6  two loans from one lender (receipt by received_on, none or both
              matching; repayment listed on one loan, on two, on none)
    N1 to N7  new stops: asset entries (B4), repayment entries and a second
              receipt (B7); N8 (stops-expected-r1b.md, sha256 pinned below), a
              repayment entry naming the lender's own receipt row
    R1 to R4  B11 reached through run() and main(), one kobo out
    C1 to C5  unsupported input, exit 1

    python -B test_books_r1.py             # BOOKS_DIR=<folder> picks the books.py under test
"""
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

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
R1 = next(p for p in (HERE / "stops-expected-r1.md", HERE / "hand" / "stops-expected-r1.md") if p.is_file())
R1_SHA256 = "20bc6239e8267093aac3df70311250f10019bee35a05bd56659652e9321bb214"
R1B = next(p for p in (HERE / "stops-expected-r1b.md", HERE / "hand" / "stops-expected-r1b.md") if p.is_file())
R1B_SHA256 = "4ddbbbc22b1523a914db7679e3cbaf5e161a4a7470f0185348ec55597eee4753"
PROV = {"supplied_by": "synthetic", "date": "2026-11-05"}
KOBO = Fraction(1, 100)


def k95():
    return load_json(FIXTURE.read_text(encoding="utf-8"))


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def bp(d):
    return d["books_profile"]


def loan(d, lid):
    return next(x for x in bp(d)["loans"] if x["id"] == lid)


def dumps(obj):
    text = json.dumps(obj, default=lambda x: f"@@{x}@@", ensure_ascii=False)
    return re.sub(r'"@@(-?[0-9.]+)@@"', r"\1", text)


def ticks(cell):
    return re.sub(r"`([^`]*)`", r"\1", cell.strip())


def hand():
    """Stop cases of sections 2 and 3 and the stderr prefixes of section 5."""
    text = R1.read_text(encoding="utf-8")
    stops, errors = {}, {}
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if re.fullmatch(r"W\d", c[0]) and len(c) == 3 and c[2].startswith("B"):
            m = re.fullmatch(r"(B\d+), `([^`]*)`, `([^`]*)`", c[2])
            stops[c[0]] = m.groups()
        elif re.fullmatch(r"N\d", c[0]) and len(c) == 5:
            stops[c[0]] = (c[2], ticks(c[3]), ticks(c[4]))
        elif re.fullmatch(r"C\d", c[0]) and len(c) == 3:
            errors[c[0]] = ticks(c[2])
    return stops, errors


def two_loans(d):
    """The W base: K95-020 is L2's receipt; K95-106 is listed on L1 at interest 0."""
    row(d, "K95-020").update(category="loan_received", counterparty="LND1")
    bp(d)["loans"].append({"id": "L2", "lender": "LND1", "ledger": "2102", "principal": 3200,
                           "received_on": "2023-12-14", "repayments": [], **PROV})
    loan(d, "L1")["repayments"].append({"row_id": "K95-106", "interest": 0})
    return d


def w4(d):
    two_loans(d)
    loan(d, "L1")["repayments"] = [r for r in loan(d, "L1")["repayments"] if r["row_id"] != "K95-106"]
    loan(d, "L2")["repayments"].append({"row_id": "K95-106", "interest": 46800})
    return d


W = {
    "W2": lambda d: loan(two_loans(d), "L2").update(received_on="2023-12-15"),
    "W3": lambda d: loan(two_loans(d), "L2").update(received_on="2023-05-31"),
    "W5": lambda d: loan(two_loans(d), "L2")["repayments"].append({"row_id": "K95-011", "interest": 0}),
    "W6": lambda d: loan(two_loans(d), "L1").update(
        repayments=[r for r in loan(d, "L1")["repayments"] if r["row_id"] != "K95-106"]),
}
N = {
    "N1": lambda d: bp(d)["assets"].append({"id": "FA2", "description": "x (synthetic)", "cost": 1000,
                                            "row_id": "K95-098", "bought_on": "2023-06-05", **PROV}),
    "N2": lambda d: bp(d)["assets"].append({"id": "FA2", "description": "x (synthetic)", "cost": 40000,
                                            "row_id": "K95-005", "bought_on": "2023-06-20", **PROV}),
    "N3": lambda d: bp(d)["assets"].append({"id": "FA2", "description": "x (synthetic)", "cost": 180000,
                                            "row_id": "K95-002", "bought_on": "2023-06-05", **PROV}),
    "N4": lambda d: loan(d, "L1")["repayments"].append({"row_id": "K95-097", "interest": 0}),
    "N5": lambda d: loan(d, "L1")["repayments"].append({"row_id": "K95-005", "interest": 0}),
    "N6": lambda d: bp(d)["loans"].append({"id": "L2", "lender": "LND9", "ledger": "2102", "principal": 1000,
                                           "received_on": "2026-01-01",
                                           "repayments": [{"row_id": "K95-106", "interest": 0}], **PROV}),
    "N7": lambda d: row(d, "K95-020").update(category="loan_received", counterparty="LND1", credit=250000),
}
C = {
    "C1": lambda d: bp(d)["accounts"][1].update(ledger="1500"),
    "C2": lambda d: bp(d)["loans"][0].update(ledger="2200"),
    "C3": lambda d: bp(d)["accounts"][1].update(ledger="1010"),
    "C4": lambda d: bp(d)["loans"].append({"id": "L2", "lender": "LND1", "ledger": "2101", "principal": 1000,
                                           "received_on": "2026-01-01", "repayments": [], **PROV}),
    "C5": lambda d: bp(d).update(partners=[{"code": f"P{n}", "share": "1/10", "from": "2023-05-31", "to": None,
                                            **PROV} for n in range(1, 11)]),
}


def period(result, label):
    return next(p for p in result["periods"] if p["period"] == label)


def entry(result, label, name):
    return next(e for e in period(result, label)["journal"] if e["entry"] == name)


def lines(e):
    return ([(l["account"], Fraction(l["dr"]["exact"])) for l in e["lines"] if l["dr"]],
            [(l["account"], Fraction(l["cr"]["exact"])) for l in e["lines"] if l["cr"]],
            Fraction(e["amount"]["exact"]))


def tb(result, label):
    side = {"Dr": 1, "Cr": -1, "nil": 0}
    p = period(result, label)
    bal = {x["account"]: side[x["balance"]["side"]] * Fraction(x["balance"]["exact"]) for x in p["trial_balance"]}
    return bal, (Fraction(p["trial_balance_totals"]["dr"]["exact"]), Fraction(p["trial_balance_totals"]["cr"]["exact"]))


def run_stop(d):
    try:
        books.run(d)
    except BooksStop as err:
        return err.code, err.ref, err.reason
    raise AssertionError("no stop")


def main_in_process(data):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input.json"
        path.write_text(dumps(data), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = books.main([str(path)])
    return code, out.getvalue(), err.getvalue()


class RevisionOne(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stops, cls.errors = hand()

    def test_hand_file_unchanged_and_complete(self):
        self.assertEqual(hashlib.sha256(R1.read_bytes()).hexdigest(), R1_SHA256)
        self.assertEqual(set(self.stops), set(W) | set(N))
        self.assertEqual(set(self.errors), set(C))

    # ---- W: two loans from one lender ----

    def test_w1_receipts_matched_by_received_on(self):
        result = books.run(two_loans(k95()))
        self.assertEqual(lines(entry(result, "2023", "J23-01")), ([("1010", 250000)], [("2101", 250000)], 250000))
        self.assertEqual(entry(result, "2023", "J23-24")["rows"], ["K95-020"])
        self.assertEqual(lines(entry(result, "2023", "J23-24")), ([("1010", 3200)], [("2102", 3200)], 3200))
        c1 = lines(entry(result, "2023", "C23-1"))
        self.assertEqual((c1[1][-1], c1[2]), (("3900", Fraction("10657.26")), Fraction("127500.51")))
        self.assertEqual(lines(entry(result, "2023", "C23-2"))[1],
                         [("3210", Fraction("5328.63")), ("3220", Fraction("5328.63"))])
        bal, totals = tb(result, "2023")
        self.assertEqual((bal["2101"], bal["2102"], bal["4100"]), (-210000, -3200, 0))
        self.assertEqual(totals, (Fraction("340700.51"), Fraction("340700.51")))
        self.assertEqual(lines(entry(result, "2024", "J24-06")), ([("2101", 50000)], [("1010", 50000)], 50000))
        self.assertEqual([f["code"] for f in period(result, "2024")["flags"]], ["F4", "F2", "F5"])
        bal, totals = tb(result, "2024")
        self.assertEqual((bal["2101"], bal["2102"], bal["3210"], bal["3220"]),
                         (-160000, -3200, Fraction("4671.37"), Fraction("4671.37")))
        self.assertEqual(totals, (432200, 432200))

    def test_w4_repayment_listed_on_one_loan(self):
        result = books.run(w4(k95()))
        self.assertEqual(lines(entry(result, "2024", "J24-06")),
                         ([("2102", 3200), ("6800", 46800)], [("1010", 50000)], 50000))
        bal, totals = tb(result, "2024")
        self.assertEqual((bal["2101"], bal["2102"], bal["6800"]), (-210000, 0, 46800))
        self.assertEqual(totals, (479000, 479000))

    def test_w_stops(self):
        for case, change in W.items():
            with self.subTest(case=case):
                d = k95()
                change(d)
                self.assertEqual(run_stop(d), self.stops[case])

    # ---- N: new stops ----

    def test_n_stops(self):
        for case, change in N.items():
            with self.subTest(case=case):
                d = k95()
                change(d)
                self.assertEqual(run_stop(d), self.stops[case])

    def test_n8_repayment_entry_names_a_receipt(self):
        self.assertEqual(hashlib.sha256(R1B.read_bytes()).hexdigest(), R1B_SHA256)
        c = next([x.strip() for x in line.strip().strip("|").split("|")]
                 for line in R1B.read_text(encoding="utf-8").splitlines() if line.startswith("| N8 "))
        d = k95()
        loan(d, "L1")["repayments"].append({"row_id": "K95-001", "interest": 0})
        self.assertEqual(run_stop(d), (c[2], ticks(c[3]), ticks(c[4])))

    # ---- R: B11 through run() and main() ----

    def tb_patch(self):
        original = books.trial_balance

        def patched(*args):
            out = original(*args)
            acc, v = out[0]
            return [(acc, v + KOBO)] + out[1:]
        return mock.patch.object(books, "trial_balance", patched)

    def sfp_patch(self):
        original = books.position_totals

        def patched(led):
            assets, claims = original(led)
            return assets + KOBO, claims
        return mock.patch.object(books, "position_totals", patched)

    def test_r1_r2_through_run(self):
        with self.tb_patch():
            self.assertEqual(run_stop(k95()), ("B11", "2023", "the trial balance before closing does not balance"))
        with self.sfp_patch():
            self.assertEqual(run_stop(k95()), ("B11", "2023", "the statement of financial position does not balance"))

    def test_r3_r4_through_main(self):
        for patch, detail in ((self.tb_patch, "the trial balance before closing does not balance"),
                              (self.sfp_patch, "the statement of financial position does not balance")):
            with self.subTest(detail=detail), patch():
                code, out, err = main_in_process(k95())
                self.assertEqual(code, 3, err)
                self.assertEqual(out.splitlines(), [books.STATUS_LINE, "Stop: B11", f"Reason: {books.REASONS['B11']}",
                                                    "Row or input: 2023", f"Detail: {detail}"])

    def test_unpatched_main_succeeds(self):
        code, out, err = main_in_process(k95())
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["status_line"], books.STATUS_LINE)

    # ---- C: exit 1 ----

    def test_c_exit_1(self):
        for case, change in C.items():
            with self.subTest(case=case):
                d = k95()
                change(d)
                code, out, err = main_in_process(d)
                self.assertEqual((code, out), (1, ""))
                self.assertTrue(err.startswith(self.errors[case]), err)


if __name__ == "__main__":
    print(f"books.py under test: {TARGET / 'books.py'}")
    unittest.main()
