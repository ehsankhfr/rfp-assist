"""Produce a data-only, signable snapshot from reviewed public Markdown notes."""

import json
import sys
from pathlib import Path

if __name__ == "__main__":
    files = sorted((Path(__file__).resolve().parents[1] / "knowledge").glob("*.md"))
    print(json.dumps([f.read_text(encoding="utf-8") for f in files]), file=sys.stdout)
