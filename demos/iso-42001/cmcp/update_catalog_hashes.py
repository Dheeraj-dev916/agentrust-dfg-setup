
"""Recalculate tool definition hashes after intentional catalog changes."""

import hashlib
import json
from pathlib import Path

CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"


def update_catalog_hashes():
    catalog = json.loads(
        CATALOG_PATH.read_text(encoding="utf-8-sig")
    )

    for entry in catalog:
        canonical = json.dumps(
            entry["approved_definition"],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        )

        digest = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        entry["definition_hash"] = f"sha256:{digest}"

        print(f"Tool: {entry['tool_name']}")
        print(f"Definition hash: {entry['definition_hash']}")
        print()

    CATALOG_PATH.write_text(
        json.dumps(catalog, indent=2) + "\n",
        encoding="utf-8",
    )

    print("Catalog definition hashes updated.")


if __name__ == "__main__":
    update_catalog_hashes()
