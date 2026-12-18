"""GTBank statement (PDF, pdfplumber tables).

Format notes: on page 1 the first table is account information (label/value
rows); the other tables are transactions with the header row ('Trans. Date',
...) repeated on every page. Rows with an empty date at the top of a page are
narration continuations of the previous row. Dates are dd-Mon-yyyy.
"""
import pdfplumber
import pandas as pd

BANK = "gtb"
FILE_GLOB = "*.pdf"
REFERENCE_IS_UNIQUE = False  # reference column holds shared channel codes
EXTRACT_COLUMNS = {"date": "trans_date", "debit": "debit", "credit": "credit", "channel": None, "counterparty": None, "narration": "remarks"}  # see moniepoint.py
KEEP_TOKENS = ["NIP", "POS", "ATM", "USSD", "TRANSFER", "TRF", "VAT", "SMS"]


def _amt(s):
    s = "" if s is None else str(s).replace(",", "").strip()
    try:
        return float(s) if s else 0.0
    except ValueError:
        return 0.0


def parse_file(path):
    info, rows = {}, []
    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            tables = page.extract_tables()
            if not tables:
                continue
            if page_num == 0:
                for r in tables[0]:
                    if len(r) >= 2 and r[0]:
                        info[r[0].strip()] = (r[1] or "").strip()
                tables = tables[1:]
            for t in tables:
                for r in t:
                    trans_date, value_date, ref, debit, credit, balance, branch, remarks = (list(r) + [None] * 8)[:8]
                    if trans_date == "Trans. Date":
                        continue
                    if trans_date in (None, ""):
                        if rows and remarks:
                            rows[-1]["remarks"] = (rows[-1]["remarks"] + " " + remarks.replace("\n", " ")).strip()
                        continue
                    rows.append({
                        "trans_date": trans_date,
                        "value_date": value_date,
                        "reference": (ref or "").lstrip("'").replace("\n", ""),
                        "debit": _amt(debit),
                        "credit": _amt(credit),
                        "balance": _amt(balance),
                        "branch": branch or "",
                        "remarks": (remarks or "").replace("\n", " ").strip(),
                    })
    df = pd.DataFrame(rows)
    header = {
        "account_no": info.get("Account No", ""),
        "currency": info.get("Currency", ""),
        "opening_balance": _amt(info.get("Opening Balance")),
        "closing_balance": _amt(info.get("Closing Balance")),
        "total_debit_stated": _amt(info.get("Total Debit")),
        "total_credit_stated": _amt(info.get("Total Credit")),
        "source_file": str(path).replace("\\", "/").split("/")[-1],
    }
    if not df.empty:
        df["trans_date"] = pd.to_datetime(df["trans_date"], format="%d-%b-%Y", errors="coerce")
        df["value_date"] = pd.to_datetime(df["value_date"], format="%d-%b-%Y", errors="coerce")
        df["bank"] = BANK
        df["account_no"] = header["account_no"]
        df["currency"] = header["currency"]
    return header, df
