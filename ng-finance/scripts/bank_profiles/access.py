"""Access Bank statement (PDF, pdfplumber tables).

Format notes: pdfplumber finds two tables per page; the first is the whole
page collapsed into one cell, the last is the real table (Posted Date | Value
Date | Description | Debit | Credit | Balance), header repeated per page.
On some pages pdfplumber adds one or two empty leading columns, so the column
offset is found per table from the "Posted Date" cell (a fixed position once
dropped rows silently). Empty amounts print as "-". The first row is an
"Opening Balance" line with zero amounts.
Reversals print as a negative debit; they are turned into a positive credit
(and a negative credit into a positive debit) so every bank shares one sign
convention.
"""
import re

import pdfplumber
import pandas as pd

BANK = "access"
FILE_GLOB = "*.pdf"
REFERENCE_IS_UNIQUE = False  # no reference column
EXTRACT_COLUMNS = {"date": "trans_date", "debit": "debit", "credit": "credit", "channel": None, "counterparty": None, "narration": "remarks"}  # see moniepoint.py
KEEP_TOKENS = ["NIP", "POS", "ATM", "USSD", "TRANSFER", "TRF", "VAT", "SMS"]
FIRST_HEADER_CELL = "Posted Date"


def _amt(s):
    s = "" if s is None else str(s).replace(",", "").strip()
    try:
        return float(s) if s not in ("", "-") else 0.0
    except ValueError:
        return 0.0


def parse_file(path):
    rows = []
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[0].extract_text() or ""
        for page in pdf.pages:
            tables = page.extract_tables()
            if not tables:
                continue
            t = tables[-1]
            offset = next((i for i, c in enumerate(t[0] or []) if c and FIRST_HEADER_CELL in str(c)), 0) if t else 0
            for r in t:
                posted, value, desc, debit, credit, balance = (list(r)[offset:] + [None] * 6)[:6]
                if posted in (None, "") or FIRST_HEADER_CELL in str(posted):
                    continue
                d, c = _amt(debit), _amt(credit)
                if d < 0:
                    c, d = c - d, 0.0
                if c < 0:
                    d, c = d - c, 0.0
                rows.append({
                    "trans_date": posted, "value_date": value, "reference": "",
                    "debit": d, "credit": c, "balance": _amt(balance),
                    "branch": "", "remarks": (desc or "").replace("\n", " ").strip(),
                })

    def grab(label, pat):
        m = re.search(label + r":\s*" + pat, text)
        return m.group(1) if m else None

    header = {
        "account_no": grab("Account Number", r"(\d+)") or "",
        "currency": grab("Currency", r"(\w+)") or "",
        "opening_balance": _amt(grab("Opening Balance", r"([\d,.-]+)")) if grab("Opening Balance", r"([\d,.-]+)") else None,
        "closing_balance": _amt(grab("Closing Balance", r"([\d,.-]+)")) if grab("Closing Balance", r"([\d,.-]+)") else None,
        "source_file": str(path).replace("\\", "/").split("/")[-1],
    }
    df = pd.DataFrame(rows)
    if not df.empty:
        df["trans_date"] = pd.to_datetime(df["trans_date"], format="%d-%b-%y", errors="coerce")
        df["value_date"] = pd.to_datetime(df["value_date"], format="%d-%b-%y", errors="coerce")
        df["bank"] = BANK
        df["account_no"] = header["account_no"]
        df["currency"] = header["currency"]
    return header, df
