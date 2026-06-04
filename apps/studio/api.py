"""FastAPI studio for Optica AI."""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from adapters.optiland.adapter import OptilandAdapter
from ml.copilot import DesignCopilot
from ml.explore import explore_designs
from ml.surrogate import SurrogateMeritModel
from optical_core.catalog import list_catalog
from optical_core.merit import default_optimization_config
from optica_cli.reporting import generate_report

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Optica AI Studio", version="0.1.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

adapter = OptilandAdapter()


class TraceRequest(BaseModel):
    catalog_id: str = "cooke_triplet"


class OptimizeRequest(BaseModel):
    catalog_id: str = "cooke_triplet"
    maxiter: int = 10


class CopilotRequest(BaseModel):
    spec: str = Field(..., min_length=3)
    run_explore: bool = True


class ExploreRequest(BaseModel):
    catalog_id: str = "cooke_triplet"
    top_k: int = 3
    candidates: int = 40


@app.get("/", response_class=HTMLResponse)
def index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(404, "Studio UI not found")
    return index_path.read_text(encoding="utf-8")


@app.get("/api/catalog")
def api_catalog():
    return {"lenses": list_catalog()}


@app.post("/api/trace")
def api_trace(req: TraceRequest):
    if req.catalog_id not in list_catalog():
        raise HTTPException(400, "Unknown catalog_id")
    lens = adapter.load_catalog(req.catalog_id)
    trace = adapter.trace(lens, req.catalog_id)
    return trace.model_dump()


@app.post("/api/optimize")
def api_optimize(req: OptimizeRequest):
    if req.catalog_id not in list_catalog():
        raise HTTPException(400, "Unknown catalog_id")
    lens = adapter.load_catalog(req.catalog_id)
    config = default_optimization_config(req.catalog_id)
    out = adapter.optimize(lens, config, maxiter=req.maxiter)
    trace = adapter.trace(lens, req.catalog_id)
    return {"history": out["history"], "trace": trace.model_dump()}


@app.post("/api/copilot")
def api_copilot(req: CopilotRequest):
    copilot = DesignCopilot(adapter)
    return copilot.propose(req.spec, run_explore=req.run_explore)


@app.post("/api/explore")
def api_explore(req: ExploreRequest):
    return explore_designs(
        req.catalog_id,
        n_candidates=req.candidates,
        top_k=req.top_k,
        maxiter=5,
    )


@app.post("/api/surrogate/train")
def api_surrogate_train(catalog_id: str = "cooke_triplet", samples: int = 60):
    model = SurrogateMeritModel()
    return model.train(catalog_id, n_samples=samples)


@app.get("/api/layout.png")
def api_layout_png(catalog_id: str = "cooke_triplet"):
    if catalog_id not in list_catalog():
        raise HTTPException(400, "Unknown catalog_id")
    lens = adapter.load_catalog(catalog_id)
    fig = plt.figure(figsize=(8, 5))
    lens.draw()
    plt.title(catalog_id)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    buf.seek(0)
    from fastapi.responses import Response

    return Response(buf.getvalue(), media_type="image/png")


@app.get("/api/report/{catalog_id}")
def api_report(catalog_id: str):
    out = generate_report(catalog_id, Path("reports/studio") / catalog_id)
    return {"path": str(out)}


@app.get("/api/validation-matrix")
def api_validation_matrix():
    path = Path(__file__).resolve().parents[2] / "validation" / "compatibility_matrix.md"
    return {"markdown": path.read_text(encoding="utf-8")}
