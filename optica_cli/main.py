"""Optica AI CLI."""

from __future__ import annotations

from pathlib import Path

import typer
import uvicorn

from adapters.optiland.adapter import OptilandAdapter
from ml.copilot import DesignCopilot
from ml.explore import explore_designs
from ml.surrogate import SurrogateMeritModel
from optical_core.catalog import list_catalog
from optical_core.merit import default_optimization_config, design_spec_from_catalog
from optical_core.json_util import dumps_json
from optical_core.serialization import save_record
from optical_core.schema import OpticalSystemRecord
from optica_cli.reporting import generate_report

app = typer.Typer(help="AI-assisted optical simulation and design")
catalog_app = typer.Typer(help="Catalog lenses")
app.add_typer(catalog_app, name="catalog")


@app.command("list")
def list_lenses():
    """List available catalog lenses."""
    for name in list_catalog():
        typer.echo(name)


@app.command("trace")
def trace_cmd(
    catalog_id: str = typer.Argument(..., help="Catalog lens id"),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON"),
):
    adapter = OptilandAdapter()
    lens = adapter.load_catalog(catalog_id)
    result = adapter.trace(lens, catalog_id)
    if json_out:
        typer.echo(result.model_dump_json(indent=2))
    else:
        m = result.metrics
        typer.echo(f"EFL: {m.efl_mm:.4f} mm")
        typer.echo(f"F/#: {m.f_number:.4f}")
        typer.echo(f"RMS spot (on-axis): {m.rms_spot_on_axis_mm:.6f} mm")
        typer.echo(f"Surfaces: {m.num_surfaces}")


@app.command("optimize")
def optimize_cmd(
    catalog_id: str = typer.Argument(...),
    maxiter: int = typer.Option(15, "--maxiter", "-n"),
):
    adapter = OptilandAdapter()
    lens = adapter.load_catalog(catalog_id)
    config = default_optimization_config(catalog_id)
    out = adapter.optimize(lens, config, maxiter=maxiter)
    trace = adapter.trace(lens, catalog_id)
    typer.echo(f"RSS: {out['history']['initial_rss']:.6f} -> {out['history']['final_rss']:.6f}")
    typer.echo(f"RMS spot: {trace.metrics.rms_spot_on_axis_mm:.6f} mm")


@app.command("report")
def report_cmd(
    catalog_id: str = typer.Argument(...),
    output: Path = typer.Option(Path("reports") / "default", "-o", "--output"),
):
    path = generate_report(catalog_id, output / catalog_id)
    typer.echo(f"Report written to {path}")


surrogate_app = typer.Typer(help="Surrogate merit model")
app.add_typer(surrogate_app, name="surrogate")


@surrogate_app.command("train")
def surrogate_train(
    catalog_id: str = typer.Argument(...),
    samples: int = typer.Option(80, "--samples", "-n"),
):
    model = SurrogateMeritModel()
    meta = model.train(catalog_id, n_samples=samples)
    typer.echo(dumps_json(meta))


@app.command("explore")
def explore_cmd(
    catalog_id: str = typer.Argument(...),
    top_k: int = typer.Option(3, "--top-k", "-k"),
    candidates: int = typer.Option(60, "--candidates", "-n"),
):
    result = explore_designs(catalog_id, n_candidates=candidates, top_k=top_k)
    typer.echo(dumps_json(result))


@app.command("copilot")
def copilot_cmd(
    spec: str = typer.Argument(..., help="Natural language design spec"),
    output: Path | None = typer.Option(None, "-o", "--output"),
    no_explore: bool = typer.Option(False, "--no-explore"),
):
    copilot = DesignCopilot()
    result = copilot.propose(spec, run_explore=not no_explore)
    typer.echo(dumps_json({k: v for k, v in result.items() if k != "script"}))
    typer.echo("\n--- generated script ---\n")
    typer.echo(result["script"])
    if output:
        output.mkdir(parents=True, exist_ok=True)
        (output / "copilot_result.json").write_text(dumps_json(result), encoding="utf-8")
        (output / "copilot_script.py").write_text(result["script"])
        record = OpticalSystemRecord.model_validate(result["record"])
        save_record(output / "design.json", record)


@app.command("export")
def export_cmd(
    catalog_id: str = typer.Argument(...),
    path: Path = typer.Option(Path("exports") / "design.opld", "-o"),
):
    adapter = OptilandAdapter()
    lens = adapter.load_catalog(catalog_id)
    adapter.save_file(lens, path)
    spec = design_spec_from_catalog(catalog_id)
    trace = adapter.trace(lens, catalog_id)
    save_record(path.with_suffix(".json"), OpticalSystemRecord(design=spec, trace=trace))
    typer.echo(f"Exported Optiland file: {path}")


@app.command("studio")
def studio_cmd(host: str = "0.0.0.0", port: int = 8765):
    """Run the web studio (FastAPI)."""
    uvicorn.run("apps.studio.api:app", host=host, port=port, reload=False)


@app.command("app")
def app_cmd(
    build: bool = typer.Option(True, "--build/--no-build", help="Rebuild the copyable .app"),
    open_app: bool = typer.Option(True, "--open/--no-open", help="Open the .app after building"),
):
    """Build a copyable macOS OpticaStudio.app (PyInstaller, like OpticMask)."""
    import subprocess

    root = Path(__file__).resolve().parents[1]
    script = root / "apps" / "desktop" / "build_mac.sh"
    app_path = root / "dist" / "OpticaStudio.app"
    if build:
        subprocess.run(["bash", str(script)], check=True)
    if open_app:
        subprocess.run(["open", str(app_path)], check=True)


if __name__ == "__main__":
    app()
