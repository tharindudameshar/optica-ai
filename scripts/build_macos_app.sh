#!/usr/bin/env bash
# Build a double-clickable macOS .app for Optica Studio.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP_NAME="Optica Studio"
APP_DIR="${1:-$ROOT/$APP_NAME.app}"
CONTENTS="$APP_DIR/Contents"
MACOS="$CONTENTS/MacOS"
RESOURCES="$CONTENTS/Resources"
ICON_PNG="$ROOT/apps/desktop/icon.png"
PYTHON="$ROOT/.venv/bin/python"
if [[ ! -e "$PYTHON" ]]; then
  echo "Create the project venv first: python3 -m venv .venv && pip install -e ." >&2
  exit 1
fi
# Resolve through symlinks to a real interpreter
PYTHON="$("$PYTHON" -c 'import sys; print(sys.executable)')"

rm -rf "$APP_DIR"
mkdir -p "$MACOS" "$RESOURCES"

# Convert PNG → .icns if possible
if [[ -f "$ICON_PNG" ]] && command -v sips >/dev/null && command -v iconutil >/dev/null; then
  ICONSET="$RESOURCES/AppIcon.iconset"
  mkdir -p "$ICONSET"
  for size in 16 32 64 128 256 512 1024; do
    sips -z "$size" "$size" "$ICON_PNG" --out "$ICONSET/icon_${size}x${size}.png" >/dev/null
  done
  sips -z 32 32 "$ICON_PNG" --out "$ICONSET/icon_16x16@2x.png" >/dev/null
  sips -z 64 64 "$ICON_PNG" --out "$ICONSET/icon_32x32@2x.png" >/dev/null
  sips -z 256 256 "$ICON_PNG" --out "$ICONSET/icon_128x128@2x.png" >/dev/null
  sips -z 512 512 "$ICON_PNG" --out "$ICONSET/icon_256x256@2x.png" >/dev/null
  sips -z 1024 1024 "$ICON_PNG" --out "$ICONSET/icon_512x512@2x.png" >/dev/null
  iconutil -c icns "$ICONSET" -o "$RESOURCES/AppIcon.icns"
  rm -rf "$ICONSET"
fi

cat > "$CONTENTS/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>Optica Studio</string>
  <key>CFBundleExecutable</key>
  <string>OpticaStudio</string>
  <key>CFBundleIconFile</key>
  <string>AppIcon</string>
  <key>CFBundleIdentifier</key>
  <string>ai.optica.studio</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>Optica Studio</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>0.2.0</string>
  <key>CFBundleVersion</key>
  <string>0.2.0</string>
  <key>LSMinimumSystemVersion</key>
  <string>13.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>LSUIElement</key>
  <false/>
</dict>
</plist>
EOF

cat > "$MACOS/OpticaStudio" <<EOF
#!/bin/bash
export OPTICA_PROJECT_ROOT="$ROOT"
export PATH="$ROOT/.venv/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export MPLCONFIGDIR="$ROOT/.mplconfig"
mkdir -p "\$MPLCONFIGDIR"
cd "$ROOT"
exec "$PYTHON" "$ROOT/apps/desktop/run_app.py"
EOF
chmod +x "$MACOS/OpticaStudio"

# Finder shows .app as an application; touch so Launch Services picks it up
/usr/bin/touch "$APP_DIR"
if command -v osascript >/dev/null; then
  /usr/bin/osascript -e "tell application \"Finder\" to update POSIX file \"$APP_DIR\"" >/dev/null 2>&1 || true
fi

echo "Built: $APP_DIR"
echo "Double-click it, or: open \"$APP_DIR\""
echo "Optional: drag it to /Applications (it still uses this project folder and .venv)."
