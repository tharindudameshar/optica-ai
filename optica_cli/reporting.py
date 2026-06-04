"""Report generation: metrics JSON + layout plot."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from adapters.optiland.adapter import OptilandAdapter
from adapters.prysm.adapter import PrysmAnalysisAdapter
from optical_core.serialization import save_record
from optical_core.schema import OpticalSystemRecord


def generate_report(
    catalog_id: str,
    output_dir: str | Path,
    *,
    include_mtf: bool = True,
) -> Path:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    adapter = OptilandAdapter()
    lens = adapter.load_catalog(catalog_id)
    trace = adapter.trace(lens, catalog_id, field_points=[(0, 0.7), (0.7, 0)])
    mtf_slices = []
    metadata: dict = {}
    if include_mtf:
        prysm = PrysmAnalysisAdapter()
        try:
            mtf_slices.append(prysm.compute_mtf_from_lens(lens, field=(0.0, 0.0)))
        except Exception as exc:
            metadata["mtf_error"] = str(exc)

    from optical_core.merit import design_spec_from_catalog

    record = OpticalSystemRecord(
        design=design_spec_from_catalog(catalog_id),
        trace=trace,
        mtf_slices=mtf_slices,
        metadata=metadata,
    )
    save_record(out / "design.json", record)
    (out / "metrics.json").write_text(
        json.dumps(trace.model_dump(), indent=2), encoding="utf-8"
    )

    try:
        fig = plt.figure(figsize=(8, 5))
        lens.draw()
        plt.title(f"{catalog_id} — layout")
        plt.tight_layout()
        fig.savefig(out / "layout.png", dpi=120)
        plt.close(fig)
    except Exception:
        pass

    if mtf_slices:
        m = mtf_slices[0]
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(m.frequency_cy_per_mm, m.mtf_tangential, label="tangential")
        ax.plot(m.frequency_cy_per_mm, m.mtf_sagittal, label="sagittal")
        ax.set_xlabel("Spatial frequency (cy/mm)")
        ax.set_ylabel("MTF")
        ax.set_title("On-axis MTF (Prysm from OPD)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.savefig(out / "mtf.png", dpi=120)
        plt.close(fig)

    return out
