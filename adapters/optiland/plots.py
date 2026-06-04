"""Render Optiland analyses and layout to PNG bytes."""

from __future__ import annotations

import io
from typing import Literal

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

AnalysisType = Literal[
    "layout",
    "spot",
    "ray_fan",
    "mtf",
    "field_curvature",
    "distortion",
    "psf_2d",
    "psf_3d",
]


def _fig_to_png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


def render_layout_png(lens, *, title: str | None = None) -> bytes:
    fig, _ax = lens.draw(figsize=(11, 4), title=title or "Layout")
    return _fig_to_png(fig)


def render_psf_png(
    lens,
    projection: Literal["2d", "3d"],
    *,
    field: tuple[float, float] = (0.0, 0.0),
    num_rays: int = 64,
    grid_size: int = 256,
) -> bytes:
    from optiland.psf import FFTPSF

    psf = FFTPSF(
        lens,
        field=field,
        wavelength="primary",
        num_rays=num_rays,
        grid_size=grid_size,
        remove_tilt=True,
    )
    figsize = (7, 5.5) if projection == "2d" else (9, 6.5)
    fig, _ax = psf.view(projection=projection, figsize=figsize, log=False)
    title = f"FFT PSF ({projection.upper()}) — field {field[0]:.2f}, {field[1]:.2f}"
    fig.suptitle(title, fontsize=10)
    return _fig_to_png(fig)


def render_analysis_png(
    lens,
    analysis: AnalysisType,
    *,
    field: tuple[float, float] = (0.0, 0.0),
) -> bytes:
    from optiland.analysis import (
        Distortion,
        FieldCurvature,
        MTFvsField,
        RayFan,
        SpotDiagram,
    )

    if analysis == "layout":
        return render_layout_png(lens)

    if analysis == "spot":
        sd = SpotDiagram(lens, fields="all")
        fig, _axes = sd.view(figsize=(10, 4))
        return _fig_to_png(fig)

    if analysis == "ray_fan":
        rf = RayFan(lens, fields="all", num_points=128)
        fig, _axes = rf.view(figsize=(10, 4))
        return _fig_to_png(fig)

    if analysis == "mtf":
        mtf = MTFvsField(lens, frequencies=[10, 20, 40], num_fields=20, num_rays=48)
        fig, _axes = mtf.view(figsize=(8, 5))
        return _fig_to_png(fig)

    if analysis == "field_curvature":
        fc = FieldCurvature(lens, wavelengths="primary", num_points=64)
        fig, _axes = fc.view(figsize=(8, 5))
        return _fig_to_png(fig)

    if analysis == "distortion":
        dist = Distortion(lens, wavelengths="primary", num_points=64)
        fig, _axes = dist.view(figsize=(8, 5))
        return _fig_to_png(fig)

    if analysis == "psf_2d":
        return render_psf_png(lens, "2d", field=field)

    if analysis == "psf_3d":
        return render_psf_png(lens, "3d", field=field)

    raise ValueError(f"Unknown analysis: {analysis}")
