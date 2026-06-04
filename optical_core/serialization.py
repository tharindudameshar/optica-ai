"""JSON import/export for design records."""

from __future__ import annotations

import json
from pathlib import Path

from optical_core.schema import OpticalSystemRecord


def save_record(path: str | Path, record: OpticalSystemRecord) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(record.model_dump_json(indent=2), encoding="utf-8")
    return out


def load_record(path: str | Path) -> OpticalSystemRecord:
    data = Path(path).read_text(encoding="utf-8")
    return OpticalSystemRecord.model_validate_json(data)


def record_to_dict(record: OpticalSystemRecord) -> dict:
    return json.loads(record.model_dump_json())
