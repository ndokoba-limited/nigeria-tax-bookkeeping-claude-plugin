"""Pseudonymisation for worker extracts: stable codes and exact restore.

Client rows never leave the machine. This module codes the identifying
parts of exception rows before an extract goes to a worker, and puts the
original text back afterwards. Spec: docs/pseudonymisation-spec.md
sections 2 (codes), 3 (disguising) and 5 (round trip).

Codes
-----
A code is <client code>-<letter><number>, for example K01-P007. The client
code is itself a pseudonym matching CLIENT_CODE_RE (one upper case letter
and two digits). Letters: P name, A account (10 digits), T phone, E email,
B bvn (11 digits that are not a phone), R reference or other long number
(12 or more digits). Reference codes carry four digits (K01-R0412); the
other letters carry three.

Codes are stable per client. load_map and save_map keep one JSON mapping
file of normalised value to code. The same normalised value gets the same
code in every run, new values take the next number, and codes are never
changed or reused.

Matching keys
-------------
normalise(value, kind) builds the key. Names: upper case, punctuation
removed, single spaces. Emails: lower case, stripped. Phones: digits only
in the local 0 form, so "+234 803 999 0000", "2348039990000" and
"08039990000" all give "08039990000". Account, bvn and reference values:
digits only.

Safety check
------------
collision_check(rows) raises CollisionError if any field of any row already
holds text shaped like a code, listing (row_id, column) for each. disguise
calls it first, so no original text can be mistaken for a code later.

disguise(rows, names, keep_tokens, mapping, client_code)
-------------------------------------------------------
rows: list of dicts with string values for row_id, date, debit, credit,
channel, counterparty, narration. names: list of register entities, each a
list of variant strings (the shape leak_check.load_names returns).
keep_tokens: bank words that are kept, never coded. Returns
(extract_rows, restore, stats).

row_id, date, debit, credit and channel pass through unchanged.

counterparty is coded whole when non-empty: an email becomes E; a value of
only digits and separators is classified by its digits (phone T, bvn B,
account A, reference R); anything else is a name (P). A name matching a
register variant takes that entity's code (keyed on the entity's first
variant, so every variant of one person shares one code); any other name
is keyed on its own normalised form.

narration is scanned in this order:
(a) emails, coded E;
(b) register names, longest variant first, case-insensitive, words joined
    by any non-word run (double spaces and punctuation between words still
    match) with letter boundaries on both ends, and every single name
    token of 4 or more letters on its own; a variant whose words are all
    in keep_tokens is skipped; a name match takes its entity's code;
(c) digit spans found with the same digit separators the leak check uses.
    The joined digits match the phone pattern (with +234 or a leading 0)
    then T; else 11 digits B, 10 digits A, 12 or more digits R. Shorter
    spans are left unchanged. Each replaced span is replaced whole.

stats = {letter: {"new": n, "reused": m}} counts the distinct entities
coded in this run, by code letter.

restore = {row_id: {column: [[code, exact original text], ...]}} in order
of appearance, so re-identification gives the original back byte for byte.

reidentify(extract_rows, restore) puts the original text back.
round_trip(original_rows, extract_rows, restore) compares every column
field by field after re-identification and reports mismatches as
[row_id, column].
write_extract(rows, path) writes the extract CSV: utf-8, header exactly
leak_check.EXTRACT_COLUMNS, csv module defaults, newline terminator.

This module holds generic code only: no client names, numbers or rows.
"""
import csv
import json
import re
import sys
from pathlib import Path

try:
    from leak_check import DIGIT_SEP, EMAIL, EXTRACT_COLUMNS, join_digits
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from leak_check import DIGIT_SEP, EMAIL, EXTRACT_COLUMNS, join_digits

CLIENT_CODE_RE = r"^[A-Z]\d{2}$"
CODE_RE = re.compile(r"\b[A-Z]\d{2}-[PATEBR]\d{3,4}\b")
LETTERS = ("P", "A", "T", "E", "B", "R")
NAME_TOKEN_MIN = 4

_PHONE_FULL = re.compile(r"(?:\+?234|0)[789][01]\d{8}")
_DIGIT_SPAN = re.compile(rf"\+?\d(?:{DIGIT_SEP}*\d)*")
_NAME_WORDS = re.compile(r"[A-Za-z]+")
# A counterparty that is only digits, separators, brackets and a plus sign is a number.
_NUMBER_ONLY = re.compile(rf"(?:\+|{DIGIT_SEP}|\d)+")


class CollisionError(Exception):
    """Original text already holds something shaped like a code."""

    def __init__(self, message, collisions=()):
        super().__init__(message)
        self.collisions = list(collisions)


def normalise(value, kind):
    """Matching key for a value of the given kind.

    kinds: name, email, phone, account, bvn, reference.
    """
    if kind == "name":
        kept = "".join(ch for ch in value.upper() if ch.isalnum() or ch.isspace())
        return re.sub(r"\s+", " ", kept).strip()
    if kind == "email":
        return value.strip().lower()
    digits = re.sub(r"\D", "", value)
    if kind == "phone":
        if len(digits) == 13 and digits.startswith("234"):
            return "0" + digits[3:]
        return digits
    if kind in ("account", "bvn", "reference"):
        return digits
    raise ValueError(f"unknown kind {kind!r}")


def load_map(path, client_code):
    """Load the client's mapping file, or start an empty one if it is missing.

    Shape: {"client_code": "...", "counters": {"P": 0, ...},
            "codes": {"P": {normalised_key: code}, ...}}.
    """
    if not re.fullmatch(CLIENT_CODE_RE, client_code):
        raise ValueError(f"client code must match {CLIENT_CODE_RE}, got {client_code!r}")
    p = Path(path)
    if not p.exists():
        return {
            "client_code": client_code,
            "counters": {letter: 0 for letter in LETTERS},
            "codes": {letter: {} for letter in LETTERS},
        }
    mapping = json.loads(p.read_text(encoding="utf-8"))
    if mapping.get("client_code") != client_code:
        raise ValueError(
            f"mapping file is for client {mapping.get('client_code')!r}, not {client_code!r}"
        )
    counters = mapping.setdefault("counters", {})
    codes = mapping.setdefault("codes", {})
    for letter in LETTERS:
        number = counters.setdefault(letter, 0)
        if not isinstance(number, int) or number < 0:
            raise ValueError(f"counter for {letter} is not a whole number")
        table = codes.setdefault(letter, {})
        if not isinstance(table, dict):
            raise ValueError(f"codes for {letter} is not an object")
    return mapping


def save_map(mapping, path):
    """Write the mapping file as JSON."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")


def collision_check(rows):
    """Raise CollisionError if any field already looks like a code."""
    found = []
    for row in rows:
        for column, value in row.items():
            if isinstance(value, str) and CODE_RE.search(value):
                found.append((row.get("row_id", "?"), column))
    if found:
        raise CollisionError(f"code-shaped text already present in {found}", found)


def classify_digits(span):
    """(letter, key) for a digit span, or None when the span is too short.

    The span with separators joined between digits matches the phone
    pattern (with +234 or a leading 0) then T; else 11 digits B,
    10 digits A, 12 or more digits R.
    """
    plus_and_digits = re.sub(r"[^\d+]", "", join_digits(span))
    digits = re.sub(r"\D", "", span)
    if _PHONE_FULL.fullmatch(plus_and_digits):
        return "T", normalise(span, "phone")
    if len(digits) == 11:
        return "B", digits
    if len(digits) == 10:
        return "A", digits
    if len(digits) >= 12:
        return "R", digits
    return None


def _issue(mapping, client_code, letter, key, seen):
    """Reuse the code for a key or issue the next one, never reusing numbers."""
    table = mapping["codes"][letter]
    if key in table:
        code = table[key]
        if key not in seen[letter]["new"]:
            seen[letter]["reused"].add(key)
        return code
    number = mapping["counters"][letter] + 1
    mapping["counters"][letter] = number
    if letter == "R":
        code = f"{client_code}-R{number:04d}"
    else:
        code = f"{client_code}-{letter}{number:03d}"
    table[key] = code
    seen[letter]["new"].add(key)
    return code


def _name_pattern_items(names, keep_tokens):
    """(word length total, single token flag, pattern, entity key) items.

    Longest wording first overall, multi word variants before single
    tokens on ties.
    """
    keep = {str(token).upper() for token in keep_tokens}
    items = []
    for entity in names:
        entity_key = normalise(entity[0], "name")
        seen_words = []
        for variant in entity:
            words = _NAME_WORDS.findall(variant)
            if not words:
                continue
            if all(word.upper() in keep for word in words):
                continue
            pattern = re.compile(
                r"(?<![A-Za-z])"
                + r"[\W_]+".join(re.escape(word) for word in words)
                + r"(?![A-Za-z])",
                re.I,
            )
            items.append((sum(len(word) for word in words), False, pattern, entity_key))
            seen_words.extend(words)
        for word in seen_words:
            if len(word) < NAME_TOKEN_MIN or word.upper() in keep:
                continue
            pattern = re.compile(
                r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", re.I
            )
            items.append((len(word), True, pattern, entity_key))
    items.sort(key=lambda item: (-item[0], item[1]))
    return items


def _spans(text, items, mapping, client_code, seen):
    """Replacement spans in order of appearance: (start, end, code)."""
    taken = []
    spans = []

    def free(start, end):
        return all(end <= a or start >= b for a, b in taken)

    for match in EMAIL.finditer(text):
        start, end = match.span()
        if not free(start, end):
            continue
        taken.append((start, end))
        key = normalise(match.group(), "email")
        spans.append((start, end, _issue(mapping, client_code, "E", key, seen)))
    for _size, _single, pattern, entity_key in items:
        for match in pattern.finditer(text):
            start, end = match.span()
            if not free(start, end):
                continue
            taken.append((start, end))
            spans.append(
                (start, end, _issue(mapping, client_code, "P", entity_key, seen))
            )
    for match in _DIGIT_SPAN.finditer(text):
        start, end = match.span()
        if not free(start, end):
            continue
        found = classify_digits(match.group())
        if found is None:
            continue
        letter, key = found
        taken.append((start, end))
        spans.append((start, end, _issue(mapping, client_code, letter, key, seen)))
    spans.sort(key=lambda span: span[0])
    return spans


def _disguise_counterparty(value, names, mapping, client_code, seen):
    """Code for a counterparty value, or None to leave it unchanged."""
    text = value.strip()
    if EMAIL.fullmatch(text):
        return _issue(mapping, client_code, "E", normalise(text, "email"), seen)
    if re.search(r"\d", text) and _NUMBER_ONLY.fullmatch(text):
        found = classify_digits(text)
        if found is None:
            return None
        letter, key = found
        return _issue(mapping, client_code, letter, key, seen)
    key = normalise(text, "name")
    if key == "":
        return None
    for entity in names:
        for variant in entity:
            if normalise(variant, "name") == key:
                return _issue(
                    mapping, client_code, "P", normalise(entity[0], "name"), seen
                )
    return _issue(mapping, client_code, "P", key, seen)


def disguise(rows, names, keep_tokens, mapping, client_code):
    """Code one batch of rows. Returns (extract_rows, restore, stats)."""
    if not re.fullmatch(CLIENT_CODE_RE, client_code):
        raise ValueError(f"client code must match {CLIENT_CODE_RE}, got {client_code!r}")
    if mapping.get("client_code") != client_code:
        raise ValueError("mapping belongs to a different client code")
    collision_check(rows)
    items = _name_pattern_items(names, keep_tokens)
    seen = {letter: {"new": set(), "reused": set()} for letter in LETTERS}
    extract_rows = []
    restore = {}
    for row in rows:
        out = {key: row[key] for key in EXTRACT_COLUMNS}
        row_restore = {}
        counterparty = row["counterparty"]
        if counterparty != "":
            code = _disguise_counterparty(counterparty, names, mapping, client_code, seen)
            if code is not None:
                out["counterparty"] = code
                row_restore["counterparty"] = [[code, counterparty]]
        spans = _spans(row["narration"], items, mapping, client_code, seen)
        if spans:
            narration = row["narration"]
            parts = []
            entries = []
            pos = 0
            for start, end, code in spans:
                parts.append(narration[pos:start])
                parts.append(code)
                entries.append([code, narration[start:end]])
                pos = end
            parts.append(narration[pos:])
            out["narration"] = "".join(parts)
            row_restore["narration"] = entries
        if row_restore:
            restore[row["row_id"]] = row_restore
        extract_rows.append(out)
    stats = {
        letter: {
            "new": len(seen[letter]["new"]),
            "reused": len(seen[letter]["reused"]),
        }
        for letter in LETTERS
    }
    return extract_rows, restore, stats


def _restore_text(text, entries):
    """Replace each code occurrence, in order, with its original text."""
    parts = []
    pos = 0
    for entry in entries:
        if not isinstance(entry, list) or len(entry) != 2:
            raise ValueError(f"restore entry must be [code, original text], got {entry!r}")
        code, original = entry
        found = text.find(code, pos)
        if found < 0:
            raise ValueError(f"code {code} not found in order in the row text")
        parts.append(text[pos:found])
        parts.append(original)
        pos = found + len(code)
    parts.append(text[pos:])
    return "".join(parts)


def reidentify(extract_rows, restore):
    """Put the original text back, in order of appearance per row and column."""
    out_rows = []
    for row in extract_rows:
        out = dict(row)
        for column, entries in restore.get(row["row_id"], {}).items():
            out[column] = _restore_text(row[column], entries)
        out_rows.append(out)
    return out_rows


def round_trip(original_rows, extract_rows, restore):
    """Compare every column field by field after re-identification.

    Returns {"passed": bool, "mismatches": [[row_id, column], ...]}.
    """
    reidentified = reidentify(extract_rows, restore)
    by_id = {row["row_id"]: row for row in original_rows}
    mismatches = []
    seen = set()
    for row in reidentified:
        rid = row["row_id"]
        seen.add(rid)
        original = by_id.get(rid)
        if original is None:
            mismatches.append([rid, "*"])
            continue
        for column in EXTRACT_COLUMNS:
            if original.get(column) != row.get(column):
                mismatches.append([rid, column])
    for rid in by_id:
        if rid not in seen:
            mismatches.append([rid, "*"])
    return {"passed": not mismatches, "mismatches": mismatches}


def write_extract(rows, path):
    """Write the extract CSV: utf-8, EXTRACT_COLUMNS header, newline between records."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(EXTRACT_COLUMNS)
        for row in rows:
            writer.writerow([row[column] for column in EXTRACT_COLUMNS])
