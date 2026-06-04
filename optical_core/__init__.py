"""Canonical optical design models and orchestration."""

from optical_core.catalog import CATALOG_LENSES, list_catalog
from optical_core.schema import (
    DesignSpec,
    OptimizationConfig,
    OpticalSystemRecord,
    TraceResult,
)

__all__ = [
    "CATALOG_LENSES",
    "list_catalog",
    "DesignSpec",
    "OptimizationConfig",
    "OpticalSystemRecord",
    "TraceResult",
]
