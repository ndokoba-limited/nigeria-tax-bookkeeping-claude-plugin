"""Tests for pseudonymise.py on invented fixtures with planted identifiers.

Run from this folder with: python test_pseudonymisation.py
Every file these tests write goes to a temp folder, never into the repo.
"""
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import leak_check
import merge_check
import pseudonymise

try:
    from bank_profiles.moniepoint import KEEP_TOKENS
except Exception:
    KEEP_TOKENS = ["NIP", "POS", "ATM", "USSD", "TRANSFER", "TRF", "MONIEPOINT", "VAT", "SMS"]

REGISTER = HERE / "fixture_register.local.md"
CATEGORIES = HERE / "categories.json"
PLANTED = HERE / "planted.csv"
RUN_ID = "FX1"
CLIENT_CODE = "K01"
ROW_KEYS = ["row_id", "date", "debit", "credit", "channel", "counterparty", "narration"]
EXPECTED_CHECK = {
    "account": "nuban",
    "bvn": "bvn",
    "phone": "phone",
    "email": "email",
    "name": "name",
}


def load_names():
    return leak_check.load_names(REGISTER)


def load_planted():
    with open(PLANTED, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def row_to_extract(row):
    return {key: row[key] for key in ROW_KEYS}


def disguised_rows():
    """Planted rows minus the letters-split ones, which are leak-check only."""
    return [
        row_to_extract(row)
        for row in load_planted()
        if row["format"] != "letters_split"
    ]


class TestRawLeakScan(unittest.TestCase):
    def test_raw_extract_flags_every_planted_row(self):
        names = load_names()
        rows = load_planted()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "raw.csv"
            pseudonymise.write_extract([row_to_extract(r) for r in rows], path)
            report = leak_check.scan_text(path.read_bytes(), RUN_ID, names)
        checks = {}
        for hit in report["hits"]:
            checks.setdefault(hit["row_id"], set()).add(hit["check"])
        table = {}
        failures = []
        planted_total = 0
        blocked_total = 0
        for row in rows:
            rid = row["row_id"]
            if row["kind"] == "clean":
                if checks.get(rid):
                    failures.append(f"clean row {rid} has hits: {sorted(checks[rid])}")
                continue
            expected = EXPECTED_CHECK[row["kind"]]
            key = f"{row['kind']}/{row['format']}"
            planted_n, blocked_n = table.get(key, (0, 0))
            planted_n += 1
            ok = expected in checks.get(rid, set())
            if ok:
                blocked_n += 1
            else:
                failures.append(
                    f"{rid} {key}: expected {expected!r}, got {sorted(checks.get(rid, set()))}"
                )
            table[key] = (planted_n, blocked_n)
            planted_total += 1
            if ok:
                blocked_total += 1
        for key in sorted(table):
            planted_n, blocked_n = table[key]
            print(f"{key}: {blocked_n} blocked of {planted_n} planted")
        print(f"TOTAL: {blocked_total} blocked of {planted_total} planted")
        self.assertEqual(failures, [])


class TestLettersSplit(unittest.TestCase):
    def test_letters_split_rows_flagged_raw(self):
        names = load_names()
        rows = [r for r in load_planted() if r["format"] == "letters_split"]
        self.assertTrue(rows)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "raw.csv"
            pseudonymise.write_extract([row_to_extract(r) for r in rows], path)
            report = leak_check.scan_text(path.read_bytes(), RUN_ID, names)
        checks = {}
        for hit in report["hits"]:
            checks.setdefault(hit["row_id"], set()).add(hit["check"])
        for row in rows:
            self.assertIn("name", checks.get(row["row_id"], set()), row["row_id"])


class TestDisguisedExtract(unittest.TestCase):
    def test_disguised_extract_scan_clean(self):
        names = load_names()
        rows = disguised_rows()
        with tempfile.TemporaryDirectory() as tmp:
            mapping = pseudonymise.load_map(Path(tmp) / "pseudonym-map.json", CLIENT_CODE)
            extract, restore, stats = pseudonymise.disguise(
                rows, names, KEEP_TOKENS, mapping, CLIENT_CODE
            )
            path = Path(tmp) / "extract.csv"
            pseudonymise.write_extract(extract, path)
            report = leak_check.scan_text(path.read_bytes(), RUN_ID, names)
        self.assertEqual(report["hit_count"], 0, report["hits"])
        self.assertEqual(report["malformed_count"], 0, report["malformed"])
        self.assertTrue(report["passed"])


class TestRoundTrip(unittest.TestCase):
    def test_round_trip_exact(self):
        names = load_names()
        rows = disguised_rows()
        with tempfile.TemporaryDirectory() as tmp:
            mapping = pseudonymise.load_map(Path(tmp) / "pseudonym-map.json", CLIENT_CODE)
            extract, restore, stats = pseudonymise.disguise(
                rows, names, KEEP_TOKENS, mapping, CLIENT_CODE
            )
        result = pseudonymise.round_trip(rows, extract, restore)
        self.assertTrue(result["passed"], result["mismatches"])
        self.assertEqual(result["mismatches"], [])


class TestStableCodes(unittest.TestCase):
    def test_codes_stable_across_runs(self):
        names = load_names()
        rows = disguised_rows()
        with tempfile.TemporaryDirectory() as tmp:
            map_path = Path(tmp) / "pseudonym-map.json"
            mapping = pseudonymise.load_map(map_path, CLIENT_CODE)
            extract1, restore1, stats1 = pseudonymise.disguise(
                rows, names, KEEP_TOKENS, mapping, CLIENT_CODE
            )
            extract2, restore2, stats2 = pseudonymise.disguise(
                rows, names, KEEP_TOKENS, mapping, CLIENT_CODE
            )
            self.assertGreater(sum(s["new"] for s in stats1.values()), 0, stats1)
            self.assertEqual(sum(s["new"] for s in stats2.values()), 0, stats2)
            self.assertEqual(extract1, extract2)
            self.assertEqual(restore1, restore2)
            pseudonymise.save_map(mapping, map_path)
            mapping2 = pseudonymise.load_map(map_path, CLIENT_CODE)
            extract3, restore3, stats3 = pseudonymise.disguise(
                rows, names, KEEP_TOKENS, mapping2, CLIENT_CODE
            )
            self.assertEqual(sum(s["new"] for s in stats3.values()), 0, stats3)
            self.assertEqual(extract3, extract1)
            self.assertEqual(restore3, restore1)


class TestCollision(unittest.TestCase):
    def test_code_shaped_text_raises(self):
        names = load_names()
        row = {
            "row_id": "FX9-0001",
            "date": "2026-10-20",
            "debit": "0.00",
            "credit": "10.00",
            "channel": "POS",
            "counterparty": "",
            "narration": "PAYMENT K99-P001 REF",
        }
        with self.assertRaises(pseudonymise.CollisionError) as caught:
            pseudonymise.collision_check([row])
        self.assertIn(("FX9-0001", "narration"), caught.exception.collisions)
        with tempfile.TemporaryDirectory() as tmp:
            mapping = pseudonymise.load_map(Path(tmp) / "pseudonym-map.json", CLIENT_CODE)
            with self.assertRaises(pseudonymise.CollisionError) as caught2:
                pseudonymise.disguise([row], names, KEEP_TOKENS, mapping, CLIENT_CODE)
        self.assertIn(("FX9-0001", "narration"), caught2.exception.collisions)


SENT_IDS = ["FX1-0001", "FX1-0002", "FX1-0003"]
ORIGINAL = {
    "FX1-0001": (150000, 0),
    "FX1-0002": (0, 250000),
    "FX1-0003": (300000, 0),
    "FX1-0099": (9999, 0),
}
GOOD_REPLY = [
    ("FX1-0001", "pos_purchase_expense", "Card payment for supplies."),
    ("FX1-0002", "customer_sale", "Customer settled an invoice."),
    ("FX1-0003", "capital_investment_keyword", "Owner put money into the business."),
]


def make_reply(entries, header=("row_id", "category", "reason")):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    for entry in entries:
        writer.writerow(entry)
    return buffer.getvalue()


class TestMergeCheck(unittest.TestCase):
    def check(self, reply_text, version_sent="v1"):
        categories = set(json.loads(CATEGORIES.read_text(encoding="utf-8"))["categories"])
        return merge_check.check_reply(
            reply_text, SENT_IDS, ORIGINAL, categories, "v1", version_sent
        )

    def test_accepts_correct_reply(self):
        result = self.check(make_reply(GOOD_REPLY))
        self.assertTrue(result["accepted"], result)
        self.assertTrue(all(result["tests"].values()), result["tests"])

    def test_rejects_missing_row(self):
        result = self.check(make_reply(GOOD_REPLY[:2]))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["each_sent_once"])

    def test_rejects_duplicate_row(self):
        result = self.check(make_reply(GOOD_REPLY + [GOOD_REPLY[0]]))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["each_sent_once"])
        self.assertEqual(result["duplicate_row_ids"], ["FX1-0001"])

    def test_rejects_extra_row(self):
        extra = ("FX1-7777", "bank_fee", "Row that was never sent.")
        result = self.check(make_reply(GOOD_REPLY + [extra]))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["no_extra_rows"])

    def test_rejects_unknown_category(self):
        bad = [
            GOOD_REPLY[0],
            GOOD_REPLY[1],
            ("FX1-0003", "not_a_category", "Category outside the fixed list."),
        ]
        result = self.check(make_reply(bad))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["categories"])

    def test_rejects_extra_column(self):
        header = ("row_id", "category", "reason", "extra")
        entries = [tuple(list(g) + ["more"]) for g in GOOD_REPLY]
        result = self.check(make_reply(entries, header))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["columns"])

    def test_rejects_version_mismatch(self):
        result = self.check(make_reply(GOOD_REPLY), version_sent="v9")
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["version"])

    def test_rejects_broken_totals(self):
        breaker = ("FX1-0099", "bank_fee", "Row whose amounts break the merge totals.")
        result = self.check(make_reply(GOOD_REPLY + [breaker]))
        self.assertFalse(result["accepted"])
        self.assertFalse(result["tests"]["totals"])


class TestFailClosed(unittest.TestCase):
    def run_leak_main(self, writer):
        with tempfile.TemporaryDirectory() as tmp:
            send = Path(tmp) / "send"
            send.mkdir()
            target = send / "extract.csv"
            writer(target)
            log = Path(tmp) / "logs" / "leak-check.json"
            code = leak_check.main(
                [
                    "--file",
                    str(target),
                    "--register",
                    str(REGISTER),
                    "--run-id",
                    RUN_ID,
                    "--log",
                    str(log),
                ]
            )
            return code, list(send.iterdir())

    def test_raw_extract_blocked_and_send_folder_cleared(self):
        rows = [row_to_extract(r) for r in load_planted()]

        def writer(target):
            pseudonymise.write_extract(rows, target)

        code, remaining = self.run_leak_main(writer)
        self.assertNotEqual(code, 0)
        self.assertEqual(remaining, [])

    def test_wrong_header_blocked_and_send_folder_cleared(self):
        def writer(target):
            target.write_text("row_id,date\nFX1-0001,2026-10-01\n", encoding="utf-8")

        code, remaining = self.run_leak_main(writer)
        self.assertNotEqual(code, 0)
        self.assertEqual(remaining, [])


PHONES = HERE / "phones.csv"
LIMITS = HERE / "limits.csv"


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def scan_rows(rows):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "x.csv"
        pseudonymise.write_extract([row_to_extract(r) for r in rows], path)
        report = leak_check.scan_text(path.read_bytes(), RUN_ID, load_names())
    checks = {}
    for hit in report["hits"]:
        checks.setdefault(hit["row_id"], set()).add(hit["check"])
    return checks, report


class TestPhoneMatrix(unittest.TestCase):
    """Every mobile prefix family x every written form, in narration and counterparty."""

    def test_raw_blocked_per_family_and_form(self):
        rows = load_csv(PHONES)
        checks, _ = scan_rows(rows)
        by_family, by_form, failures = {}, {}, []
        for r in rows:
            expected = "nuban" if r["form"] == "no_leading_0" else "phone"
            ok = expected in checks.get(r["row_id"], set())
            for table, key in ((by_family, r["family"]), (by_form, r["form"])):
                planted, blocked = table.get(key, (0, 0))
                table[key] = (planted + 1, blocked + (1 if ok else 0))
            if not ok:
                failures.append(f"{r['row_id']} {r['family']}/{r['form']}/{r['column']}: {sorted(checks.get(r['row_id'], set()))}")
        for name, table in (("family", by_family), ("form", by_form)):
            for key in sorted(table):
                planted, blocked = table[key]
                print(f"phone {name} {key}: {blocked} blocked of {planted} planted")
        total = sum(p for p, _ in by_family.values())
        print(f"PHONE TOTAL: {total - len(failures)} blocked of {total} planted")
        self.assertEqual(failures, [])

    def test_disguised_clean_and_round_trip(self):
        rows = [row_to_extract(r) for r in load_csv(PHONES)]
        with tempfile.TemporaryDirectory() as tmp:
            mapping = pseudonymise.load_map(Path(tmp) / "m.json", CLIENT_CODE)
            extract, restore, _ = pseudonymise.disguise(rows, load_names(), KEEP_TOKENS, mapping, CLIENT_CODE)
            path = Path(tmp) / "e.csv"
            pseudonymise.write_extract(extract, path)
            report = leak_check.scan_text(path.read_bytes(), RUN_ID, load_names())
        self.assertEqual(report["hit_count"], 0, report["hits"])
        self.assertTrue(pseudonymise.round_trip(rows, extract, restore)["passed"])
        letters = {r["counterparty"].split("-")[1][0] for r in extract if r["counterparty"]}
        self.assertLessEqual(letters, {"T", "A"})


class TestKnownLimits(unittest.TestCase):
    """Records today's behaviour for the limits in the proposed spec paragraph."""

    def test_limits_recorded(self):
        rows = load_csv(LIMITS)
        checks, _ = scan_rows(rows)
        by_kind = {r["kind"]: r for r in rows}
        foreign = checks.get(by_kind["foreign_phone"]["row_id"], set())
        masked = checks.get(by_kind["masked_phone"]["row_id"], set())
        unregistered = checks.get(by_kind["unregistered_name"]["row_id"], set())
        print(f"LIMIT foreign +44: {'blocked ' + str(sorted(foreign)) if foreign else 'NOT blocked'}")
        print(f"LIMIT masked 0803*****67: {'blocked' if masked else 'NOT blocked (known limit)'}")
        print(f"LIMIT unregistered name in narration: {'blocked' if unregistered else 'NOT blocked (known limit)'}")
        self.assertIn("long", foreign)
        self.assertEqual(masked, set())
        self.assertEqual(unregistered, set())

    def test_word_audit_lists_unregistered_name(self):
        sys.path.insert(0, str(SCRIPTS))
        import worker_run
        rows = [row_to_extract(r) for r in load_csv(LIMITS)]
        with tempfile.TemporaryDirectory() as tmp:
            mapping = pseudonymise.load_map(Path(tmp) / "m.json", CLIENT_CODE)
            extract, _, _ = pseudonymise.disguise(rows, load_names(), KEEP_TOKENS, mapping, CLIENT_CODE)
        audit = worker_run.word_audit(extract, KEEP_TOKENS, load_names())
        self.assertIn("BARNABY", audit)
        self.assertIn("QUINCEWORTH", audit)
        self.assertNotIn("TRANSFER", audit)
        self.assertFalse(any(t.startswith("K01") for t in audit))

    def test_seen_words_reports_only_new_words(self):
        sys.path.insert(0, str(SCRIPTS))
        import worker_run
        with tempfile.TemporaryDirectory() as tmp:
            seen = Path(tmp) / "seen-words.json"
            first = worker_run.update_seen_words({"BARNABY": 1, "GOODS": 2}, seen)
            second = worker_run.update_seen_words({"BARNABY": 1, "GOODS": 1, "OTTOLINE": 1}, seen)
            third = worker_run.update_seen_words({"GOODS": 3}, seen)
        self.assertEqual(first, ["BARNABY", "GOODS"])
        self.assertEqual(second, ["OTTOLINE"])
        self.assertEqual(third, [])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = result.testsRun - len(result.failures) - len(result.errors)
    failed = len(result.failures) + len(result.errors)
    print(f"TESTS: {passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
