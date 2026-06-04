"""Feature extraction for surrogate training."""

from __future__ import annotations

import numpy as np

from adapters.optiland.adapter import OptilandAdapter, _paraxial_metrics, _primary_wavelength_um, _rms_spot_mm


def extract_lens_features(lens, catalog_id: str) -> np.ndarray:
    """Fixed-length feature vector from paraxial + on-axis RMS."""
    efl, fnum = _paraxial_metrics(lens)
    wave = _primary_wavelength_um(lens)
    rms = _rms_spot_mm(lens, num_rays=8, wavelength_um=wave)
    from adapters.optiland.adapter import _surface_list

    surfaces = _surface_list(lens)
    n_surf = len(surfaces)
    radii: list[float] = []
    thicknesses: list[float] = []
    for i, surf in enumerate(surfaces):
        if i == 0 or i == n_surf - 1:
            continue
        if hasattr(surf, "geometry") and hasattr(surf.geometry, "radius"):
            radii.append(float(surf.geometry.radius))
        if hasattr(surf, "thickness"):
            thicknesses.append(float(surf.thickness))
    # pad to fixed size for sklearn
    radii = (radii + [0.0] * 8)[:8]
    thicknesses = (thicknesses + [0.0] * 8)[:8]
    return np.array(
        [hash(catalog_id) % 1000, efl, fnum, rms, n_surf, wave, *radii, *thicknesses],
        dtype=np.float64,
    )


def merit_from_lens(lens, catalog_id: str, adapter: OptilandAdapter | None = None) -> float:
    adapter = adapter or OptilandAdapter()
    trace = adapter.trace(lens, catalog_id, num_rays=8)
    return trace.metrics.rms_spot_on_axis_mm
