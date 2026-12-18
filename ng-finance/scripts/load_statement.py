"""Load one client's statements for one bank and run the account-level checks.

    python load_statement.py --bank moniepoint --dir <raw folder> [--out <file.json>]

Groups files by the account number inside them (profiles that support it),
merges date-chunked files, runs checks #1-#3, #6, #12 and reversal netting,
and the independent recount (#11) where the profile has one. Prints counts
and pass/fail only; row data stays in memory or in the --out file the caller
names (keep that file in the client's own folder, never in this plugin).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bank_profiles  # noqa: E402
from checks import run_account_level_checks  # noqa: E402


def load_dir(bank, raw_dir):
    """Returns {account_key: {"header", "df", "files"}}."""
    prof = bank_profiles.get(bank)
    files = sorted(Path(raw_dir).glob(prof.FILE_GLOB))
    groups = {}
    for f in files:
        key = prof.account_key(f) if hasattr(prof, "account_key") else f.stem
        groups.setdefault(key, []).append(f)
    out = {}
    for key, paths in groups.items():
        parsed = [prof.parse_file(p) for p in paths]
        if hasattr(prof, "merge_chunks"):
            header, df = prof.merge_chunks(parsed)
        elif len(parsed) == 1:
            header, df = parsed[0]
        else:
            raise ValueError(f"{bank}: several files for one account and no merge_chunks in the profile")
        out[key] = {"header": header, "df": df, "files": paths}
    return out


def recount(bank, paths):
    prof = bank_profiles.get(bank)
    if not hasattr(prof, "recount"):
        return None
    parts = [prof.recount(p) for p in paths]
    return {
        "txn_count": sum(p["txn_count"] for p in parts),
        "debit_sum": round(sum(p["debit_sum"] for p in parts), 2),
        "credit_sum": round(sum(p["credit_sum"] for p in parts), 2),
    }


def check_account(entry, bank):
    h, df = entry["header"], entry["df"]
    prof = bank_profiles.get(bank)
    checks = run_account_level_checks(df, h["opening_balance"], h["closing_balance"],
                                      getattr(prof, "REFERENCE_IS_UNIQUE", False))
    rc = recount(bank, entry["files"])
    if rc is not None:
        checks.append({
            "check": "independent_recount",
            "passed": bool(rc["txn_count"] == len(df)
                           and abs(rc["debit_sum"] - round(df["debit"].sum(), 2)) <= 0.01
                           and abs(rc["credit_sum"] - round(df["credit"].sum(), 2)) <= 0.01),
            **rc,
        })
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, choices=bank_profiles.PROFILES)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    accounts = load_dir(a.bank, a.dir)
    report = {}
    for i, (key, entry) in enumerate(accounts.items(), 1):
        checks = check_account(entry, a.bank)
        label = f"account {i} (...{str(key)[-4:]})"
        print(f"{label}: {len(entry['df'])} rows, {len(entry['files'])} file(s)")
        for c in checks:
            print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['check']}")
        report[key] = {"txn_count": len(entry["df"]), "checks": checks}
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
