from __future__ import annotations
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT / "sdk"
CLI = ROOT / "cli"

for p in (str(ROOT), str(SDK), str(CLI)):
    if p not in sys.path:
        sys.path.insert(0, p)
