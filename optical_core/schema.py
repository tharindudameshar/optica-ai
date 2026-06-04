"""Canonical optical system schema (engine-agnostic)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class SurfaceSpec(BaseModel):
    """Serializable surface descriptor (catalog lenses use engine-native surfaces)."""

    index: int
    surface_type: str = "standard"
    radius_mm: float | None = None
    thickness_mm: float | None = None
    material: str | None = None
    conic: float = 0.0


class OptimizationOperandSpec(BaseModel):
    operand_type: str = "rms_spot_size"
    target: float
    weight: float = 1.0
    surface_number: int = -1
    field_hx: float = 0.0
    field_hy: float = 0.0
    num_rays: int = 12


class OptimizationVariableSpec(BaseModel):
    variable_type: str = "radius"
    surface_number: int


class OptimizationConfig(BaseModel):
    operands: list[OptimizationOperandSpec] = Field(default_factory=list)
    variables: list[OptimizationVariableSpec] = Field(default_factory=list)
    maxiter: int = 25
    tolerance: float = 1e-3


class DesignSpec(BaseModel):
    """High-level design intent from user or copilot."""

    name: str = "untitled"
    catalog_id: str = "cooke_triplet"
    target_efl_mm: float | None = None
    target_f_number: float | None = None
    max_elements: int | None = None
    field_angle_deg: float | None = None
    wavelength_um: float | None = None
    notes: str = ""
    optimization: OptimizationConfig | None = None


class TraceMetrics(BaseModel):
    efl_mm: float
    f_number: float
    rms_spot_on_axis_mm: float
    rms_spot_field_mm: list[float] = Field(default_factory=list)
    merit_rss: float | None = None
    wavelength_um: float
    num_surfaces: int


class TraceResult(BaseModel):
    catalog_id: str
    metrics: TraceMetrics
    engine: str = "optiland"
    traced_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MtfSlice(BaseModel):
    frequency_cy_per_mm: list[float]
    mtf_tangential: list[float]
    mtf_sagittal: list[float]
    field_label: str = "on_axis"


class OpticalSystemRecord(BaseModel):
    """Exported design snapshot."""

    schema_version: str = "1.0"
    design: DesignSpec
    trace: TraceResult | None = None
    mtf_slices: list[MtfSlice] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
