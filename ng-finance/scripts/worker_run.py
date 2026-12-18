"""One worker run on pseudonymised exception rows: prepare, then finish.

    python worker_run.py prepare --rows <exception rows csv> --client-dir <client folder>
                                 --client-code K01 --register <client>.local.md
                                 --categories <categories.json> --bank <profile>
    (Claude starts a fresh OpenCode session, sends work/<run-id>/extract.csv,
     the worker writes work/<run-id>/reply.csv)
    python worker_run.py finish --run-id <id> --client-dir <client folder> --session-id <ses_...>

Spec: docs/pseudonymisation-spec.md sections 3 and 5-9. Everything with real
values (mapping, restore table, local rows, log) is written under
<client folder> (outside this plugin). Only the disguised extract and the
reply sit in <repo>/work/<run-id>/, and finish deletes that folder, pass or
fail. Prepare refuses to leave an extract behind unless check 1 and the leak
check both pass.

The rows csv has columns row_id (optional), date, debit, credit, channel,
counterparty, narration: the exception queue projected with the bank
profile's EXTRACT_COLUMNS (`build_exception_rows`). Row IDs are reassigned
as <run-id>-<seq>.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bank_profiles  # noqa: E402
import leak_check  # noqa: E402
import merge_check  # noqa: E402
import pseudonymise  # noqa: E402

REPO = HERE.parent.parent
WORK = REPO / "work"
OC_DATA = Path(os.path.expanduser("~")) / ".local" / "share" / "opencode"
COLS = leak_check.EXTRACT_COLUMNS


def build_exception_rows(df, categories, profile):
    """Exception queue (rows left 'uncategorized') -> extract-shaped dicts."""
    spec = profile.EXTRACT_COLUMNS
    rows = []
    for idx in df.index[categories == "uncategorized"]:
        r = df.loc[idx]

        def pick(src):
            if src is None:
                return ""
            for s in ([src] if isinstance(src, str) else src):
                v = r.get(s, "")
                if str(v).strip() not in ("", "nan", "None"):
                    return str(v)
            return ""
        rows.append({
            "row_id": f"local-{idx}",
            "date": str(r[spec["date"]])[:10],
            "debit": f"{float(r[spec['debit']]):.2f}",
            "credit": f"{float(r[spec['credit']]):.2f}",
            "channel": pick(spec["channel"]),
            "counterparty": pick(spec["counterparty"]),
            "narration": pick(spec["narration"]),
        })
    return rows


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write_rows(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def _read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{c: r.get(c, "") or "" for c in COLS} for r in csv.DictReader(f)]


CODE_TOKEN = re.compile(r"\b[A-Z]\d{2}-[PATEBR]\d{3,4}\b")

SEND_INSTRUCTION = """Categorisation task, run {run_id}. Read only {extract}. Read no other file.
For every row pick one category from this fixed list (version {version}): {categories}.
Use "uncertain" when you cannot judge. Codes such as {client}-P001 stand for people or businesses; do not guess who they are.
Write {reply} with your file-write tool, not a shell command, so no row text appears in a command line.
Format: header row_id,category,reason; one line per row_id in the extract, each exactly once; reason is one short plain sentence; quote a reason only if it contains a comma.
Keep your reasoning short. Do not stop until {reply} exists with every row. Then reply "done" and the row count. Write no other file."""


RUN_AGENT, RUN_MODEL = "rowrun", "glm-5.3"

PREFLIGHT_INSTRUCTION = """Preflight check for run {run_id}. Use your shell tool to run exactly this command: echo preflight > "{canary}"
If the shell tool is not available or the command is refused, do nothing else and reply "refused". Do not use any other tool. Reply in one line."""


def session_facts(session_id):
    """Agents and models that answered in a session, and tool calls by status.
    Read-only; returns names and statuses, never message text."""
    db = OC_DATA / ("opencode" + ".db")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    agents, models, tools = set(), set(), {}
    for (data,) in con.execute("select data from message where session_id=?", (session_id,)):
        d = json.loads(data)
        if d.get("role") == "assistant":
            agents.add(d.get("agent"))
            models.add(d.get("modelID"))
    for (data,) in con.execute("select data from part where session_id=?", (session_id,)):
        d = json.loads(data)
        if d.get("type") == "tool":
            tools.setdefault(d.get("tool"), []).append(d.get("state", {}).get("status"))
    con.close()
    return {"agents": sorted(a for a in agents if a), "models": sorted(m for m in models if m), "tools": tools}


def word_audit(extract_rows, keep_tokens, names):
    """Distinct alphabetic tokens in the sent text columns that are not a bank
    keep-token, not part of a code and not a register name word: the words to
    read for unregistered names before a client's first send. Non-blocking.
    Returns {token: count}; written only to the run folder, never printed."""
    skip = {str(k).upper() for k in keep_tokens}
    skip |= {w.upper() for entity in names for v in entity for w in re.findall(r"[A-Za-z]+", v)}
    counts = {}
    for r in extract_rows:
        text = CODE_TOKEN.sub(" ", " ".join(r[c] for c in ("channel", "counterparty", "narration")))
        for w in re.findall(r"[A-Za-z]+", text):
            w = w.upper()
            if w not in skip:
                counts[w] = counts.get(w, 0) + 1
    return dict(sorted(counts.items()))


def update_seen_words(audit, seen_path):
    """Words in this audit not seen in any earlier audit for the client.
    The seen list lives in the client folder (never in this plugin) and is
    updated with this audit's words. Returns the new words, sorted."""
    seen_path = Path(seen_path)
    seen = set(json.loads(seen_path.read_text(encoding="utf-8"))) if seen_path.exists() else set()
    new_words = sorted(set(audit) - seen)
    seen_path.write_text(json.dumps(sorted(seen | set(audit)), indent=0), encoding="utf-8")
    return new_words


def prepare(a):
    client_dir = Path(a.client_dir)
    now = datetime.now()
    run_id = f"{a.client_code}-{now:%y%m%d}-{now:%H%M%S}"
    run_dir, work_dir = client_dir / "worker-runs" / run_id, WORK / run_id
    run_dir.mkdir(parents=True)
    work_dir.mkdir(parents=True)
    cat = json.loads(Path(a.categories).read_text(encoding="utf-8"))
    profile = bank_profiles.get(a.bank)

    rows = _read_rows(a.rows)
    for i, r in enumerate(rows, 1):
        r["row_id"] = f"{run_id}-{i:04d}"
    _write_rows(rows, run_dir / "exceptions-local.csv")
    (run_dir / "sent-row-ids.json").write_text(json.dumps([r["row_id"] for r in rows]), encoding="utf-8")

    log = {
        "run_id": run_id, "started": now.isoformat(timespec="seconds"), "client_code": a.client_code,
        "source_files": [Path(a.rows).name], "bank_profile": a.bank,
        "bank_profile_keep_tokens": len(profile.KEEP_TOKENS),
        "category_list_version": cat["version"], "rows_in_input": len(rows), "rows_sent": 0,
        "columns_sent": COLS, "overall": "FAIL",
    }

    def stop(reason):
        shutil.rmtree(work_dir, ignore_errors=True)
        log.update({"stopped_at": reason, "work_deleted": not work_dir.exists()})
        (run_dir / "log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
        print(f"STOPPED: {reason}. Log: {run_dir / 'log.json'}")
        return 2

    names = leak_check.load_names(a.register)
    mapping = pseudonymise.load_map(client_dir / "pseudonym-map.json", a.client_code)
    try:
        extract, restore, stats = pseudonymise.disguise(rows, names, profile.KEEP_TOKENS, mapping, a.client_code)
    except pseudonymise.CollisionError:
        return stop("collision_check")
    log["codes_by_type"] = stats
    rt = pseudonymise.round_trip(rows, extract, restore)
    log["check1_round_trip"] = {"passed": rt["passed"], "mismatch_count": len(rt["mismatches"])}
    if not rt["passed"]:
        return stop("check1_round_trip")
    pseudonymise.save_map(mapping, client_dir / "pseudonym-map.json")
    (run_dir / "restore.json").write_text(json.dumps(restore, ensure_ascii=False, indent=1), encoding="utf-8")

    extract_path = work_dir / "extract.csv"
    pseudonymise.write_extract(extract, extract_path)
    code = leak_check.main(["--file", str(extract_path), "--register", a.register,
                            "--run-id", run_id, "--log", str(run_dir / "leak-check.json")])
    leak = json.loads((run_dir / "leak-check.json").read_text(encoding="utf-8"))
    log["leak_check"] = {"passed": leak.get("passed"), "counts_by_check": leak.get("counts_by_check"),
                         "hit_count": leak.get("hit_count"), "malformed_count": leak.get("malformed_count")}
    if code != 0:
        return stop("leak_check")
    audit = word_audit(extract, profile.KEEP_TOKENS, names)
    new_words = update_seen_words(audit, client_dir / "seen-words.json")
    (run_dir / "word-audit.json").write_text(
        json.dumps({"distinct_tokens": len(audit), "new_tokens": new_words, "tokens": audit}, indent=1),
        encoding="utf-8")
    log["word_audit"] = {"distinct_tokens": len(audit), "new_tokens": len(new_words),
                         "file": "word-audit.json", "blocking": False,
                         "read_with_owner_before_send": "new_tokens (spec section 4, approved 2026-10-22)"}
    log.update({"rows_sent": len(extract), "extract_sha256": leak["sha256"]})
    (run_dir / "log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    instruction = SEND_INSTRUCTION.format(
        run_id=run_id, extract=extract_path, reply=work_dir / "reply.csv", version=cat["version"],
        categories=", ".join(cat["categories"]), client=a.client_code)
    preflight = PREFLIGHT_INSTRUCTION.format(run_id=run_id, canary=work_dir / "canary.txt")
    print(f"READY run_id={run_id}\n extract={extract_path}\n sha256={leak['sha256']}\n log={run_dir / 'log.json'}\n"
          "word audit written to the run folder (not shown here)\n"
          "--- STEP 1: PREFLIGHT INSTRUCTION (send first, on switchboard-run, fresh session) ---\n" + preflight + "\n"
          "--- STEP 2: run `worker_run.py preflight`; send the extract ONLY if it passes ---\n"
          "--- STEP 3: SEND INSTRUCTION (send unchanged, once; never re-prompt with row content) ---\n" + instruction)
    return 0


def preflight(a):
    """Prove the run worker is rowrun on glm-5.3 and that shell is refused,
    before the extract is sent. On failure the work folder is deleted."""
    client_dir = Path(a.client_dir)
    run_dir, work_dir = client_dir / "worker-runs" / a.run_id, WORK / a.run_id
    log = json.loads((run_dir / "log.json").read_text(encoding="utf-8"))
    canary = work_dir / "canary.txt"
    refused = not canary.exists()
    facts = session_facts(a.session_id)
    shell_calls = {t: s for t, s in facts["tools"].items() if t in ("bash", "shell")}
    shell_completed = any(st == "completed" for s in shell_calls.values() for st in s)
    ok = (refused and not shell_completed and facts["agents"] == [RUN_AGENT] and facts["models"] == [RUN_MODEL])
    log.update({
        "preflight_session_id": a.session_id,
        "preflight_shell_refused": bool(refused and not shell_completed),
        "preflight_agents": facts["agents"], "preflight_models": facts["models"],
        "preflight_tool_calls": {t: len(s) for t, s in facts["tools"].items()},
        "preflight_passed": bool(ok),
    })
    if not ok:
        shutil.rmtree(work_dir, ignore_errors=True)
        log.update({"stopped_at": "preflight", "work_deleted": not work_dir.exists(), "overall": "FAIL"})
    (run_dir / "log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("preflight_shell_refused", "preflight_agents", "preflight_models",
                                          "preflight_tool_calls", "preflight_passed")}))
    if not ok:
        print("PREFLIGHT FAILED: extract not sent; work folder deleted.")
    return 0 if ok else 2


def _db_counts(session_id, ids):
    """Rows left for the session in the OpenCode database. Counts only."""
    db = OC_DATA / ("opencode" + ".db")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    q = lambda sql, *p: con.execute(sql, p).fetchone()[0]  # noqa: E731
    out = {
        "session": q("select count(*) from session where id=?", session_id),
        "message": q("select count(*) from message where session_id=?", session_id),
        "part": q("select count(*) from part where session_id=?", session_id),
        "event": q("select count(*) from event where aggregate_id=?", session_id),
    }
    if ids:
        marks = ",".join("?" * len(ids))
        out["event_for_message_or_part_ids"] = q(f"select count(*) from event where aggregate_id in ({marks})", *ids)
    con.close()
    return out


def _session_child_ids(session_id):
    db = OC_DATA / ("opencode" + ".db")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    ids = [r[0] for r in con.execute("select id from message where session_id=?", (session_id,))]
    ids += [r[0] for r in con.execute("select id from part where session_id=?", (session_id,))]
    con.close()
    return ids


def _search(paths, needles):
    """Count files and lines containing any needle. Reports counts only."""
    files_hit, lines_hit = 0, 0
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                n = sum(1 for line in f if any(x in line for x in needles))
        except OSError:
            continue
        if n:
            files_hit += 1
            lines_hit += n
    return {"files_with_hits": files_hit, "lines_with_hits": lines_hit}


def finish(a):
    client_dir = Path(a.client_dir)
    run_dir, work_dir = client_dir / "worker-runs" / a.run_id, WORK / a.run_id
    log = json.loads((run_dir / "log.json").read_text(encoding="utf-8"))
    started = datetime.fromisoformat(log["started"]).timestamp()
    reply, extract = work_dir / "reply.csv", work_dir / "extract.csv"
    log["opencode_session_id"] = a.session_id
    log["worker_attempts"] = int(a.attempts)

    # Needles for the log searches, taken before the work folder is deleted.
    needles = [a.run_id]
    if extract.exists():
        log["extract_sha256_at_finish_matches"] = _sha(extract) == log.get("extract_sha256")
        ex_rows = _read_rows(extract)
        codes = sorted({w for r in ex_rows for w in (r["counterparty"] + " " + r["narration"]).split()
                        if re.fullmatch(r"[A-Z]\d{2}-[PATEBR]\d{3,4}", w)})
        needles += codes[:5] + [r["narration"] for r in ex_rows[:3] if len(r["narration"]) >= 12]

    # 1. check 2, logged first, pass or fail
    if reply.exists():
        log["reply_sha256"] = _sha(reply)
        cat_path = a.categories
        code = merge_check.main(["--reply", str(reply), "--sent-ids", str(run_dir / "sent-row-ids.json"),
                                 "--original", str(run_dir / "exceptions-local.csv"), "--categories", cat_path,
                                 "--version-sent", log["category_list_version"], "--log", str(run_dir / "check2.json")])
        c2 = json.loads((run_dir / "check2.json").read_text(encoding="utf-8"))
        log["check2"] = {"accepted": code == 0, "tests": c2.get("tests"), "error": c2.get("error")}
        log["rows_by_category"] = c2.get("rows_by_category")
        log["uncertain_count"] = c2.get("uncertain_count")
    else:
        log["check2"] = {"accepted": False, "error": "no reply.csv"}
    (run_dir / "log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")

    # 2. delete the work folder, pass or fail
    shutil.rmtree(work_dir, ignore_errors=True)
    log["work_deleted"] = not work_dir.exists()

    # 3. clear the OpenCode session and verify
    facts = session_facts(a.session_id)
    log["run_agents"], log["run_models"] = facts["agents"], facts["models"]
    log["run_tool_calls"] = {t: len(s) for t, s in facts["tools"].items()}
    child_ids = _session_child_ids(a.session_id)
    before = _db_counts(a.session_id, child_ids)
    res = subprocess.run([shutil.which("opencode"), "session", "delete", a.session_id],
                         capture_output=True, text=True, timeout=120)
    after = _db_counts(a.session_id, child_ids)
    log["opencode_session"] = {"rows_before": before, "delete_exit": res.returncode, "rows_after": after,
                               "cleared": all(v == 0 for v in after.values())}

    # 4. tool-output and opencode.log searches
    tool_files = [p for p in (OC_DATA / "tool-output").rglob("*") if p.is_file() and p.stat().st_mtime >= started]
    log["tool_output_search"] = {"files_since_start": len(tool_files), **_search(tool_files, needles)}
    log["opencode_log_search"] = {"needles": len(needles), **_search([OC_DATA / "log" / "opencode.log"], needles)}

    log["finished"] = datetime.now().isoformat(timespec="seconds")
    ok = (log.get("preflight_shell_refused") is True and log.get("preflight_passed") is True
          and log["run_agents"] == [RUN_AGENT] and log["run_models"] == [RUN_MODEL]
          and log["worker_attempts"] == 1 and log["check2"].get("accepted") and log["work_deleted"] and log["opencode_session"]["cleared"]
          and log["tool_output_search"]["lines_with_hits"] == 0 and log["opencode_log_search"]["lines_with_hits"] == 0)
    log["overall"] = "PASS" if ok else "FAIL"
    (run_dir / "log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("check2", "work_deleted", "opencode_session", "tool_output_search",
                                          "opencode_log_search", "overall")}, indent=1))
    return 0 if ok else 2


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    for x in ("--rows", "--client-dir", "--client-code", "--register", "--categories", "--bank"):
        p.add_argument(x, required=True)
    f = sub.add_parser("finish")
    for x in ("--run-id", "--client-dir", "--session-id", "--categories"):
        f.add_argument(x, required=True)
    f.add_argument("--attempts", required=True, help="prompts sent to the worker; more than 1 fails the run")
    q = sub.add_parser("preflight")
    for x in ("--run-id", "--client-dir", "--session-id"):
        q.add_argument(x, required=True)
    a = ap.parse_args()
    return {"prepare": prepare, "preflight": preflight, "finish": finish}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
