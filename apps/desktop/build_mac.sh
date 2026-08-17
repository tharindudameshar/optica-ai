#!/usr/bin/env bash
# Build a copyable Mac OpticaStudio.app (same flow as OpticMask).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

echo "==> Ensuring Python desktop deps"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -e .
pip install -q -r apps/desktop/requirements-desktop.txt

ICON_PNG="$ROOT/apps/desktop/icon.png"
ICON_ICNS="$ROOT/apps/desktop/AppIcon.icns"
if [[ -f "$ICON_PNG" ]] && command -v sips >/dev/null && command -v iconutil >/dev/null; then
  ICONSET="$ROOT/apps/desktop/AppIcon.iconset"
  rm -rf "$ICONSET"
  mkdir -p "$ICONSET"
  sips -z 16 16 "$ICON_PNG" --out "$ICONSET/icon_16x16.png" >/dev/null
  sips -z 32 32 "$ICON_PNG" --out "$ICONSET/icon_16x16@2x.png" >/dev/null
  sips -z 32 32 "$ICON_PNG" --out "$ICONSET/icon_32x32.png" >/dev/null
  sips -z 64 64 "$ICON_PNG" --out "$ICONSET/icon_32x32@2x.png" >/dev/null
  sips -z 128 128 "$ICON_PNG" --out "$ICONSET/icon_128x128.png" >/dev/null
  sips -z 256 256 "$ICON_PNG" --out "$ICONSET/icon_128x128@2x.png" >/dev/null
  sips -z 256 256 "$ICON_PNG" --out "$ICONSET/icon_256x256.png" >/dev/null
  sips -z 512 512 "$ICON_PNG" --out "$ICONSET/icon_256x256@2x.png" >/dev/null
  sips -z 512 512 "$ICON_PNG" --out "$ICONSET/icon_512x512.png" >/dev/null
  sips -z 1024 1024 "$ICON_PNG" --out "$ICONSET/icon_512x512@2x.png" >/dev/null
  iconutil -c icns "$ICONSET" -o "$ICON_ICNS"
  rm -rf "$ICONSET"
fi

echo "==> PyInstaller → dist/OpticaStudio.app"
rm -rf build dist
pyinstaller apps/desktop/optica.spec --noconfirm --clean

APP="$ROOT/dist/OpticaStudio.app"
if [[ -d "$APP" ]]; then
  echo ""
  echo "Built: $APP"
  echo "Run:   open \"$APP\""
  echo "Copy OpticaStudio.app to Desktop, /Applications, or zip it — no project folder needed."
else
  echo "Build failed — OpticaStudio.app not found" >&2
  exit 1
fi
