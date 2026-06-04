"""Golden lens regression vs validation/golden_lenses.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from adapters.optiland.adapter import OptilandAdapter
from optical_core.catalog import list_catalog

GOLDEN_PATH = Path(__file__).resolve().parents[1] / "validation" / "golden_lenses.yaml"


def _relative_error(actual: float, expected: float, rel_tol: float, abs_floor: float) -> float:
    denom = max(abs(expected), abs_floor)
    return abs(actual - expected) / denom


def load_golden():
    data = yaml.safe_load(GOLDEN_PATH.read_text(encoding="utf-8"))
    return data["lenses"], data["tolerances"]


class TestGoldenLenses:
    def test_all_catalog_lenses_in_golden_file(self):
        lenses, _ = load_golden()
        for cid in list_catalog():
            assert cid in lenses, f"Missing golden baseline for {cid}"

    def test_metrics_within_tolerance(self, adapter: OptilandAdapter):
        lenses, tol = load_golden()
        for catalog_id, baseline in lenses.items():
            lens = adapter.load_catalog(catalog_id)
            trace = adapter.trace(lens, catalog_id, num_rays=8)
            m = trace.metrics
            assert _relative_error(m.efl_mm, baseline["efl_mm"], tol["efl_relative"], 1e-3) < 1.0
            assert _relative_error(
                m.f_number, baseline["f_number"], tol["f_number_relative"], 1e-3
            ) < 1.0
            assert _relative_error(
                m.rms_spot_on_axis_mm,
                baseline["rms_spot_on_axis_mm"],
                tol["rms_spot_relative"],
                tol["rms_spot_absolute_floor_mm"],
            ) < 1.0
