from __future__ import annotations
import json, re
from typing import Any


_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)

def extract_json(text: str) -> dict[str, Any]:
    m = _JSON_RE.search(text)
    if not m:
        raise ValueError("No JSON found in output")
    return json.loads(m.group(0))
