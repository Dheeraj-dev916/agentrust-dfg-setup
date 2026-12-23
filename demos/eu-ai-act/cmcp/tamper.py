"""Make a tampered copy of the saved TRACE record, to show verify catch it.

Reads out/claim.json and writes out/claim.tampered.json with one change:
the total tool-call count goes up by one (the same change as the
startup-tpm quickstart's tamper step). The original file is not changed.

Run this with:  python3 tamper.py
"""

import json
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "out"


def tamper(claim):
    """Return a copy of the claim with tool_calls_total increased by one."""
    changed = json.loads(json.dumps(claim))
    changed["gateway"]["call_summary"]["tool_calls_total"] += 1
    return changed


def main(out_dir=OUT_DIR):
    source = out_dir / "claim.json"
    if not source.exists():
        print(f"{source} not found. Run chatbot_with_cmcp.py first.")
        return 1
    target = out_dir / "claim.tampered.json"
    target.write_text(json.dumps(tamper(json.loads(source.read_text())), indent=2) + "\n")
    print(f"Wrote {target} (tool_calls_total + 1).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
