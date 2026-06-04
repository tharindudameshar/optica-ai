"""In-memory optic session (Zemax-like single-system editor state)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from adapters.optiland.adapter import OptilandAdapter
from optical_core.catalog import list_catalog


@dataclass
class OpticSession:
    session_id: str
    catalog_id: str
    lens: Any
    source: str = "catalog"  # catalog | zmx


class SessionStore:
    def __init__(self):
        self._sessions: dict[str, OpticSession] = {}
        self._adapter = OptilandAdapter()
        self._default_id: str | None = None

    def create_from_catalog(self, catalog_id: str) -> OpticSession:
        if catalog_id not in list_catalog():
            raise KeyError(catalog_id)
        sid = str(uuid.uuid4())
        lens = self._adapter.load_catalog(catalog_id)
        session = OpticSession(session_id=sid, catalog_id=catalog_id, lens=lens, source="catalog")
        self._sessions[sid] = session
        self._default_id = sid
        return session

    def create_from_zmx(self, path: str, *, label: str = "imported") -> OpticSession:
        from optiland.fileio import load_zemax_file

        sid = str(uuid.uuid4())
        lens = load_zemax_file(path)
        session = OpticSession(session_id=sid, catalog_id=label, lens=lens, source="zmx")
        self._sessions[sid] = session
        self._default_id = sid
        return session

    def get(self, session_id: str | None) -> OpticSession:
        sid = session_id or self._default_id
        if not sid or sid not in self._sessions:
            return self.create_from_catalog("cooke_triplet")
        return self._sessions[sid]

    def adapter(self) -> OptilandAdapter:
        return self._adapter


store = SessionStore()
