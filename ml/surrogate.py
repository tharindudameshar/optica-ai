"""Surrogate merit model: fast ranking before full trace."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from adapters.optiland.adapter import OptilandAdapter
from ml.features import extract_lens_features, merit_from_lens
from optical_core.catalog import create_lens


class SurrogateMeritModel:
    def __init__(self):
        self.pipeline: Pipeline | None = None
        self.catalog_id: str | None = None

    def generate_dataset(
        self,
        catalog_id: str,
        *,
        n_samples: int = 100,
        radius_scales: tuple[float, float] = (0.92, 1.08),
        seed: int = 42,
    ) -> tuple[np.ndarray, np.ndarray]:
        rng = np.random.default_rng(seed)
        adapter = OptilandAdapter()
        base = create_lens(catalog_id)
        from adapters.optiland.adapter import _surface_list

        n_surf = len(_surface_list(base))
        X_list: list[np.ndarray] = []
        y_list: list[float] = []

        for _ in range(n_samples):
            lens = create_lens(catalog_id)
            for sn in range(1, max(1, n_surf - 1)):
                if rng.random() < 0.5:
                    scale = float(rng.uniform(*radius_scales))
                    try:
                        lens = adapter.perturb_radius(lens, sn, scale)
                    except Exception:
                        pass
            X_list.append(extract_lens_features(lens, catalog_id))
            y_list.append(merit_from_lens(lens, catalog_id, adapter))

        return np.vstack(X_list), np.array(y_list, dtype=np.float64)

    def train(
        self,
        catalog_id: str,
        *,
        n_samples: int = 100,
        model_dir: str | Path = "data/models",
    ) -> dict:
        X, y = self.generate_dataset(catalog_id, n_samples=n_samples)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
        self.pipeline = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    GradientBoostingRegressor(
                        n_estimators=80,
                        max_depth=4,
                        random_state=0,
                    ),
                ),
            ]
        )
        self.pipeline.fit(X_train, y_train)
        self.catalog_id = catalog_id
        test_r2 = float(self.pipeline.score(X_test, y_test))
        out_dir = Path(model_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"surrogate_{catalog_id}.joblib"
        joblib.dump({"pipeline": self.pipeline, "catalog_id": catalog_id}, path)
        meta = {
            "catalog_id": catalog_id,
            "n_samples": n_samples,
            "test_r2": test_r2,
            "path": str(path),
        }
        (out_dir / f"surrogate_{catalog_id}_meta.json").write_text(
            json.dumps(meta, indent=2), encoding="utf-8"
        )
        return meta

    def load(self, catalog_id: str, model_dir: str | Path = "data/models") -> None:
        path = Path(model_dir) / f"surrogate_{catalog_id}.joblib"
        blob = joblib.load(path)
        self.pipeline = blob["pipeline"]
        self.catalog_id = blob["catalog_id"]

    def predict(self, lens, catalog_id: str) -> float:
        if self.pipeline is None:
            raise RuntimeError("Surrogate not trained or loaded")
        feats = extract_lens_features(lens, catalog_id).reshape(1, -1)
        return float(self.pipeline.predict(feats)[0])

    def rank_candidates(
        self,
        candidates: list,
        catalog_id: str,
        *,
        top_k: int = 5,
    ) -> list[tuple[int, float]]:
        scores = [(i, self.predict(lens, catalog_id)) for i, lens in enumerate(candidates)]
        scores.sort(key=lambda t: t[1])
        return scores[:top_k]
