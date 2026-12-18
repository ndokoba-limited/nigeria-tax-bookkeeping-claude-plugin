"""Read the tax reference tables in references/tax into Row records.

A table starts at a line beginning '| ID |'; each following row is keyed by
the header names of its own table. Amounts come from naira()/naira_all(),
wording is checked with require_wording(); never edit the reference files.
"""
import hashlib
import re
from pathlib import Path

FILES = ("old-law-2023-2025.md", "nta-2025.md", "ntaa-2025.md")
OLD_LAW = "old-law-2023-2025.md"
_AMOUNT = re.compile(r"₦\d{1,3}(?:,\d{3})*")


class RefRowError(Exception):
    pass


class Row:
    def __init__(self, id, file, cells, assumption=None):
        self.id = id
        self.file = file
        self.cells = cells
        self.assumption = assumption

    @property
    def figure(self):
        return self.cells.get("Figure", "")

    @property
    def status(self):
        return self.cells.get("Status", "")

    @property
    def text(self):
        parts = [self.cells.get("Area", ""), self.cells.get("Rule", ""), self.figure]
        return " ".join(p for p in parts if p)


def _cells(line):
    parts = [p.strip() for p in line.split("|")]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def _copy(row, assumption):
    return Row(row.id, row.file, dict(row.cells), assumption)


def load(ref_dir):
    rows = {}
    for name in FILES:
        headers = None
        for line in (Path(ref_dir) / name).read_text(encoding="utf-8").splitlines():
            if line.startswith("| ID |"):
                headers = _cells(line)
                continue
            if not line.startswith("|"):
                headers = None  # table ended; a later non-ID table must not reuse these headers
                continue
            if headers is None or not line.startswith("| "):
                continue
            cells = _cells(line)
            if not cells or not cells[0] or cells[0] == "ID":
                continue
            if not cells[0].strip("-"):
                continue
            row_id = cells[0]
            if row_id in rows:
                raise RefRowError(f"{row_id}: duplicate ID in {name} and {rows[row_id].file}")
            values = {}
            for i, header in enumerate(headers):
                values[header] = cells[i] if i < len(cells) else ""
            rows[row_id] = Row(row_id, name, values)
    return rows


def get(rows, row_id, ya, assume=None):
    assume = assume or {}
    if row_id not in rows:
        raise RefRowError(f"{row_id}: no such row in the reference tables")
    row = rows[row_id]
    label = None
    if row.status != "VERIFIED":
        if row_id not in assume:
            raise RefRowError(f"{row_id}: status is {row.status}, not VERIFIED, and no assumption given")
        label = assume[row_id]
    if row.file == OLD_LAW:
        column = f"YA {ya}"
        if column not in row.cells:
            raise RefRowError(f"{row_id}: {row.file} has no {column} column")
        if row.cells[column] != "Y":
            if row_id not in assume:
                raise RefRowError(f"{row_id}: {column} is {row.cells[column]!r}, not Y, and no assumption given")
            label = assume[row_id]
    elif ya != 2026:
        raise RefRowError(f"{row_id}: applies to YA 2026 only ({row.file}), not YA {ya}")
    return _copy(row, label)


def naira(text):
    amounts = _AMOUNT.findall(text)
    if len(amounts) != 1:
        raise RefRowError(f"expected exactly one ₦ amount in {text!r}, found {len(amounts)}")
    return int(amounts[0].replace("₦", "").replace(",", ""))


def naira_all(text):
    return [int(m.replace("₦", "").replace(",", "")) for m in _AMOUNT.findall(text)]


def file_sha256(ref_dir):
    return {
        name: hashlib.sha256((Path(ref_dir) / name).read_bytes()).hexdigest()
        for name in FILES
    }


def require_wording(row, *phrases):
    text = row.text.lower()
    for phrase in phrases:
        if phrase.lower() not in text:
            raise RefRowError(f"wording changed in {row.id}: expected '{phrase}'")
