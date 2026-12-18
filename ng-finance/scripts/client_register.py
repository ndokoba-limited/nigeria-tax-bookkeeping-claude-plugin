"""Read the categorise register from a client's <client>.local.md.

The register is the first fenced ```json block under a heading that contains
"Categorise register". The file lives in the client's own project folder,
never in this plugin.
"""
import json
import re
from pathlib import Path


def load_register(path):
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(r"#+[^\n]*Categorise register[^\n]*\n(?:(?!\n#).)*?```json\s*\n(.*?)\n```", text, flags=re.S | re.I)
    if not m:
        raise ValueError(f"No 'Categorise register' json block in {path}")
    return json.loads(m.group(1))
