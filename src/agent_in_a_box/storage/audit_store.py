"""
Append-only JSONL audit store under data/audit/.

Architecture v0.5: audit storage is separate from operational case data.
Phase A: local files; durability = flush after each write.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional


class AuditStore:
    def __init__(self, base_dir: Optional[Path] = None) -> None:
        if base_dir is None:
            # Prefer project data/audit relative to cwd; fall back to ./data/audit
            base_dir = Path.cwd() / "data" / "audit"
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path_for_today(self) -> Path:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        return self.base_dir / f"audit-{day}.jsonl"

    def append(self, record: Dict[str, Any]) -> str:
        """
        Append one audit record. Returns audit_id (from record or generated).
        """
        audit_id = record.get("audit_id") or self._new_id()
        record = {**record, "audit_id": audit_id}
        if "timestamp" not in record:
            record["timestamp"] = datetime.now(timezone.utc).isoformat()

        path = self._path_for_today()
        line = json.dumps(record, default=str, ensure_ascii=False)
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
        return audit_id

    def iter_records(self, day: Optional[str] = None) -> Iterator[Dict[str, Any]]:
        """Yield records for a UTC day (YYYYMMDD), default today."""
        if day is None:
            path = self._path_for_today()
        else:
            path = self.base_dir / f"audit-{day}.jsonl"
        if not path.exists():
            return
            yield  # pragma: no cover — makes this a generator
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                yield json.loads(line)

    @staticmethod
    def _new_id() -> str:
        import uuid

        return f"aud-{uuid.uuid4().hex[:12]}"
