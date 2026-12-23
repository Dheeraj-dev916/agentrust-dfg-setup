"""Minimal JSON-backed mock agent memory store and simulated cache.

Note: This module simulates prompt/memory interception locally using pure Python
stdlib, a JSON file, and an in-memory cache dict. It does NOT wrap a live LLM,
embedding model, or vector database.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from audit_log import ROOT

MEMORY_PATH = ROOT / "out" / "memory_store.json"

SCRUB_PATTERNS = (
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    ("phone", re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s\-.])?(?:\(\d{3}\)|\d{3})[\s\-.]\d{3}[\s\-.]\d{4}(?!\w)"), "[REDACTED_PHONE]"),
    ("national_id", re.compile(r"\bFAKE-NATIONAL-\d+\b"), "[REDACTED_NATIONAL_ID]"),
)


def scrub_text(text):
    """Scrub synthetic PII patterns from mock memory text before storage."""
    scrubbed = str(text)
    redacted_kinds = []
    for kind, pattern, replacement in SCRUB_PATTERNS:
        scrubbed, count = pattern.subn(replacement, scrubbed)
        if count:
            redacted_kinds.append(kind)
    return scrubbed, redacted_kinds


class MemoryStore:
    def __init__(self, path=MEMORY_PATH):
        self.path = Path(path)
        self.cache = {}

    def _load(self):
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, entries):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")

    def _next_id(self, entries):
        existing = []
        for entry in entries:
            mid = entry.get("memory_id", "")
            if mid.startswith("MEM-") and mid[4:].isdigit():
                existing.append(int(mid[4:]))
        return f"MEM-{(max(existing) + 1 if existing else 1):03d}"

    def write_entry(
        self,
        subject_id,
        session_id,
        source,
        content,
        retention_tag="ephemeral_session",
        memory_id=None,
    ):
        entries = self._load()
        scrubbed_content, redacted_kinds = scrub_text(content)
        entry = {
            "memory_id": memory_id or self._next_id(entries),
            "subject_id": subject_id,
            "session_id": session_id,
            "source": source,
            "content": scrubbed_content,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "retention_tag": retention_tag,
            "erased": False,
        }
        entries.append(entry)
        self._save(entries)
        self.cache.setdefault(subject_id, []).append(dict(entry))
        return entry, redacted_kinds

    def read_entries(self, subject_id=None, include_erased=False):
        entries = self._load()
        filtered = [
            entry for entry in entries
            if (subject_id is None or entry["subject_id"] == subject_id)
            and (include_erased or not entry.get("erased", False))
        ]
        if subject_id is not None and not include_erased:
            self.cache[subject_id] = [dict(entry) for entry in filtered]
        return filtered

    def snapshot_subject(self, subject_id):
        return [dict(entry) for entry in self._load() if entry["subject_id"] == subject_id]

    def get_retention_tags(self, subject_id):
        return {
            entry.get("retention_tag", "")
            for entry in self.read_entries(subject_id=subject_id)
        }

    def erase_subject(self, subject_id):
        entries = self._load()
        remaining = []
        purged_ids = []
        for entry in entries:
            if entry["subject_id"] == subject_id:
                purged_ids.append(entry["memory_id"])
            else:
                remaining.append(entry)
        self._save(remaining)
        self.cache.pop(subject_id, None)
        return purged_ids
