"""Moniepoint MFB statement export (.xlsx).

Format notes (confirmed on real exports, no client data kept here):
- openpyxl cannot open these files (invalid alignment value in styles.xml);
  python-calamine reads them cleanly.
- Large accounts arrive as several date-chunked files of the same account.
  Files are grouped by the account number inside each file, ordered by their
  stated date range, and the closing/opening balances must chain.
- Rows 0-6: title and a summary block of label/value pairs, read by label
  text, not cell position. The header row starts with "Date" and contains
  "Account Name".
- Balance After = Balance Before + Settlement Credit - Settlement Debit. The
  Charge column is already inside Settlement Debit, so Settlement Debit and
  Credit are the debit/credit used here (Transaction Amount excludes charges).
- Tied timestamps: a transfer and its fee lines can share one timestamp, so
  row order is rebuilt from the balance chain (`chain_reorder.py`).
- A status other than COMPLETED, or a negative settlement amount, is flagged
  for review, not dropped or re-signed.
- Reversals carry a `_RVSL` reference suffix (`reversal_netting.py`).
"""
import re
from pathlib import Path

import pandas as pd
from python_calamine import CalamineWorkbook

from chain_reorder import reorder_by_balance_chain

BANK = "moniepoint"
FILE_GLOB = "*.xlsx"
REFERENCE_IS_UNIQUE = True  # one Transaction Ref per posting line; fee lines carry their own

# Pseudonymisation (docs/pseudonymisation-spec.md section 3): which standard
# column feeds which extract column. Columns not listed are never sent.
EXTRACT_COLUMNS = {
    "date": "trans_date",
    "debit": "debit",
    "credit": "credit",
    "channel": "transaction_type",
    "counterparty": ["beneficiary", "source"],  # first non-empty; always coded as a name/number
    "narration": "remarks",                     # free text: register names and numbers coded
}
KEEP_TOKENS = ["NIP", "POS", "ATM", "USSD", "TRANSFER", "TRF", "MONIEPOINT", "VAT", "SMS"]

HEADER_LABELS = {
    "Account Name:": "account_name",
    "Account Number:": "account_no",
    "Currency:": "currency",
    "Date:": "date_range",
    "Opening Balance:": "opening_balance",
    "Closing Balance:": "closing_balance",
    "Total Debit:": "total_debit",
    "Total Credit:": "total_credit",
}

COLUMN_LABELS = {
    "Date": "trans_date",
    "Account Name": "account_name",
    "Transaction Type": "transaction_type",
    "Transaction Status": "status",
    "Terminal ID": "terminal_id",
    "RRN": "rrn",
    "Transaction Ref": "reference",
    "Reversal Status": "reversal_status",
    "Transaction Amount (NGN)": "transaction_amount",
    "Settlement Debit (NGN)": "debit",
    "Settlement Credit (NGN)": "credit",
    "Balance Before (NGN)": "balance_before",
    "Balance After (NGN)": "balance",
    "Charge (NGN)": "charge",
    "Beneficiary": "beneficiary",
    "Beneficiary Institution": "beneficiary_institution",
    "Source": "source",
    "Source Institution": "source_institution",
    "Narration": "remarks",
}


def _num(v):
    if v in (None, "", "-"):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").strip()
    try:
        return float(s) if s not in ("", "-") else 0.0
    except ValueError:
        return 0.0


def _rows(path):
    wb = CalamineWorkbook.from_path(str(path))
    return wb.get_sheet_by_name(wb.sheet_names[0]).to_python()


def _header_row(rows, max_scan=15):
    for i, row in enumerate(rows[:max_scan]):
        cells = [str(c).strip() if c is not None else "" for c in (row or [])]
        if cells[:1] == ["Date"] and "Account Name" in cells:
            return i
    raise ValueError("Moniepoint header row not found (expected 'Date' + 'Account Name').")


def _summary(rows, upto):
    out = {}
    for row in rows[:upto]:
        for i, cell in enumerate(row or []):
            label = str(cell).strip() if cell is not None else ""
            if label in HEADER_LABELS:
                out[HEADER_LABELS[label]] = next((c for c in row[i + 1:] if c not in (None, "")), None)
    return out


def _col_index(rows, hdr):
    labels = [str(c).strip() if c is not None else "" for c in rows[hdr]]
    return {COLUMN_LABELS[l]: i for i, l in enumerate(labels) if l in COLUMN_LABELS}


def parse_file(path):
    """One export file. Returns (header, DataFrame) in balance-chain order."""
    rows = _rows(path)
    hdr = _header_row(rows)
    col = _col_index(rows, hdr)
    s = _summary(rows, hdr)
    header = {
        "source_file": Path(path).name,
        "account_no": str(s.get("account_no", "")).strip(),
        "account_name": s.get("account_name", ""),
        "currency": s.get("currency", "NGN"),
        "date_range": s.get("date_range", ""),
        "opening_balance": _num(s.get("opening_balance")),
        "closing_balance": _num(s.get("closing_balance")),
        "total_debit_stated": _num(s.get("total_debit")),
        "total_credit_stated": _num(s.get("total_credit")),
    }
    m = re.match(r"\s*(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})\s*", str(header["date_range"]))
    header["date_range_start"] = pd.to_datetime(m.group(1), format="%d/%m/%Y") if m else pd.NaT
    header["date_range_end"] = pd.to_datetime(m.group(2), format="%d/%m/%Y") if m else pd.NaT

    records, status_flags, sign_flags = [], [], []
    for r in rows[hdr + 1:]:
        if not r or r[col.get("trans_date", 0)] in (None, ""):
            continue

        def get(key, default=None):
            i = col.get(key)
            return r[i] if i is not None and i < len(r) else default

        debit, credit = _num(get("debit")), _num(get("credit"))
        status = (get("status") or "").strip()
        if status and status != "COMPLETED":
            status_flags.append({"status": status})
        if debit < 0 or credit < 0:
            sign_flags.append({"debit": debit, "credit": credit})
        records.append({
            "trans_date": get("trans_date"),
            "value_date": get("trans_date"),
            "reference": get("reference") or "",
            "debit": debit,
            "credit": credit,
            "balance": _num(get("balance")),
            "balance_before": _num(get("balance_before")),
            "branch": "",
            "remarks": (get("remarks") or "").replace("\n", " ").strip(),
            "transaction_type": get("transaction_type") or "",
            "status": status,
            "reversal_status": get("reversal_status") or "",
            "charge": _num(get("charge")),
            "beneficiary": get("beneficiary") or "",
            "beneficiary_institution": get("beneficiary_institution") or "",
            "source": get("source") or "",
            "source_institution": get("source_institution") or "",
        })

    records, ambiguous, broken = reorder_by_balance_chain(records, header["opening_balance"])
    df = pd.DataFrame(records)
    if not df.empty:
        df["trans_date"] = pd.to_datetime(df["trans_date"])
        df["value_date"] = pd.to_datetime(df["value_date"])
        df["bank"] = BANK
        df["account_no"] = header["account_no"]
        df["currency"] = header["currency"]
    header.update({"status_flags": status_flags, "sign_flags": sign_flags,
                   "chain_ambiguous_flags": ambiguous, "chain_broken_flags": broken})
    return header, df


def account_key(path):
    """Account number read from inside the file (used to group chunks)."""
    rows = _rows(path)
    return str(_summary(rows, _header_row(rows)).get("account_no", "")).strip()


def merge_chunks(parsed, tol=0.01):
    """Date-chunked files of one account -> one ledger. Chunk order comes from
    each file's stated date range; balance breaks between chunks are flagged."""
    parsed = sorted(parsed, key=lambda hd: hd[0]["date_range_start"])
    if len({h["account_no"] for h, _ in parsed}) > 1:
        raise ValueError("merge_chunks received files for more than one account.")
    boundary = []
    for (ph, _), (ch, _) in zip(parsed, parsed[1:]):
        d = round(abs(ph["closing_balance"] - ch["opening_balance"]), 2)
        if d > tol:
            boundary.append({"prev_file": ph["source_file"], "cur_file": ch["source_file"], "diff": d})
    # No re-sort by date: each chunk is already in balance-chain order.
    df = pd.concat([d for _, d in parsed], ignore_index=True)
    first, last = parsed[0][0], parsed[-1][0]
    header = {
        "account_no": first["account_no"],
        "account_name": first["account_name"],
        "currency": first["currency"],
        "opening_balance": first["opening_balance"],
        "closing_balance": last["closing_balance"],
        "total_debit_stated": round(sum(h["total_debit_stated"] for h, _ in parsed), 2),
        "total_credit_stated": round(sum(h["total_credit_stated"] for h, _ in parsed), 2),
        "chunk_count": len(parsed),
        "source_files": [h["source_file"] for h, _ in parsed],
        "chunk_boundary_flags": boundary,
    }
    for k in ("status_flags", "sign_flags", "chain_ambiguous_flags", "chain_broken_flags"):
        header[k] = [f for h, _ in parsed for f in h[k]]
    return header, df


def recount(path):
    """Independent recount (#11): raw settlement debit/credit sums straight
    from the sheet, without the parser's cleaning or reordering."""
    rows = _rows(path)
    hdr = _header_row(rows)
    col = _col_index(rows, hdr)
    n, d, c = 0, 0.0, 0.0
    for r in rows[hdr + 1:]:
        if not r or r[0] in (None, ""):
            continue
        n += 1
        dv, cv = r[col["debit"]], r[col["credit"]]
        d += dv if isinstance(dv, (int, float)) else 0.0
        c += cv if isinstance(cv, (int, float)) else 0.0
    return {"txn_count": n, "debit_sum": round(d, 2), "credit_sum": round(c, 2)}
