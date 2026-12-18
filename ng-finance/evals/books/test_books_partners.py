"""B4 tests: books_partners.py against the hand file, to the kobo.

Expected values are read from b4-expected.md, its two addenda and two errata (sha256 pinned below): the full
expected markdown for K95 and K92 run A, the sections that differ for the
variants VT (thirds, a partner joining) and VL (a loss with a half kobo), the
JSON exact values, the summary lines and the rule cases of section 8.

Also: the K95 fixture, books-expected.md and the K95 books stdout (382bb616)
unchanged; two runs byte-identical; a cp1252 console run; stops and exit
codes passed through from books.py. Addendum 3: on a cp1252 console, stdout
UTF-8 and LF as books.py, the JSON file bytes, a nested --out, input errors
and --help.

    python -B test_books_partners.py       # BOOKS_DIR=<folder> picks the books_partners.py under test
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

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
SCRIPTS = PLUGIN / "scripts"
DEFAULT = HERE if (HERE / "books_partners.py").is_file() else SCRIPTS
TARGET = Path(os.environ.get("BOOKS_DIR", DEFAULT)).resolve()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(TARGET))

import books  # noqa: E402
import books_partners  # noqa: E402
from money import load_json  # noqa: E402

HAND = PLUGIN / "evals" / "books" / "hand"
INPUTS = PLUGIN / "evals" / "books" / "inputs"
B4 = next(p for p in (HERE / "b4-expected.md", HERE / "hand" / "b4-expected.md") if p.is_file())
ERRATUM = B4.with_name("b4-expected-erratum.md")
ADDENDUM = B4.with_name("b4-expected-addendum.md")
ERRATUM2 = B4.with_name("b4-expected-erratum-2.md")
ADDENDUM2 = B4.with_name("b4-expected-addendum-2.md")
ADDENDUM3 = B4.with_name("b4-expected-addendum-3.md")
PINS = {
    ADDENDUM3: "549afd3a4e816a2206ebfa36281211db27cccacf5c5f901f7da19ee96e08eff6",
    B4: "6b5ec4a5a6a444e835b73420574adaf05fa99ca08bdf5284b1c02c3707751f37",
    ERRATUM: "7a4d797458775a3e202e9b99f772db1ff4c1c3774bd6eef5a4ccea091e983e41",
    ADDENDUM: "f58c3541758138faedad7bfe42b3a0cc527882952747b226fa08f6f9187a04fc",
    ERRATUM2: "deada63b929aa42dd9f0edc95296c4425bb5205f2a6d970c63388720bc03ce65",
    ADDENDUM2: "1f39d33c7f21cbf2afd351603dfc325ecbd4b9b9688346fbf988a05f92241d4a",
    HAND / "books-expected.md": "2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589",
    INPUTS / "K95-books-partnership.json": "55c298ffb19fc2f4c5596541864b302d860d9380a00832128852e07dfc0c9bbb",
    INPUTS / "K92-run-a.json": "93f99a42e3addd4bc4d1e7b157b3c25577c2e15843d8fe34b85c70b6be092eba",
}
K95_STDOUT_SHA256 = "382bb61636930e1810a5d5cfae38a2b560881c028385e9c331ce2b6ae28ea6c8"
K95 = INPUTS / "K95-books-partnership.json"
K92A = INPUTS / "K92-run-a.json"
B4T = B4.read_text(encoding="utf-8")
BLOCKS = re.findall(r"```markdown\n(.*?)```", B4T, re.S)          # K95, VT, VL, K92 run A
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(TARGET), str(SCRIPTS)])}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def section(n):
    """Text of b4-expected.md section n (from its heading to the next '## ')."""
    m = re.search(rf"^## {n}\. .*?(?=^## \d+\. |\Z)", B4T, re.S | re.M)
    return m.group(0)


def summary_line(n):
    if n == 6:                                               # b4-expected-erratum.md E1 overrides section 6
        return re.search(r"Summary: `([^`]+)`", ERRATUM.read_text(encoding="utf-8")).group(1)
    return re.search(r"Summary(?: line)?: `([^`]+)`", section(n)).group(1)


def sections(md):
    """Markdown split at '## ' headings: (head, {heading: text})."""
    parts = re.split(r"(?m)^(?=## )", md)
    return parts[0], {p.split("\n", 1)[0]: p for p in parts[1:]}


def with_sections(base, block):
    """The K95 file with the '## ' sections of block in place of its own."""
    head, mine = sections(base)
    _, new = sections(block)
    assert set(new) <= set(mine), set(new) - set(mine)
    last_key = "## Not allocated to partners"
    last_line = mine[last_key].rstrip("\n").rsplit("\n", 1)[1]
    out = []
    for k, text in mine.items():
        if k in new:
            text = new[k].rstrip("\n") + ("\n\n" + last_line if k == last_key else "")
        out.append(text.rstrip("\n"))
    return head + "\n\n".join(out) + "\n"


def load(path):
    return load_json(Path(path).read_text(encoding="utf-8"))


def vt():
    """b4-expected.md section 5."""
    data = load(K95)
    rows = []
    for code, s, f, t in re.findall(r"^\| (P\d) \| (\d/\d) \| (\d{4}-\d\d-\d\d) \| (\d{4}-\d\d-\d\d|null) \|$",
                                    section(5), re.M):
        rows.append({"code": code, "share": s, "from": f, "to": None if t == "null" else t,
                     "supplied_by": "synthetic", "date": "2026-11-26"})
    assert len(rows) == 5
    data["books_profile"]["partners"] = rows
    return data


def vl():
    """b4-expected.md section 6."""
    data = load(K95)
    adj = json.loads(re.search(r"`(\{\"row_id\": \"K95-012\".*?\})`", section(6)).group(1))
    data["books_profile"]["adjustments"].append(adj)
    return data


CACHE = {}


def rep(name):
    if name not in CACHE:
        data = {"K95": lambda: load(K95), "VT": vt, "VL": vl, "A": lambda: load(K92A)}[name]()
        CACHE[name] = books_partners.run(data)[1]
    return CACHE[name]


def cli(args, env=None):
    return subprocess.run([sys.executable, "-B", str(TARGET / "books_partners.py")] + [str(a) for a in args],
                          capture_output=True, env=env or ENV)


class Pins(unittest.TestCase):
    def test_pins(self):
        for path, want in PINS.items():
            self.assertEqual(sha(path), want, path)

    def test_target(self):
        print(f"books_partners.py under test: {TARGET / 'books_partners.py'}", file=sys.stderr)
        self.assertEqual(Path(books_partners.__file__).resolve(), (TARGET / "books_partners.py").resolve())

    def test_k95_books_stdout_unchanged(self):
        out = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(K95)], capture_output=True)
        self.assertEqual(out.returncode, 0)
        self.assertEqual(hashlib.sha256(out.stdout).hexdigest(), K95_STDOUT_SHA256)

    def test_blocks(self):
        self.assertEqual(len(BLOCKS), 4)


class Markdown(unittest.TestCase):
    def test_k95_whole_file(self):                           # done-when: 2024 at 1/2, 2027 at 3/10 and 7/10
        self.assertEqual(books_partners.markdown(rep("K95")), BLOCKS[0])

    def test_k92_run_a_whole_file(self):
        self.assertEqual(books_partners.markdown(rep("A")), BLOCKS[3])

    def test_vt(self):
        self.assertEqual(books_partners.markdown(rep("VT")), with_sections(BLOCKS[0], BLOCKS[1]))

    def test_vl(self):
        self.assertEqual(books_partners.markdown(rep("VL")), with_sections(BLOCKS[0], BLOCKS[2]))

    def test_variant_builder(self):                          # the splice keeps K95's other sections
        got = with_sections(BLOCKS[0], BLOCKS[2])
        self.assertIn("| P1 | 3/10 | 2027-01-01 | open | synthetic | 2026-11-04 |", got)
        self.assertIn("67,500.51", got)
        self.assertTrue(got.endswith(books_partners.LAST_LINE + "\n"))
        self.assertTrue(got.startswith(books.STATUS_LINE + "\n\n# Partner allocation"))

    def test_summary_lines(self):
        for name, n in (("K95", 4), ("VT", 5), ("VL", 6), ("A", 7)):
            self.assertEqual(books_partners.summary(rep(name)), summary_line(n), name)


class Json(unittest.TestCase):
    def test_key_order(self):
        r = rep("VT")
        self.assertEqual(list(r), ["status_line", "client_code", "agreement", "periods", "current_accounts"])
        self.assertEqual(r["status_line"], books.STATUS_LINE)
        self.assertEqual(list(r["agreement"][0]), ["partner", "share", "from", "to", "supplied_by", "date"])
        self.assertEqual(list(r["periods"][0]), ["period", "start", "end", "profit", "in_force", "allocation",
                                                 "printed_parts_sum", "rounding_difference", "not_allocated"])
        self.assertEqual(list(r["periods"][0]["in_force"][0]), ["partner", "share", "from", "to"])
        self.assertEqual(list(r["periods"][0]["allocation"][0]), ["partner", "share", "amount"])
        self.assertEqual(list(r["current_accounts"][0]), ["partner", "period", "opening", "share", "drawings",
                                                          "family_support", "family_support_rows", "closing",
                                                          "rounding_difference"])

    def test_k95_exact(self):
        r = rep("K95")
        p27 = r["periods"][4]
        self.assertEqual([Fraction(a["amount"]["exact"]) for a in p27["allocation"]],
                         [Fraction(1497003, 200), Fraction(3493007, 200)])
        self.assertEqual(Fraction(p27["rounding_difference"]["exact"]), Fraction(-1, 100))
        self.assertTrue(all(p["rounding_difference"] is None for p in r["periods"][:4]))
        closing = {(a["partner"], a["period"]): Fraction(a["closing"]["exact"]) for a in r["current_accounts"]}
        self.assertEqual(closing[("P1", "2027")], Fraction(19453431, 200))
        self.assertEqual(closing[("P2", "2027")], Fraction(4489887, 40))
        p24 = r["periods"][1]
        self.assertEqual([(e["partner"], e["share"], e["from"], e["to"]) for e in p24["in_force"]],
                         [("P1", "1/2", "2023-05-31", "2026-12-31"), ("P2", "1/2", "2023-05-31", "2026-12-31")])
        self.assertEqual([(e["partner"], e["share"], e["from"], e["to"]) for e in p27["in_force"]],
                         [("P1", "3/10", "2027-01-01", None), ("P2", "7/10", "2027-01-01", None)])
        self.assertEqual(p24["printed_parts_sum"], "136,807.02")

    def test_vt_not_in_force(self):
        r = rep("VT")
        for p in r["periods"][:2]:
            self.assertEqual(p["allocation"][2], {"partner": "P3", "share": None, "amount": None})
        p3 = [a for a in r["current_accounts"] if a["partner"] == "P3"]
        self.assertEqual([a["share"] for a in p3[:2]], [None, None])
        self.assertEqual(Fraction(p3[4]["closing"]["exact"]), Fraction(55950) + Fraction(1, 60))

    def test_family_rows(self):
        acc = {(a["partner"], a["period"]): a for a in rep("K95")["current_accounts"]}
        self.assertEqual(acc[("P1", "2024")]["family_support_rows"], ["K95-110"])
        self.assertEqual(Fraction(acc[("P1", "2024")]["family_support"]["exact"]), 12000)
        self.assertEqual(acc[("P2", "2024")]["family_support_rows"], ["K95-108"])
        self.assertEqual(acc[("P1", "2023")]["family_support_rows"], [])          # K95-013 clears what is held

    def test_not_allocated_are_flags(self):
        r = rep("A")
        for p in r["periods"]:
            self.assertEqual([f["code"] for f in p["not_allocated"]], ["F5", "F6"])


class RuleCases(unittest.TestCase):
    def test_exact_display(self):
        rows = re.findall(r"^\| (-?[\d./ ]+?) \| (\S[^|]*?) \| (-?[\d,]+\.\d\d) \|$", section(8), re.M)
        self.assertEqual(len(rows), 10)
        for value, want_shown, want_printed in rows:
            x = Fraction(value.replace(" ", ""))
            self.assertEqual(books_partners.exact_text(x), want_shown, value)
            self.assertEqual(books.text(x), want_printed, value)
            want_cell = want_printed if want_shown == want_printed else f"{want_shown}; {want_printed}"
            self.assertEqual(books_partners.shown(x), want_cell, value)

    def test_rounding_lines(self):
        r = books_partners.rounding
        self.assertEqual(r(Fraction(-5, 100), [Fraction(-15, 1000), Fraction(-35, 1000)]), Fraction(1, 100))
        self.assertEqual(r(Fraction(-5, 100), [Fraction(-25, 1000)] * 2), Fraction(1, 100))
        self.assertIsNone(r(Fraction(0), [Fraction(0), Fraction(0)]))
        # section 5, VT P1 2026: 46,648 121/150 + 39,316 2/3 - 20,000 = 65,965 71/150; line -0.01
        self.assertEqual(r(Fraction(65965) + Fraction(71, 150),
                           (Fraction(46648) + Fraction(121, 150), Fraction(39316) + Fraction(2, 3)),
                           (Fraction(20000),)), Fraction(-1, 100))
        self.assertIsNone(r(Fraction(46648) + Fraction(121, 150),                       # VT P1 2025, no line
                            (Fraction(3833214, 100), Fraction(24950, 3))))


class CommandLine(unittest.TestCase):
    def test_two_runs_identical_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            ra, rb = cli([K95, "--out", a]), cli([K95, "--out", b])
            self.assertEqual((ra.returncode, rb.returncode), (0, 0), ra.stderr)
            for name in ("partners-report.md", "partners-report.json"):
                self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())
            self.assertEqual((a / "partners-report.md").read_bytes(), BLOCKS[0].encode("utf-8"))
            lines = ra.stdout.decode("ascii").split("\n")
            self.assertEqual(lines[0], books.STATUS_LINE)
            self.assertEqual(lines[1], f"Wrote {a / 'partners-report.md'}")
            self.assertEqual(lines[2], f"Wrote {a / 'partners-report.json'}")
            self.assertEqual(lines[3:], [summary_line(4), ""])
            js = json.loads((a / "partners-report.json").read_text(encoding="utf-8"))
            self.assertEqual(js, json.loads(json.dumps(rep("K95"))))

    def test_cp1252_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = cli([K92A, "--out", tmp], env={**ENV, "PYTHONIOENCODING": "cp1252"})
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual((Path(tmp) / "partners-report.md").read_text(encoding="utf-8"), BLOCKS[3])

    def test_stop_passes_through(self):
        data = load(K95)
        data["books_profile"]["partners"][1]["share"] = "1/3"
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(data, default=float), encoding="utf-8")   # amounts under 10 digits
            out = cli([src, "--out", Path(tmp) / "o"])
            ref = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(src)], capture_output=True)
            self.assertEqual((out.returncode, ref.returncode), (3, 3))
            self.assertEqual(out.stdout, ref.stdout)
            self.assertIn(b"Stop: B8", out.stdout)
            self.assertFalse((Path(tmp) / "o").exists())

    def test_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            self.assertEqual(cli([bad, "--out", tmp]).returncode, 1)
            self.assertEqual(cli([K95]).returncode, 1)                       # --out is required
            self.assertEqual(cli([K95, "--profile", K95, "--out", tmp]).returncode, 1)
            self.assertEqual(cli([Path(tmp) / "missing.json", "--out", tmp]).returncode, 1)
            wrong = Path(tmp) / "wrong.json"
            wrong.write_text(json.dumps({"rows": [], "extra": 1}), encoding="utf-8")
            self.assertEqual(cli([wrong, "--out", tmp]).returncode, 1)


ADD = ADDENDUM.read_text(encoding="utf-8")


def vf(text=None):
    """b4-expected-addendum.md A1 (or A4 of addendum 2, given its text)."""
    data = load(K95)
    for rid, cat, cp, reason in re.findall(r"^\| (K95-\d+) \| (\w+) \| (\w+) \| ([^|]+?) \|$", text or ADD, re.M):
        data["books_profile"]["adjustments"].append({"row_id": rid, "category": cat, "counterparty": cp,
                                                      "reason": reason, "supplied_by": "synthetic",
                                                      "date": "2026-11-26"})
    assert len(data["books_profile"]["adjustments"]) == 3
    return data


def write_json(path, data):
    Path(path).write_text(json.dumps(data, default=float), encoding="utf-8")     # amounts under 10 digits


def same_as_books(test, src, extra=()):
    out = cli([src, *extra, "--out", Path(src).parent / "o"])
    ref = subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py"), str(src), *map(str, extra)],
                         capture_output=True)
    test.assertEqual((out.returncode, out.stdout, out.stderr), (ref.returncode, ref.stdout, ref.stderr))
    test.assertFalse((Path(src).parent / "o").exists())
    return out


class Addendum(unittest.TestCase):
    def test_vf_rows(self):                                  # A1: adjusted family row, drawings credit
        r = books_partners.run(vf())[1]
        md = books_partners.markdown(r)
        want = re.search(r"```text\n(.*?)```", ADD, re.S).group(1).splitlines()
        self.assertEqual(len(want), 5)
        for line in want:
            self.assertIn("\n" + line + "\n", md)
        acc = {(a["partner"], a["period"]): a for a in r["current_accounts"]}
        self.assertEqual(acc[("P2", "2023")]["family_support_rows"], ["K95-055"])
        self.assertEqual(Fraction(acc[("P1", "2023")]["drawings"]["exact"]), 6800)

    def test_vf2_two_family_rows(self):                    # addendum 2, A4
        add2 = ADDENDUM2.read_text(encoding="utf-8")
        md = books_partners.markdown(books_partners.run(vf(add2))[1])
        want = re.search(r"```text\n(.*?)```", add2, re.S).group(1).splitlines()
        self.assertEqual(len(want), 3)
        for line in want:
            self.assertIn("\n" + line + "\n", md)

    def test_vs_lowest_terms(self):                          # A2: shares supplied as 2/4
        data = load(K95)
        for p in data["books_profile"]["partners"][:2]:
            p["share"] = "2/4"
        r = books_partners.run(data)[1]
        self.assertEqual(books_partners.markdown(r), BLOCKS[0])
        self.assertEqual([e["share"] for p in r["periods"][:4] for e in p["in_force"]], ["1/2"] * 8)

    def test_profile_file(self):                             # A3
        data = load(K95)
        with tempfile.TemporaryDirectory() as tmp:
            prof = Path(tmp) / "K95.local.md"
            prof.write_text("# K95 (synthetic)\n\n## Books profile\n\n```json\n"
                            + json.dumps(data.pop("books_profile"), default=float, indent=1) + "\n```\n",
                            encoding="utf-8")
            src = Path(tmp) / "rows.json"
            write_json(src, data)
            out = cli([src, "--profile", prof, "--out", Path(tmp) / "o"])
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual((Path(tmp) / "o" / "partners-report.md").read_text(encoding="utf-8"), BLOCKS[0])

    def test_profile_stops_pass_through(self):               # A3
        with tempfile.TemporaryDirectory() as tmp:
            data = load(K95)
            data["books_profile"]["rate"] = "1%"
            write_json(Path(tmp) / "unknown.json", data)
            self.assertIn(b"Stop: B1", same_as_books(self, Path(tmp) / "unknown.json").stdout)
        with tempfile.TemporaryDirectory() as tmp:
            data = load(K95)
            del data["books_profile"]
            write_json(Path(tmp) / "none.json", data)
            self.assertEqual(same_as_books(self, Path(tmp) / "none.json").returncode, 3)
        e2 = ERRATUM2.read_text(encoding="utf-8")            # b4-expected-erratum-2.md E2 overrides A3 here
        self.assertIn("| E2a | K95, entity `company` | 3 | Stop: B1, books_profile.partners |", e2)
        with tempfile.TemporaryDirectory() as tmp:
            data = load(K95)
            data["books_profile"]["entity"]["value"] = "company"
            write_json(Path(tmp) / "company.json", data)
            out = same_as_books(self, Path(tmp) / "company.json")
            self.assertEqual(out.returncode, 3)
            self.assertIn(b"Stop: B1\nReason:", out.stdout)
            self.assertIn(b"Row or input: books_profile.partners\n", out.stdout)
        b7 = next(p for p in (HERE / "individual-expected.md", HERE / "hand" / "individual-expected.md") if p.is_file())
        msg = re.search(r"stderr `(input error: books_profile\.accounts\[1\]\.ledger[^`]+)`",  # B7: section 26
                        b7.read_text(encoding="utf-8")).group(1)
        with tempfile.TemporaryDirectory() as tmp:
            data = load(K95)
            data["books_profile"]["accounts"][0]["ledger"] = "1500"
            write_json(Path(tmp) / "company.json", data)
            out = same_as_books(self, Path(tmp) / "company.json")
            self.assertEqual(out.returncode, 1)
            self.assertEqual(out.stderr.decode().strip(), msg)


A3T = ADDENDUM3.read_text(encoding="utf-8")
CP = {**ENV, "PYTHONIOENCODING": "cp1252"}                   # addendum 3: every case on a cp1252 console


def a3(pattern):
    return re.search(pattern, A3T, re.M).group(1)


def books_cp(args):
    return subprocess.run([sys.executable, "-B", str(SCRIPTS / "books.py")] + [str(a) for a in args],
                          capture_output=True, env=CP)


def want_stdout(out, summary):
    return "".join(line + "\n" for line in (books.STATUS_LINE, f"Wrote {Path(out) / 'partners-report.md'}",
                                            f"Wrote {Path(out) / 'partners-report.json'}", summary)).encode("utf-8")


class Encoding(unittest.TestCase):
    """b4-expected-addendum-3.md A5 to A7: stdout UTF-8 and LF, as books.py."""

    def success(self, data, out, summary):
        src = Path(out).parent / "in.json"
        while not src.parent.exists():                       # case f: the --out parents do not exist
            src = src.parent.parent / "in.json"
        src.write_text(json.dumps(data, default=float, ensure_ascii=False), encoding="utf-8")
        got = subprocess.run([sys.executable, "-B", str(TARGET / "books_partners.py"), str(src), "--out", str(out)],
                             capture_output=True, env=CP)
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertEqual(got.stdout, want_stdout(out, summary))
        js = (Path(out) / "partners-report.json").read_bytes()
        r = books_partners.run(load(src))[1]
        self.assertEqual(js, (json.dumps(r, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))   # A7
        self.assertTrue(js.startswith(b'{\n "status_line": "'))
        self.assertIn(b'\n "client_code": "K95",\n', js)
        self.assertTrue(js.endswith(b"}\n") and not js.endswith(b"\n\n"))
        return (Path(out) / "partners-report.md").read_text(encoding="utf-8"), js.decode("utf-8")

    def test_a_partner_code(self):
        code = a3(r"^\| a \| K95 with partner code P2 renamed `([^`]+)`")
        self.assertEqual(code, "Ọ2")
        ids = re.findall(r"K95-\d+", a3(r"^\| a \|(.*?)\| 0 \|"))
        data = load(K95)
        self.assertEqual(ids, [r["id"] for r in data["rows"] if r["counterparty"] == "P2"])
        for p in data["books_profile"]["partners"]:
            p["code"] = code if p["code"] == "P2" else p["code"]
        fam = [c for c in data["books_profile"]["counterparties"] if c["code"] == "FAM2"][0]
        self.assertEqual(fam["drawings_partner"], "P2")
        fam["drawings_partner"] = code
        for r in data["rows"]:
            r["counterparty"] = code if r["id"] in ids else r["counterparty"]
        with tempfile.TemporaryDirectory() as tmp:
            md, js = self.success(data, Path(tmp) / "o", a3(r"^- a: `([^`]+)`"))
        self.assertEqual(md, BLOCKS[0].replace("P2", code))
        self.assertIn('"partner": "Ọ2"', js)
        self.assertNotIn("\\u1ecc", js)

    def test_b_out_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            md, _ = self.success(load(K95), Path(tmp) / "Ọ-out", a3(r"^- b, e, f: `([^`]+)`"))
        self.assertEqual(md, BLOCKS[0])

    def stop_case(self, category):
        data = load(K95)
        row = [r for r in data["rows"] if r["id"] == "K95-008"][0]
        self.assertEqual(row["category"], "rent")
        row["category"] = category
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.json"
            src.write_text(json.dumps(data, default=float, ensure_ascii=False), encoding="utf-8")
            got = subprocess.run([sys.executable, "-B", str(TARGET / "books_partners.py"), str(src), "--out",
                                  str(Path(tmp) / "o")], capture_output=True, env=CP)
            ref = books_cp([src])
            self.assertEqual((got.returncode, ref.returncode), (3, 3), got.stderr)
            self.assertEqual(got.stdout, ref.stdout)
            self.assertEqual(got.stderr, b"")
            self.assertFalse((Path(tmp) / "o").exists())
        self.assertIn(b"Row or input: K95-008\n", got.stdout)
        self.assertIn(f"Detail: category '{category}' has no account\n".encode("utf-8"), got.stdout)
        return got.stdout

    def test_c_naira_stop(self):
        out = self.stop_case(a3(r"^\| c \| K95 with row K95-008's category `rent` changed to `([^`]+)`"))
        self.assertIn(b"\xe2\x82\xa6'", out)

    def test_d_accent_stop(self):
        out = self.stop_case(a3(r"^\| d \| K95 with row K95-008's category changed to `([^`]+)`"))
        self.assertIn(b"r\xc3\xa9nt", out)

    def test_e_supplied_by(self):
        who = a3(r"^\| e \| K95 with `partners\[0\]\.supplied_by` changed to `([^`]+)`")
        data = load(K95)
        data["books_profile"]["partners"][0]["supplied_by"] = who
        with tempfile.TemporaryDirectory() as tmp:
            md, js = self.success(data, Path(tmp) / "o", a3(r"^- b, e, f: `([^`]+)`"))
        line = a3(r"the agreement table's first row is `([^`]+)`")
        self.assertIn("\n" + line + "\n", md)
        self.assertEqual(md.replace(line, line.replace(who, "synthetic")), BLOCKS[0])
        self.assertIn("\n" + a3(r"the file holds the line `([^`]+)`") + "\n", js)
        self.assertIn(b"owner \xe1\xbb\x8c1", js.encode("utf-8"))
        self.assertEqual(json.loads(js)["agreement"][0]["supplied_by"], who)

    def test_f_nested_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "n1" / "n2" / "out"
            md, _ = self.success(load(K95), out, a3(r"^- b, e, f: `([^`]+)`"))
        self.assertEqual(md, BLOCKS[0])

    def test_g_h_input_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(a3(r"^\| g \| an input file whose whole text is `([^`]+)`"), encoding="utf-8")
            for src in (bad, Path(tmp) / "missing.json"):
                got = subprocess.run([sys.executable, "-B", str(TARGET / "books_partners.py"), str(src), "--out",
                                      str(Path(tmp) / "o")], capture_output=True, env=CP)
                ref = books_cp([src])
                self.assertEqual((got.returncode, got.stdout), (1, b""), src)
                self.assertEqual(got.stderr, ref.stderr, src)
                self.assertTrue(got.stderr.startswith(b"input error: "), got.stderr)
                self.assertFalse((Path(tmp) / "o").exists())

    def test_i_help(self):
        got = subprocess.run([sys.executable, "-B", str(TARGET / "books_partners.py"), "--help"],
                             capture_output=True, env=CP)
        self.assertEqual((got.returncode, got.stderr), (0, b""))
        self.assertTrue(got.stdout.startswith(b"usage: books_partners.py"))


if __name__ == "__main__":
    unittest.main()
