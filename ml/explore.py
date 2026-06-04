"""Surrogate-guided design exploration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from adapters.optiland.adapter import OptilandAdapter
from ml.surrogate import SurrogateMeritModel
from optical_core.catalog import create_lens
from optical_core.merit import default_optimization_config


def explore_designs(
    catalog_id: str,
    *,
    n_candidates: int = 100,
    top_k: int = 3,
    optimize_top: bool = True,
    maxiter: int = 8,
    model_dir: str = "data/models",
    seed: int = 0,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    adapter = OptilandAdapter()
    surrogate = SurrogateMeritModel()
    path = Path(model_dir) / f"surrogate_{catalog_id}.joblib"
    if not path.exists():
        surrogate.train(catalog_id, n_samples=max(60, n_candidates), model_dir=model_dir)
    else:
        surrogate.load(catalog_id, model_dir=model_dir)

    base = create_lens(catalog_id)
    from adapters.optiland.adapter import _surface_list

    n_surf = len(_surface_list(base))
    candidates = []
    for _ in range(n_candidates):
        lens = create_lens(catalog_id)
        for sn in range(1, max(1, n_surf - 1)):
            if rng.random() < 0.6:
                scale = float(rng.uniform(0.9, 1.1))
                try:
                    lens = adapter.perturb_radius(lens, sn, scale)
                except Exception:
                    pass
        candidates.append(lens)

    ranked = surrogate.rank_candidates(candidates, catalog_id, top_k=top_k)
    results = []
    opt_config = default_optimization_config(catalog_id)

    for idx, pred_merit in ranked:
        lens = candidates[idx]
        if optimize_top:
            opt_out = adapter.optimize(lens, opt_config, maxiter=maxiter)
            lens = opt_out["lens"]
            trace = adapter.trace(lens, catalog_id)
            verified_merit = trace.metrics.rms_spot_on_axis_mm
            history = opt_out["history"]
        else:
            trace = adapter.trace(lens, catalog_id)
            verified_merit = trace.metrics.rms_spot_on_axis_mm
            history = {}
        results.append(
            {
                "candidate_index": idx,
                "surrogate_rms_mm": pred_merit,
                "verified_rms_mm": verified_merit,
                "trace": trace.model_dump(mode="json"),
                "optimization": history,
            }
        )

    return {"catalog_id": catalog_id, "top_k": top_k, "results": results}
