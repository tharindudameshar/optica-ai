"""Lens Data Editor (LDE) — surface table extraction and edits."""

from __future__ import annotations

import math
from typing import Any

from adapters.optiland.adapter import _paraxial_metrics, _primary_wavelength_um, _surface_list


def _finite_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return f


def _parse_radius(value: str | float | None) -> float | None:
    """Parse LDE radius: blank or 'inf' → infinity."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        return f if math.isfinite(f) else math.inf
    text = str(value).strip().lower()
    if text in ("", "inf", "infinity", "∞"):
        return math.inf
    return float(text)


def surface_table(lens) -> list[dict]:
    """Zemax-style LDE rows."""
    rows: list[dict] = []
    for i, surf in enumerate(_surface_list(lens)):
        geom = getattr(surf, "geometry", None)
        radius = getattr(geom, "radius", None)
        material = None
        if hasattr(surf, "material_post") and surf.material_post is not None:
            material = getattr(surf.material_post, "name", None) or str(surf.material_post)
        elif hasattr(surf, "material") and surf.material is not None:
            material = getattr(surf.material, "name", None) or str(surf.material)
        r_fin = _finite_or_none(radius)
        rows.append(
            {
                "surf": i,
                "type": type(surf).__name__,
                "radius_mm": r_fin,
                "radius_display": "" if r_fin is None and radius is not None else (
                    f"{r_fin:.6g}" if r_fin is not None else ""
                ),
                "thickness_mm": _finite_or_none(
                    getattr(surf, "thickness", None) if hasattr(surf, "thickness") else None
                ),
                "material": material,
                "editable": _is_editable_surface(surf, i, len(_surface_list(lens))),
            }
        )
    return rows


def _is_editable_surface(surf, index: int, total: int) -> bool:
    if index == 0 or index == total - 1:
        return False
    return hasattr(surf, "geometry") and hasattr(surf.geometry, "radius")


def apply_surface_edit(
    lens,
    surface_number: int,
    *,
    radius_mm: str | float | None = None,
    thickness_mm: str | float | None = None,
) -> None:
    surfaces = _surface_list(lens)
    if surface_number < 0 or surface_number >= len(surfaces):
        raise IndexError(f"Surface {surface_number} out of range")
    surf = surfaces[surface_number]
    if not _is_editable_surface(surf, surface_number, len(surfaces)):
        raise ValueError(f"Surface {surface_number} is not editable")

    if radius_mm is not None:
        r = _parse_radius(radius_mm)
        if r is not None:
            surf.geometry.radius = r

    if thickness_mm is not None and hasattr(surf, "thickness"):
        t = float(thickness_mm)
        if not math.isfinite(t):
            raise ValueError("Thickness must be finite")
        surf.thickness = t


def system_summary(lens, catalog_id: str) -> dict:
    efl, f_number = _paraxial_metrics(lens)
    return {
        "catalog_id": catalog_id,
        "title": catalog_id.replace("_", " ").title(),
        "efl_mm": float(efl),
        "f_number": float(f_number),
        "wavelength_um": _primary_wavelength_um(lens),
        "num_surfaces": len(_surface_list(lens)),
        "surfaces": surface_table(lens),
    }
