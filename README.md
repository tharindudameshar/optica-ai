# Optica AI

AI-assisted optical simulation and design built on [Optiland](https://github.com/optiland/optiland) (ray tracing, optimization) and [Prysm](https://prysm.readthedocs.io/) (PSF/MTF). Ray tracing is the source of truth; ML layers rank candidates and parse natural-language specs.

**Optica Studio** (v0.2) provides a Zemax OpticStudio–inspired workspace: Lens Data Editor, layout/spot/ray fan/MTF/distortion plots, merit function panel, optimize, and `.zmx` import. Full commercial parity (tolerancing UI, CAD, NSCE, etc.) remains on the roadmap — see `validation/compatibility_matrix.md`.

## Quick start

```bash
cd optica-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export MPLCONFIGDIR="$(pwd)/.mplconfig"
mkdir -p .mplconfig

# Trace a catalog lens
optica trace cooke_triplet

# Optimize RMS spot (short run)
optica optimize cooke_triplet --maxiter 5

# Generate report with layout plot
optica report cooke_triplet -o reports/cooke

# Train surrogate and explore perturbations
optica surrogate train cooke_triplet --samples 80
optica explore cooke_triplet --top-k 3

# Copilot from natural language
optica copilot "50mm f/5 cooke style visible lens"

# Web studio (Zemax-style UI: LDE + Layout/Spot/MTF + Optimize)
optica studio --port 8765
# Open http://localhost:8765 — use File → Import .zmx or load a catalog lens

# macOS copyable .app (OpticMask-style — drag to Desktop or Applications)
./apps/desktop/build_mac.sh
open dist/OpticaStudio.app
```

## Layout

- `optical_core/` — canonical schema, catalog, merit orchestration
- `adapters/optiland/` — Optiland trace/optimize/export
- `adapters/prysm/` — PSF/MTF from traced wavefront
- `ml/` — surrogate model, design exploration, copilot
- `optica_cli/` — CLI entry point
- `apps/studio/` — FastAPI + web UI
- `apps/desktop/` — macOS `.app` launcher
- `scripts/build_macos_app.sh` — builds `Optica Studio.app`
- `validation/` — golden lens baselines and compatibility matrix
- `tests/` — regression and integration tests

## Trust model

Every AI suggestion is re-traced with Optiland before display. Surrogate scores are for ranking only; release metrics use full ray trace.
