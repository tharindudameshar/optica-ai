# Desktop (Mac) — OpticMask-style

## Native window (from this repo)

```bash
source .venv/bin/activate
pip install -r apps/desktop/requirements-desktop.txt
python apps/desktop/run_app.py
```

## Copyable `.app`

```bash
chmod +x apps/desktop/build_mac.sh
./apps/desktop/build_mac.sh
open dist/OpticaStudio.app
```

Output: `dist/OpticaStudio.app` — drag to Desktop or `/Applications`. It is self-contained (Python + Optiland bundled). You do **not** need the project folder after copying.

**Notes**
- Unsigned: first open via right-click → Open (Gatekeeper).
- First launch can take 15–30 seconds.
