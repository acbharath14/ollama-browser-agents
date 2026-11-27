"""Test setup: no live Ollama, Chrome, or ShopDemo needed anywhere here.

The browser-use demos are imported (their `main` only runs under
`__main__`), the model calls are never made, and the Stagehand side is
checked statically plus `tsc --noEmit` when node_modules is present.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for path in (ROOT, ROOT / "scripts", ROOT / "browser-use"):
    sys.path.insert(0, str(path))
