"""JSON helpers for CLI and API output."""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID


def json_safe(obj: Any) -> Any:
    """Recursively convert values to JSON-serializable types."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, Enum):
        return obj.value
    if hasattr(obj, "model_dump"):
        return json_safe(obj.model_dump(mode="json"))
    return obj


def dumps_json(obj: Any, *, indent: int | None = 2) -> str:
    return json.dumps(json_safe(obj), indent=indent)
