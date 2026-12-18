"""B8 tests for the stop-coverage gaps G1 and G2 (Step 5.5, job B8), on invented fixtures only.

Cases, wording and refs: b8-gaps-expected.md (pinned below) sections 2 and 3. G3 needs no case (Anthony's ruling
of 2026-11-30, recorded in section 1 of that file).

    python -B test_b8_entity_stops.py     # BOOKS_DIR=<folder> picks the scripts under test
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
from fractions import Fraction
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
SCRIPTS = PLUGIN / "scripts"
DEFAULT = HERE if (HERE / "books.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books                      # noqa: E402
from money import load_json       # noqa: E402

INPUTS = HERE / "inputs"
GAPS = next(p for p in (HERE / "b8-gaps-expected.md", HERE / "hand" / "b8-gaps-expected.md") if p.is_file())
GAPS_SHA256 = "66f816b31f9f3e08d1ebca6c2de890c592ea20f648edeca71eb6b085526e5af7"
K95, K94, K93 = (INPUTS / f for f in ("K95-books-partnership.json", "K94-books-company.json",
                                       "K93-books-individual.json"))
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}
ENV.pop("PYTHONIOENCODING", None)
K95_SIGNERS = [{"signer": c, "name": n, "supplied_by": "synthetic", "date": "2026-11-26"}
               for c, n in (("P1", "Partner One (synthetic)"), ("P2", "Partner Two (synthetic)"))]


def load(path):
    return load_json(Path(path).read_text(encoding="utf-8"))


def write_json(path, d):
    text = json.dumps(d, default=str, ensure_ascii=False)
    Path(path).write_text(re.sub(r'"(-?\d+\.\d+)"', r"\1", text), encoding="utf-8")


def row(d, rid):
    return next(r for r in d["rows"] if r["id"] == rid)


def cli(script, args):
    return subprocess.run([sys.executable, "-B", str(TARGET / script)] + [str(a) for a in args], capture_output=True,
                          env=ENV)


def err(p):
    return p.stderr.decode("utf-8").replace("\r\n", "\n")


def stop_text(code, ref, detail):
    return "\n".join([books.STATUS_LINE, f"Stop: {code}", f"Reason: {books.REASONS[code]}", f"Row or input: {ref}",
                      f"Detail: {detail}"]) + "\n"


def run_input(script, d, extra=()):
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "in.json", Path(tmp) / "out"
        write_json(src, d)
        args = [src] + list(extra) + ([] if script == "books.py" else ["--out", out])
        p = cli(script, args)
        made = out.exists()
    return p, made


class self_raises:
    def __enter__(self):
        return self

    def __exit__(self, kind, value, tb):
        self.exception = value
        return isinstance(value, books.BooksStop)


def books_stop(d):
    with self_raises() as cm:
        books.run(d)
    e = getattr(cm, "exception", None)
    return (e.code, e.ref, e.reason) if e is not None else None


class Pin(unittest.TestCase):
    def test_hand_file(self):
        self.assertEqual(hashlib.sha256(GAPS.read_bytes()).hexdigest(), GAPS_SHA256)


class G1(unittest.TestCase):
    """b8-gaps-expected.md section 2: the sites untested for every entity."""

    def input_error(self, change, want, scripts=("books.py", "books_report.py")):
        for script in scripts:
            d = load(K95)
            change(d)
            p, made = run_input(script, d)
            with self.subTest(script=script, want=want):
                self.assertEqual((p.returncode, p.stdout, err(p), made), (1, b"", want + "\n", False))

    def test_g1_1_rows_not_a_list(self):
        self.input_error(lambda d: d.__setitem__("rows", {}), "input error: rows must be a list")

    def test_g1_2_to_g1_8(self):
        cases = [
            ("id", "", "input error: row 1 id must be non-empty text"),
            ("account", "  ", "input error: row 1 account must be non-empty text"),
            ("reference", 5, "input error: row 1 reference must be text"),
            ("counterparty", "", "input error: row 1 counterparty must be non-empty text or null"),
            ("debit", "0", "input error: row 1 debit must be a number in naira"),
            ("debit", True, "input error: row 1 debit must be a number in naira"),
            ("trans_date", "2023-05-31T10:00:00", "input error: row 1 trans_date must be YYYY-MM-DD HH:MM:SS"),
            ("trans_date", "2023-02-30 10:00:00", "input error: row 1 trans_date is not a real date-time"),
        ]
        for key, value, want in cases:
            self.input_error(lambda d, k=key, v=value: d["rows"][0].__setitem__(k, v), want)

    def test_g1_9_usage(self):
        for args in ([], [K95, "--bogus"]):
            p = cli("books.py", args)
            with self.subTest(args=args):
                self.assertEqual((p.returncode, p.stdout), (1, b""))
                self.assertTrue(err(p).startswith("usage: books.py"), err(p))

    def test_g1_10_report_profile_missing(self):
        d = load(K95)
        del d["books_profile"]
        p, made = run_input("books_report.py", d)
        self.assertEqual((p.returncode, p.stdout.decode(), made),
                         (3, stop_text("B1", "books_profile", "books profile missing"), False))

    def test_g1_11_statement_profile_missing(self):
        d = load(K95)
        del d["books_profile"]
        with tempfile.TemporaryDirectory() as tmp:
            src, att, out = Path(tmp) / "in.json", Path(tmp) / "att.json", Path(tmp) / "o"
            write_json(src, d)
            att.write_text(json.dumps({"signers": K95_SIGNERS}), encoding="utf-8")
            p = cli("statement_of_accounts.py", [src, "--period", "2024", "--attestation", att, "--out", out])
            made = out.exists()
        self.assertEqual((p.returncode, p.stdout.decode(), made),
                         (3, stop_text("B1", "books_profile", "books profile missing"), False))


class G2(unittest.TestCase):
    """b8-gaps-expected.md section 3: the entity-path cells."""

    def test_g2_1_individual_share_capital(self):
        d = load(K93)
        row(d, "K93-001")["category"] = "share_capital"
        self.assertEqual(books_stop(d), ("B4", "K93-001", "category 'share_capital' is for a company"))

    def test_g2_2_company_no_counterparty(self):
        d = load(K94)
        row(d, "K94-006").update({"category": "uncategorized", "counterparty": "SUP1"})
        self.assertEqual(books_stop(d), ("B4", "K94-006", "category 'uncategorized' takes no counterparty"))

    def test_g2_3_company_unknown_counterparty(self):
        d = load(K94)
        row(d, "K94-007")["counterparty"] = "ZZ9"
        self.assertEqual(books_stop(d), ("B4", "K94-007",
                                         "counterparty 'ZZ9' is not in books_profile.counterparties or directors"))

    def tb_patch(self, name):
        original = getattr(books, name)

        def patched(*args, **kw):
            tb = original(*args, **kw)
            return [(tb[0][0], tb[0][1] + Fraction(1, 100))] + list(tb[1:])
        return mock.patch.object(books, name, patched)

    def sfp_patch(self):
        original = books.position_totals

        def patched(led):
            assets, claims = original(led)
            return assets + Fraction(1, 100), claims
        return mock.patch.object(books, "position_totals", patched)

    def test_g2_4_to_g2_7(self):
        tb = "the trial balance before closing does not balance"
        sfp = "the statement of financial position does not balance"
        for name, path, label, helper in (("G2-4", K94, "2025", "trial_balance"),
                                          ("G2-6", K93, "2024", "trial_balance_individual")):
            with self.subTest(case=name), self.tb_patch(helper):
                self.assertEqual(books_stop(load(path)), ("B11", label, tb))
        for name, path, label in (("G2-5", K94, "2025"), ("G2-7", K93, "2024")):
            with self.subTest(case=name), self.sfp_patch():
                self.assertEqual(books_stop(load(path)), ("B11", label, sfp))

    def test_g2_8_main(self):
        import io
        for path, label, helper in ((K94, "2025", "trial_balance"), (K93, "2024", "trial_balance_individual")):
            out = io.StringIO()
            with self.tb_patch(helper), mock.patch.object(sys, "stdout", out):
                code = books.main([str(path)])
            with self.subTest(path=path.name):
                self.assertEqual((code, out.getvalue()),
                                 (3, stop_text("B11", label, "the trial balance before closing does not balance")))

    def test_g2_9_to_g2_12_profile(self):
        def shares(p):
            p["partnership_shares"] = []

        def no_dp(p):
            del p["counterparties"][5]["drawings_partner"]

        def dp_on_supplier(p):
            p["counterparties"][2]["drawings_partner"] = "D1"

        def purpose(p):
            p["counterparties"].append({"code": "LND1", "role": "lender", "supplied_by": "synthetic",
                                        "date": "2026-11-30"})
            p["loans"].append({"id": "L1", "lender": "LND1", "ledger": "2101", "principal": 1000,
                               "received_on": "2025-05-01", "purpose": "business", "repayments": [],
                               "supplied_by": "synthetic", "date": "2026-11-30"})
        cases = [("G2-9", shares, "books_profile.partnership_shares", "partnership_shares is for an individual only"),
                 ("G2-10", no_dp, "books_profile.counterparties[6].drawings_partner",
                  "missing key 'drawings_partner' (a family counterparty needs one)"),
                 ("G2-11", dp_on_supplier, "books_profile.counterparties[3].drawings_partner",
                  "drawings_partner is for a family counterparty only"),
                 ("G2-12", purpose, "books_profile.loans[1].purpose", "a key the script does not know: 'purpose'")]
        for name, change, ref, detail in cases:
            d = load(K94)
            self.assertEqual(d["books_profile"]["counterparties"][5]["code"], "FAM1")
            self.assertEqual(d["books_profile"]["counterparties"][2]["code"], "SUP1")
            change(d["books_profile"])
            with self.subTest(case=name):
                self.assertEqual(books_stop(d), ("B1", ref, detail))
                p, made = run_input("books.py", d)
                self.assertEqual((p.returncode, p.stdout.decode()), (3, stop_text("B1", ref, detail)))


if __name__ == "__main__":
    unittest.main()
