# Optica AI

AI-assisted optical simulation and design built on [Optiland](https://github.com/optiland/optiland) (ray tracing, optimization) and [Prysm](https://prysm.readthedocs.io/) (PSF/MTF). Ray tracing is the source of truth; ML layers rank candidates and parse natural-language specs.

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

# Web studio
optica studio --port 8765
# Then open http://localhost:8765 in your browser (run the command without a trailing comment)
```

## Layout

- `optical_core/` — canonical schema, catalog, merit orchestration
- `adapters/optiland/` — Optiland trace/optimize/export
- `adapters/prysm/` — PSF/MTF from traced wavefront
- `ml/` — surrogate model, design exploration, copilot
- `optica_cli/` — CLI entry point
- `apps/studio/` — FastAPI + minimal web UI
- `validation/` — golden lens baselines and compatibility matrix
- `tests/` — regression and integration tests

## Trust model

Every AI suggestion is re-traced with Optiland before display. Surrogate scores are for ranking only; release metrics use full ray trace.
