"""Thin Optiland adapter: trace, optimize, export."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from optiland.fileio import load_optiland_file, save_optiland_file
from optiland.optimization import OptimizationProblem
from optiland.optimization.optimizer.scipy import LeastSquares

from optical_core.catalog import create_lens
from optical_core.schema import (
    OptimizationConfig,
    OptimizationOperandSpec,
    TraceMetrics,
    TraceResult,
)


def _surface_list(lens):
    """Prefer Optic.surfaces over deprecated surface_group."""
    if hasattr(lens, "surfaces") and hasattr(lens.surfaces, "surfaces"):
        return lens.surfaces.surfaces
    return lens.surface_group.surfaces


def _primary_wavelength_um(lens) -> float:
    wavelengths = lens.wavelengths.get_wavelengths()
    idx = lens.wavelengths.primary_index
    return float(wavelengths[idx])


def _paraxial_metrics(lens) -> tuple[float, float]:
    efl = float(lens.paraxial.f2())
    epd = float(lens.paraxial.EPD())
    f_number = abs(efl / epd) if epd else 0.0
    return efl, f_number


def _rms_spot_mm(
    lens,
    *,
    surface_number: int = -1,
    hx: float = 0.0,
    hy: float = 0.0,
    num_rays: int = 12,
    wavelength_um: float | None = None,
) -> float:
    wave = wavelength_um if wavelength_um is not None else _primary_wavelength_um(lens)
    prob = OptimizationProblem()
    prob.add_operand(
        "rms_spot_size",
        target=0.0,
        weight=1.0,
        input_data={
            "optic": lens,
            "surface_number": surface_number,
            "Hx": hx,
            "Hy": hy,
            "num_rays": num_rays,
            "wavelength": wave,
        },
    )
    return float(prob.operands[0].value)


def _build_problem(lens, config: OptimizationConfig) -> OptimizationProblem:
    prob = OptimizationProblem()
    wave = _primary_wavelength_um(lens)
    for op in config.operands:
        prob.add_operand(
            op.operand_type,
            target=op.target,
            weight=op.weight,
            input_data={
                "optic": lens,
                "surface_number": op.surface_number,
                "Hx": op.field_hx,
                "Hy": op.field_hy,
                "num_rays": op.num_rays,
                "wavelength": wave,
            },
        )
    for var in config.variables:
        prob.add_variable(lens, var.variable_type, surface_number=var.surface_number)
    return prob


class OptilandAdapter:
    engine_name = "optiland"

    def load_catalog(self, catalog_id: str):
        return create_lens(catalog_id)

    def load_file(self, path: str | Path):
        return load_optiland_file(str(path))

    def save_file(self, lens, path: str | Path) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        save_optiland_file(lens, str(out))
        return out

    def trace(
        self,
        lens,
        catalog_id: str,
        *,
        field_points: list[tuple[float, float]] | None = None,
        num_rays: int = 12,
    ) -> TraceResult:
        efl, f_number = _paraxial_metrics(lens)
        wave = _primary_wavelength_um(lens)
        rms_axis = _rms_spot_mm(lens, num_rays=num_rays, wavelength_um=wave)
        field_rms: list[float] = []
        if field_points:
            for hx, hy in field_points:
                field_rms.append(
                    _rms_spot_mm(
                        lens,
                        hx=hx,
                        hy=hy,
                        num_rays=num_rays,
                        wavelength_um=wave,
                    )
                )
        num_surfaces = len(_surface_list(lens))
        return TraceResult(
            catalog_id=catalog_id,
            metrics=TraceMetrics(
                efl_mm=efl,
                f_number=f_number,
                rms_spot_on_axis_mm=rms_axis,
                rms_spot_field_mm=field_rms,
                wavelength_um=wave,
                num_surfaces=num_surfaces,
            ),
        )

    def merit_rss(self, lens, config: OptimizationConfig) -> float:
        prob = _build_problem(lens, config)
        return float(prob.rss())

    def optimize(
        self,
        lens,
        config: OptimizationConfig,
        *,
        maxiter: int | None = None,
    ) -> dict[str, Any]:
        prob = _build_problem(lens, config)
        initial_rss = float(prob.rss())
        opt = LeastSquares(prob)
        iterations = maxiter if maxiter is not None else config.maxiter
        method = "trf" if len(config.operands) < len(config.variables) else "lm"
        opt.optimize(
            maxiter=iterations,
            disp=False,
            tol=config.tolerance,
            method_choice=method,
        )
        history = {
            "initial_rss": initial_rss,
            "final_rss": float(prob.rss()),
            "maxiter": iterations,
        }
        return {"lens": lens, "problem": prob, "history": history}

    def perturb_radius(self, lens, surface_number: int, scale: float):
        """Return deep-copied lens with radius scaled (for surrogate sweeps)."""
        out = copy.deepcopy(lens)
        surf = _surface_list(out)[surface_number]
        if hasattr(surf, "geometry") and hasattr(surf.geometry, "radius"):
            surf.geometry.radius *= scale
        return out

    @staticmethod
    def default_rms_operand() -> OptimizationOperandSpec:
        from optical_core.merit import DEFAULT_RMS_OPERAND

        return DEFAULT_RMS_OPERAND
