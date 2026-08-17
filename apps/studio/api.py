"""FastAPI studio — OpticStudio-style layout."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from adapters.optiland.plots import AnalysisType, render_analysis_png
from adapters.optiland.surfaces import apply_surface_edit, system_summary
from ml.copilot import DesignCopilot
from ml.explore import explore_designs
from ml.surrogate import SurrogateMeritModel
from optical_core.catalog import list_catalog
from optical_core.json_util import json_safe
from optical_core.merit import default_optimization_config
from optical_core.session import store


def _bundle_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


STATIC_DIR = (
    Path(sys._MEIPASS) / "apps" / "studio" / "static"
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")
    else Path(__file__).parent / "static"
)

app = FastAPI(title="Optica AI Studio", version="0.2.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class OpenCatalogRequest(BaseModel):
    catalog_id: str = "cooke_triplet"


class TraceRequest(BaseModel):
    session_id: str | None = None


class OptimizeRequest(BaseModel):
    session_id: str | None = None
    maxiter: int = 15


class CopilotRequest(BaseModel):
    spec: str = Field(..., min_length=3)
    run_explore: bool = False


class ExploreRequest(BaseModel):
    session_id: str | None = None
    top_k: int = 3
    candidates: int = 40


class SurfaceEditRequest(BaseModel):
    radius_mm: str | float | None = None
    thickness_mm: str | float | None = None


def _json(data):
    return JSONResponse(json_safe(data))


def _session_id_header(session_id: str | None) -> str:
    s = store.get(session_id)
    return s.session_id


@app.get("/", response_class=HTMLResponse)
def index():
    path = STATIC_DIR / "index.html"
    if not path.exists():
        raise HTTPException(404, "Studio UI not found")
    return path.read_text(encoding="utf-8")


@app.get("/api/health")
def api_health():
    return {"ok": True, "app": "optica-studio"}


@app.get("/api/catalog")
def api_catalog():
    return {"lenses": list_catalog()}


@app.post("/api/session/open")
def api_open_catalog(req: OpenCatalogRequest):
    if req.catalog_id not in list_catalog():
        raise HTTPException(400, "Unknown catalog_id")
    session = store.create_from_catalog(req.catalog_id)
    summary = system_summary(session.lens, session.catalog_id)
    return _json({"session_id": session.session_id, "system": summary})


@app.post("/api/session/import-zmx")
async def api_import_zmx(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".zmx"):
        raise HTTPException(400, "Upload a .zmx file")
    with tempfile.NamedTemporaryFile(suffix=".zmx", delete=False) as tmp:
        tmp.write(await file.read())
        path = tmp.name
    try:
        session = store.create_from_zmx(path, label=file.filename)
        summary = system_summary(session.lens, session.catalog_id)
        return _json({"session_id": session.session_id, "system": summary, "source": "zmx"})
    except Exception as exc:
        raise HTTPException(400, f"ZMX import failed: {exc}") from exc


@app.get("/api/session/{session_id}/system")
def api_system(session_id: str):
    session = store.get(session_id)
    return _json(system_summary(session.lens, session.catalog_id))


@app.get("/api/session/{session_id}/merit")
def api_merit(session_id: str):
    session = store.get(session_id)
    config = default_optimization_config(session.catalog_id)
    adapter = store.adapter()
    return _json(
        {
            "operands": [o.model_dump() for o in config.operands],
            "variables": [v.model_dump() for v in config.variables],
            "current_rss": adapter.merit_rss(session.lens, config),
        }
    )


@app.patch("/api/session/{session_id}/surface/{surface_number}")
def api_edit_surface(session_id: str, surface_number: int, req: SurfaceEditRequest):
    session = store.get(session_id)
    try:
        apply_surface_edit(
            session.lens,
            surface_number,
            radius_mm=req.radius_mm,
            thickness_mm=req.thickness_mm,
        )
    except (IndexError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc
    summary = system_summary(session.lens, session.catalog_id)
    return _json({"session_id": session.session_id, "system": summary})


@app.post("/api/session/trace")
def api_trace(req: TraceRequest):
    session = store.get(req.session_id)
    adapter = store.adapter()
    trace = adapter.trace(session.lens, session.catalog_id)
    return _json(trace.model_dump(mode="json"))


@app.post("/api/session/optimize")
def api_optimize(req: OptimizeRequest):
    session = store.get(req.session_id)
    adapter = store.adapter()
    config = default_optimization_config(session.catalog_id)
    out = adapter.optimize(session.lens, config, maxiter=req.maxiter)
    trace = adapter.trace(session.lens, session.catalog_id)
    return _json(
        {
            "session_id": session.session_id,
            "history": out["history"],
            "trace": trace.model_dump(mode="json"),
            "system": system_summary(session.lens, session.catalog_id),
        }
    )


@app.get("/api/session/{session_id}/plot/{analysis}")
def api_plot(
    session_id: str,
    analysis: AnalysisType,
    field_hx: float = 0.0,
    field_hy: float = 0.0,
):
    session = store.get(session_id)
    try:
        png = render_analysis_png(
            session.lens,
            analysis,
            field=(field_hx, field_hy),
        )
    except Exception as exc:
        raise HTTPException(500, str(exc)) from exc
    return Response(png, media_type="image/png")


@app.get("/api/layout.png")
def api_layout_legacy(catalog_id: str = "cooke_triplet"):
    """Backward-compatible layout URL."""
    session = store.create_from_catalog(catalog_id)
    png = render_analysis_png(session.lens, "layout")
    return Response(png, media_type="image/png")


@app.post("/api/copilot")
def api_copilot(req: CopilotRequest):
    copilot = DesignCopilot(store.adapter())
    result = copilot.propose(req.spec, run_explore=req.run_explore)
    if result.get("spec", {}).get("catalog_id"):
        session = store.create_from_catalog(result["spec"]["catalog_id"])
        result["session_id"] = session.session_id
    return _json(result)


@app.post("/api/session/explore")
def api_explore(req: ExploreRequest):
    session = store.get(req.session_id)
    if session.catalog_id not in list_catalog():
        raise HTTPException(400, "Explore requires a catalog lens")
    return _json(
        explore_designs(
            session.catalog_id,
            n_candidates=req.candidates,
            top_k=req.top_k,
            maxiter=5,
        )
    )


@app.post("/api/surrogate/train")
def api_surrogate_train(catalog_id: str = "cooke_triplet", samples: int = 60):
    model = SurrogateMeritModel()
    return model.train(catalog_id, n_samples=samples)


@app.get("/api/validation-matrix")
def api_validation_matrix():
    path = _bundle_root() / "validation" / "compatibility_matrix.md"
    return {"markdown": path.read_text(encoding="utf-8")}
