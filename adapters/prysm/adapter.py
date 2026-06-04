"""Prysm PSF/MTF pipeline from Optiland wavefront OPD."""

from __future__ import annotations

import numpy as np
from optiland.wavefront import Wavefront
from prysm.otf import mtf_from_psf
from prysm.propagation import focus
from scipy.interpolate import griddata

from optical_core.schema import MtfSlice


def _opd_to_pupil_grid(pupil_x, pupil_y, opd, grid_size: int = 128):
    x = np.asarray(pupil_x, dtype=float).ravel()
    y = np.asarray(pupil_y, dtype=float).ravel()
    opd_vals = np.asarray(opd, dtype=float).ravel()
    if len(x) < 4:
        raise ValueError("Insufficient pupil samples for MTF grid")

    gx = np.linspace(x.min(), x.max(), grid_size)
    gy = np.linspace(y.min(), y.max(), grid_size)
    gx_grid, gy_grid = np.meshgrid(gx, gy)
    opd_grid = griddata((x, y), opd_vals, (gx_grid, gy_grid), method="cubic")
    nan_mask = np.isnan(opd_grid)
    if np.any(nan_mask):
        opd_grid[nan_mask] = 0.0
    return gx_grid, gy_grid, opd_grid, float(np.mean(np.diff(gx)))


def _pupil_to_psf(opd_grid: np.ndarray, wavelength_um: float, dx_mm: float) -> tuple[np.ndarray, float]:
    """Build complex pupil function and FFT-focus to PSF."""
    wavelength_mm = wavelength_um * 1e-3
    phase = 2.0 * np.pi * opd_grid / wavelength_mm
    pupil = np.exp(1j * phase).astype(np.complex128)
    psf_field = focus(pupil, Q=2)
    psf = np.abs(psf_field) ** 2
    psf = psf / (psf.sum() + 1e-30)
    return psf, dx_mm


class PrysmAnalysisAdapter:
    engine_name = "prysm"

    def compute_mtf_from_lens(
        self,
        lens,
        *,
        field: tuple[float, float] = (0.0, 0.0),
        num_rays: int = 16,
        grid_size: int = 96,
        max_freq_points: int = 40,
    ) -> MtfSlice:
        hx, hy = field
        wf = Wavefront(
            lens,
            fields=[(hx, hy)],
            wavelengths="primary",
            num_rays=num_rays,
            strategy="chief_ray",
            remove_tilt=True,
        )
        key = list(wf.data.keys())[0]
        wd = wf.data[key]
        gx, gy, opd_grid, dx = _opd_to_pupil_grid(wd.pupil_x, wd.pupil_y, wd.opd, grid_size=grid_size)
        wave_um = float(wf.wavelengths[0].value) if hasattr(wf.wavelengths[0], "value") else float(
            lens.wavelengths.get_wavelengths()[lens.wavelengths.primary_index]
        )
        psf, dx_mm = _pupil_to_psf(opd_grid, wave_um, dx)
        mtf = mtf_from_psf(psf, dx=dx_mm)
        data = np.asarray(mtf.data)
        cy, cx = data.shape[0] // 2, data.shape[1] // 2
        freq = np.asarray(mtf.dx) * np.arange(data.shape[0] // 2)
        tang = data[cy, cx : cx + len(freq)]
        sagg = data[cy : cy + len(freq), cx]
        n = min(max_freq_points, len(freq))
        return MtfSlice(
            frequency_cy_per_mm=freq[:n].tolist(),
            mtf_tangential=tang[:n].tolist(),
            mtf_sagittal=sagg[:n].tolist(),
            field_label=f"field_{hx}_{hy}",
        )
