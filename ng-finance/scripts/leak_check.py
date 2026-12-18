"""Leak check: the control that decides whether an extract may leave the machine.

Runs on the exact file that would be sent. Any hit, any malformed field and
any error fails closed: non-zero exit and every file in the send folder is
deleted. On a pass it prints the file's SHA-256; the sender must send only a
file with that hash.

    python leak_check.py --file <work>/<run-id>/extract.csv --register <client>.local.md
                         --run-id <run-id> --log <run dir>/leak-check.json

Spec: docs/pseudonymisation-spec.md section 4. Checks, all allowed 0 hits:
  nuban   any run of exactly 10 digits
  bvn     any run of exactly 11 digits
  long    any run of 12 or more digits
  phone   (+234 | 234 | 0) then [789][01] and 8 digits
  email   something@something.something
  name    every register name, variant and name token of 4+ letters
Digits are joined across spaces, dots, hyphens, slashes, brackets and
underscores before counting, so "080 3999-0000" is one 11-digit run. Names
match in any case, with any spacing or punctuation between their words, and
a name whose letters are split by spaces or punctuation inside the narration
("ZOR BA", "Z.O.R.B.A QUILL FEATHER") is caught by a squashed-letter search
for full names and for single tokens of 6+ letters.

Only row ID, column and check name go into the report; never the text.
Exit codes: 0 pass, 2 hits or malformed fields, 3 error (bad input/arguments).
"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path

EXTRACT_COLUMNS = ["row_id", "date", "debit", "credit", "channel", "counterparty", "narration"]
TEXT_COLUMNS = ["channel", "counterparty", "narration"]

# Separators allowed between digits of one number. Shared with pseudonymise.py
# so both sides read numbers the same way.
DIGIT_SEP = r"[ \t.\-/()_]"
_JOIN = re.compile(rf"(?<=\d){DIGIT_SEP}+(?=\d)")
_RUN = re.compile(r"\d+")
_PHONE = re.compile(r"(?:\+?234|(?<!\d)0)[789][01]\d{8}(?!\d)")
EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
_AMOUNT = re.compile(r"^\d+(\.\d{1,2})?$")
_RUN_ID = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")
SQUASH_TOKEN_MIN = 6
NAME_TOKEN_MIN = 4


def join_digits(text):
    """Remove separators between digits: '080 3999-0000' -> '08039990000'."""
    return _JOIN.sub("", text)


def digit_hits(text):
    """Checks hit by numbers in text: subset of {nuban, bvn, long, phone}."""
    joined = join_digits(text)
    hits = set()
    for m in _RUN.finditer(joined):
        n = len(m.group())
        if n == 10:
            hits.add("nuban")
        elif n == 11:
            hits.add("bvn")
        elif n >= 12:
            hits.add("long")
    if _PHONE.search(joined):
        hits.add("phone")
    return hits


def _letters(s):
    return re.sub(r"[^A-Z]", "", s.upper())


def name_patterns(names):
    """names: list of entities, each a list of variants (strings).
    Returns (compiled word patterns, squashed strings)."""
    variants, tokens = set(), set()
    for entity in names:
        for v in entity:
            words = re.findall(r"[A-Za-z]+", v)
            if not words:
                continue
            variants.add(tuple(w.upper() for w in words))
            tokens.update(w.upper() for w in words if len(w) >= NAME_TOKEN_MIN)
    pats = []
    for words in sorted(variants | {(t,) for t in tokens}, key=lambda w: -sum(map(len, w))):
        pats.append(re.compile(r"(?<![A-Za-z])" + r"[\W_]+".join(map(re.escape, words)) + r"(?![A-Za-z])", re.I))
    squashed = {"".join(w) for w in variants if len(w) > 1 or len(w[0]) >= SQUASH_TOKEN_MIN}
    squashed |= {t for t in tokens if len(t) >= SQUASH_TOKEN_MIN}
    return pats, squashed


def name_hit(text, pats, squashed):
    if any(p.search(text) for p in pats):
        return True
    letters = _letters(text)
    return any(s in letters for s in squashed)


def load_names(register_path):
    """Entities from the register's json block: "names": [[variant, ...], ...]."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from client_register import load_register
    names = load_register(register_path).get("names")
    if not names or not all(isinstance(e, list) and e for e in names):
        raise ValueError("register has no 'names' list of variant lists")
    return names


def scan_text(raw, run_id, names):
    """Scan extract bytes. Returns a report dict (no row text in it)."""
    pats, squashed = name_patterns(names)
    hits, malformed = [], []
    text = raw.decode("utf-8")  # strict: undecodable bytes raise
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows or rows[0] != EXTRACT_COLUMNS:
        raise ValueError("header is not exactly " + ",".join(EXTRACT_COLUMNS))
    seen = set()
    row_re = re.compile(rf"^{re.escape(run_id)}-\d{{1,6}}$")
    for n, r in enumerate(rows[1:], start=2):
        if len(r) != len(EXTRACT_COLUMNS):
            malformed.append({"line": n, "column": "*", "check": "field_count"})
            continue
        rec = dict(zip(EXTRACT_COLUMNS, r))
        rid = rec["row_id"]
        if not row_re.match(rid) or rid in seen:
            malformed.append({"line": n, "column": "row_id", "check": "row_id_format_or_duplicate"})
            rid = f"line-{n}"
        seen.add(rid)
        try:
            datetime.strptime(rec["date"], "%Y-%m-%d")
        except ValueError:
            malformed.append({"row_id": rid, "column": "date", "check": "date_format"})
        for col in ("debit", "credit"):
            if not _AMOUNT.match(rec[col]):
                malformed.append({"row_id": rid, "column": col, "check": "amount_format"})
        for col in TEXT_COLUMNS:
            v = rec[col]
            for chk in sorted(digit_hits(v)):
                hits.append({"row_id": rid, "column": col, "check": chk})
            if EMAIL.search(v):
                hits.append({"row_id": rid, "column": col, "check": "email"})
            if name_hit(v, pats, squashed):
                hits.append({"row_id": rid, "column": col, "check": "name"})
    counts = {}
    for h in hits + malformed:
        counts[h["check"]] = counts.get(h["check"], 0) + 1
    return {
        "passed": not hits and not malformed,
        "rows": len(rows) - 1,
        "hit_count": len(hits),
        "malformed_count": len(malformed),
        "counts_by_check": counts,
        "hits": hits,
        "malformed": malformed,
    }


def clear_send_folder(path):
    """Fail closed: delete every file in the folder holding the extract."""
    folder = Path(path).resolve().parent
    removed = 0
    for f in folder.iterdir():
        if f.is_file():
            f.unlink()
            removed += 1
    return removed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--register", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--log", required=True)
    a = ap.parse_args(argv)
    report = {"check": "leak_check", "run_id": a.run_id, "file": Path(a.file).name,
              "time": datetime.now().isoformat(timespec="seconds")}
    code = 3
    try:
        if not _RUN_ID.match(a.run_id):
            raise ValueError("run id must be letters, digits and single hyphens")
        raw = Path(a.file).read_bytes()
        report["sha256"] = hashlib.sha256(raw).hexdigest()
        report.update(scan_text(raw, a.run_id, load_names(a.register)))
        code = 0 if report["passed"] else 2
    except Exception as e:  # any error fails closed
        report.update({"passed": False, "error": f"{type(e).__name__}: {e}"})
    if code != 0:
        try:
            report["send_folder_files_deleted"] = clear_send_folder(a.file)
        except Exception as e:
            report["send_folder_delete_error"] = f"{type(e).__name__}"
            code = 3
    Path(a.log).parent.mkdir(parents=True, exist_ok=True)
    Path(a.log).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"leak check: {'PASS' if code == 0 else 'FAIL'} rows={report.get('rows')} "
          f"hits={report.get('hit_count')} malformed={report.get('malformed_count')} "
          f"counts={report.get('counts_by_check')} sha256={report.get('sha256')}")
    if "error" in report:
        print("error:", report["error"])
    return code


if __name__ == "__main__":
    sys.exit(main())
