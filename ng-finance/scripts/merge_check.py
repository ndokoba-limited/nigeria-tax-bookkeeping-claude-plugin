"""Check 2: accept or reject a worker reply before anything is merged.

    python merge_check.py --reply <work>/<run-id>/reply.csv --sent-ids <run dir>/sent-row-ids.json
                          --original <run dir>/exceptions-local.csv
                          --categories <categories.json> --version-sent <v> --log <run dir>/check2.json

Spec: docs/pseudonymisation-spec.md section 7. Every test runs and is
reported; any failure rejects the whole reply (exit 2, nothing merged):
  columns         header is exactly row_id, category, reason
  each_sent_once  every row ID that was sent appears exactly once
  no_extra_rows   no row ID that was not sent
  categories      every category is in the fixed list
  version         the category list version equals the one sent
  reasons         every reason is one non-empty line of at most 300 characters
  totals          debit and credit of the reply's rows, joined to the local
                  original (duplicates counted), equal those of the rows sent,
                  to the kobo
The worker is never a source of figures: amounts come only from the local
original. The log holds counts and row IDs, never reply text.
Exit codes: 0 accepted, 2 rejected, 3 error.
"""
import argparse
import csv
import io
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

REPLY_COLUMNS = ["row_id", "category", "reason"]


def _kobo(v):
    try:
        return int((Decimal(str(v).strip() or "0") * 100).to_integral_value())
    except InvalidOperation:
        raise ValueError("amount in local original is not a number")


def load_original(path):
    with open(path, newline="", encoding="utf-8") as f:
        return {r["row_id"]: (_kobo(r["debit"]), _kobo(r["credit"])) for r in csv.DictReader(f)}


def check_reply(reply_text, sent_ids, original, categories, version_list, version_sent):
    rows = list(csv.reader(io.StringIO(reply_text, newline="")))
    header = rows[0] if rows else []
    body = rows[1:]
    tests = {"columns": header == REPLY_COLUMNS}
    width_ok = all(len(r) == len(REPLY_COLUMNS) for r in body)
    tests["columns"] = tests["columns"] and width_ok
    ids = [r[0] for r in body if r]
    count = Counter(ids)
    sent = set(sent_ids)
    missing = sorted(sent - set(ids))
    dupes = sorted(i for i, c in count.items() if c > 1)
    extra = sorted(set(ids) - sent)
    tests["each_sent_once"] = not missing and not dupes
    tests["no_extra_rows"] = not extra
    cats = [r[1] for r in body if len(r) > 1]
    unknown = sorted({c for c in cats if c not in categories})
    tests["categories"] = len(cats) == len(body) and not unknown
    tests["version"] = str(version_list) == str(version_sent)
    tests["reasons"] = all(len(r) > 2 and r[2].strip() and "\n" not in r[2] and len(r[2]) <= 300 for r in body)
    sent_d = sum(original[i][0] for i in sent if i in original)
    sent_c = sum(original[i][1] for i in sent if i in original)
    merged = [original[i] for i in ids if i in original]
    m_d, m_c = sum(d for d, _ in merged), sum(c for _, c in merged)
    tests["totals"] = len(merged) == len(ids) and (m_d, m_c) == (sent_d, sent_c) and all(i in original for i in sent)
    by_cat = Counter(cats)
    return {
        "accepted": all(tests.values()),
        "tests": tests,
        "rows_replied": len(body),
        "rows_sent": len(sent),
        "missing_row_ids": missing,
        "duplicate_row_ids": dupes,
        "extra_row_ids": extra,
        "unknown_category_count": len(unknown),
        "totals_kobo": {"sent_debit": sent_d, "sent_credit": sent_c, "merged_debit": m_d, "merged_credit": m_c},
        "rows_by_category": dict(by_cat) if not unknown else {},
        "uncertain_count": by_cat.get("uncertain", 0),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reply", required=True)
    ap.add_argument("--sent-ids", required=True)
    ap.add_argument("--original", required=True)
    ap.add_argument("--categories", required=True)
    ap.add_argument("--version-sent", required=True)
    ap.add_argument("--log", required=True)
    a = ap.parse_args(argv)
    code = 3
    try:
        cat = json.loads(Path(a.categories).read_text(encoding="utf-8"))
        result = check_reply(
            Path(a.reply).read_text(encoding="utf-8"),
            json.loads(Path(a.sent_ids).read_text(encoding="utf-8")),
            load_original(a.original),
            set(cat["categories"]), cat["version"], a.version_sent,
        )
        code = 0 if result["accepted"] else 2
    except Exception as e:
        result = {"accepted": False, "error": f"{type(e).__name__}: {e}"}
    result["check"] = "merge_check"
    Path(a.log).parent.mkdir(parents=True, exist_ok=True)
    Path(a.log).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"check 2: {'ACCEPTED' if code == 0 else 'REJECTED'} {result.get('tests', result.get('error'))}")
    return code


if __name__ == "__main__":
    sys.exit(main())
