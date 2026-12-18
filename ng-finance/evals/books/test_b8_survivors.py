"""B8 tests for the mutate_b8.py survivors (Step 5.5, job B8), on invented fixtures only.

Cases: b8-expected-addendum-3.md S1 to S16 and b8-expected-addendum-5.md T19 (both pinned below). Helpers are those
of test_b8_open_items.py.

    python -B test_b8_survivors.py     # BOOKS_DIR=<folder> picks the scripts under test
"""
import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_b8_open_items as T     # noqa: E402

books, books_profile, books_report, soa = T.books, T.books_profile, T.books_report, T.soa
ADD3 = T.hand("b8-expected-addendum-3.md")
ADD3_SHA256 = "ea691226f8bdb1f28fbb3e715309a7833c7d5c8024b015a8d42ce8295bfe26ee"
ADD5 = T.hand("b8-expected-addendum-5.md")
ADD5_SHA256 = "0edd35269cc2ac8e61536dd8555b5e23c8b185c0f0b4610f9698abfbde807753"
VP2 = [("P1", "1/2", "2023-05-31", "2025-12-31"), ("P2", "1/2", "2023-05-31", "2025-12-31"), ("P1", "1", "2026-01-01", None)]


def partners(entries):
    return [{"code": c, "share": s, "from": f, "to": t, "supplied_by": "synthetic", "date": "2026-11-30"}
            for c, s, f, t in entries]


def money(x):
    return {"text": "-", "exact": str(x)}


class Addendum3(unittest.TestCase):
    def test_pin(self):
        self.assertEqual(hashlib.sha256(ADD3.read_bytes()).hexdigest(), ADD3_SHA256)

    @unittest.skipUnless(os.name == "nt", "Windows refuses '<' in a name; elsewhere O6 covers it")
    def test_s1_other_folder_failure(self):
        for script, extra in (("books_partners.py", []), ("statement_of_accounts.py", ["--period", "2024"])):
            with tempfile.TemporaryDirectory() as tmp:
                src, att = Path(tmp) / "in.json", Path(tmp) / "att.json"
                T.write_json(src, T.load(T.K95))
                att.write_text(json.dumps({"signers": T.K95_SIGNERS}), encoding="utf-8")
                value = str(Path(tmp) / "o<p")
                args = [src] + extra + (["--attestation", att] if extra else []) + ["--out", value]
                p = T.cli(script, args)
            with self.subTest(script=script):
                self.assertEqual((p.returncode, p.stdout, T.err(p)),
                                 (1, b"", f"input error: --out cannot be made a folder: {value}\n"))

    def test_s2_idle_needs_a_nil_balance(self):
        d = T.load(T.K95)
        period = copy.deepcopy(next(p for p in books.run(d)["periods"] if p["period"] == "2027"))
        cr = {"side": "Cr", "text": "100.00", "exact": "100"}
        period["ledgers"].append({"account": "3230", "name": "P3 current", "opening": cr, "postings": [], "closing": cr})
        prof = copy.deepcopy(d["books_profile"])
        prof["partners"].append({"code": "P3", "share": "1/2", "from": "2023-05-31", "to": "2026-12-31",
                                 "supplied_by": "synthetic", "date": "2026-11-30"})
        idle = soa.idle_partners(prof, period, books.day("2027-01-01"), books.day("2027-12-31"), ["P1", "P2", "P3"])
        self.assertEqual(idle, set())

    def test_s3_partner_code_on_a_bank_fee(self):
        prof = T.load(T.K95)["books_profile"]
        prof["partners"] = partners(VP2)
        rw = {"id": "X1", "trans_date": "2026-05-11 10:00:00", "category": "bank_fee", "counterparty": "P2"}
        self.assertEqual(books.dated_flags([rw], [("6100", 1, 0)], prof, False, False), [])

    def test_s4_row_keys(self):
        want = ("input error: row 1 must have exactly the keys id, account, trans_date, reference, remarks, "
                "beneficiary, source, debit, credit, balance, category, counterparty, transfer_pair\n")
        for change in ("extra key", "not an object"):
            d = T.load(T.K95)
            if change == "extra key":
                d["rows"][0]["note"] = "x"
            else:
                d["rows"][0] = 5
            p, _ = T.run_file("books.py", d)
            with self.subTest(change=change):
                self.assertEqual((p.returncode, T.err(p)), (1, want))

    def test_s5_books_input_error_wording(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            for path in (Path(tmp) / "missing.json", bad):
                p = T.cli("books.py", [path])
                with self.subTest(path=path.name):
                    self.assertEqual((p.returncode, p.stdout), (1, b""))
                    self.assertTrue(T.err(p).startswith("input error: "), T.err(p))
                    self.assertEqual(T.err(p).count("\n"), 1)

    def test_s6_profile_block_not_json(self):
        d = T.load(T.K95)
        del d["books_profile"]
        with tempfile.TemporaryDirectory() as tmp:
            src, cl = Path(tmp) / "in.json", Path(tmp) / "K95.local.md"
            T.write_json(src, d)
            cl.write_text("# K95\n\n## Books profile\n\n```json\n{\n```\n", encoding="utf-8")
            p = T.cli("books.py", [src, "--profile", cl])
        lines = p.stdout.decode("utf-8").splitlines()
        self.assertEqual(p.returncode, 3)
        self.assertEqual(lines[1:2] + lines[3:4], ["Stop: B1", f"Row or input: {cl}"])
        self.assertTrue(lines[4].startswith("Detail: books profile is not valid JSON: "), lines[4])

    def test_s7_item_not_an_object(self):
        d = T.load(T.K95)
        d["books_profile"]["accounts"][0] = "BK1"
        p, _ = T.run_file("books.py", d)
        self.assertEqual((p.returncode, p.stdout.decode()), (3, T.stop_text("B1", "books_profile.accounts[1]",
                                                                            "must be an object")))

    def test_s8_profile_kobo(self):
        from decimal import Decimal
        prof = T.load(T.K95)["books_profile"]
        prof["accounts"][0]["opening_balance"] = Decimal("0.05")
        books_profile.check_profile(prof)
        prof["accounts"][0]["opening_balance"] = Decimal("0.055")
        with self.assertRaises(books.BooksStop) as cm:
            books_profile.check_profile(prof)
        self.assertEqual((cm.exception.code, cm.exception.ref, cm.exception.reason),
                         ("B10", "books_profile.accounts[1].opening_balance", "an amount is not a whole number of kobo"))

    def test_s9_last_day_in_force(self):
        d = T.load(T.K95)
        d["books_profile"]["partners"] = partners([("P1", "1/2", "2023-05-31", "2025-01-01"),
                                                   ("P2", "1/2", "2023-05-31", "2025-01-01"),
                                                   ("P1", "1/2", "2025-01-02", None), ("P2", "1/2", "2025-01-02", None)])
        p, _ = T.run_file("books.py", d)
        self.assertEqual((p.returncode, p.stdout.decode()),
                         (3, T.stop_text("B8", "books_profile.partners 2025-01-02",
                                         "a share changes on a day that is not a period start")))

    def test_s10_provenance_date_null(self):
        d = T.load(T.K95)
        d["books_profile"]["partners"][0]["date"] = None
        p, _ = T.run_file("books.py", d)
        self.assertEqual((p.returncode, p.stdout.decode()), (3, T.stop_text("B1", "books_profile.partners[1].date",
                                                                            "must be a date YYYY-MM-DD")))

    def test_s11_s12_signed_exact_values(self):
        self.assertEqual(books_report.X(money("-3/2")), Fraction(-3, 2))
        self.assertEqual(books_report.signed({"side": "Cr", "text": "1.50", "exact": "3/2"}), Fraction(-3, 2))
        self.assertEqual(soa.X(money("-3/2")), Fraction(-3, 2))

    def test_s13_first_day_row_in_the_ledgers(self):
        d = T.load(T.K94)
        T.row(d, "K94-002").update({"category": "customer_income", "counterparty": "CUS1"})
        result = books.run(d)
        rep = books_report.report(d, d["books_profile"], result)
        period = next(p for p in rep["periods"] if p["period"] == "2025")
        cus1 = next(g for g in period["customer_ledger"] if g["code"] == "CUS1")
        self.assertEqual([(x["row"], x["amount"]["text"]) for x in cus1["rows"]],
                         [("K94-002", "50,000.00"), ("K94-005", "150,000.00")])

    def test_s14_s15_s16_statement_helpers(self):
        e = {"entry": "J24-01", "rows": ["X1"],
             "lines": [{"account": "2200:FAM1", "dr": money(5), "cr": None},
                       {"account": "2200:FAM10", "dr": None, "cr": money(5)}]}
        hits = soa.lines_on({"journal": [e]}, "2200:FAM1")
        self.assertEqual([(h[1], h[2]) for h in hits], [(5, 0)])
        self.assertEqual(soa.row_ids([(e, 0, 0), (e, 0, 0)]), ["X1"])
        loan = {"entry": "J24-02", "rows": ["X2"], "lines": [{"account": "2101", "dr": None, "cr": money(5)}]}
        self.assertEqual(soa.line_sum(loan, "2101", "dr"), 0)


class Addendum5(unittest.TestCase):
    def test_t19_amounts_before_text_check(self):
        self.assertEqual(hashlib.sha256(ADD5.read_bytes()).hexdigest(), ADD5_SHA256)   # pin first
        d = T.load(T.K95)
        d["books_profile"]["partners"][0]["supplied_by"] = "a|b"       # partners[1] in the stop line (from 1)
        d["books_profile"]["accounts"][0]["opening_balance"] = "0.055"  # accounts[1]; written as the number 0.055
        p, _ = T.run_file("books.py", d)
        self.assertEqual((p.returncode, p.stdout.decode("utf-8")),
                         (3, T.stop_text("B10", "books_profile.accounts[1].opening_balance",
                                         "an amount is not a whole number of kobo")))


if __name__ == "__main__":
    unittest.main()
