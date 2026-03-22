#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
PYTHON_BIN="$WORKSPACE_ROOT/python_env/bin/python"
TARGET_BIN="$HOME/.local/bin/ocr-snip"

mkdir -p "$HOME/.local/bin"

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "Python env not found at: $PYTHON_BIN" >&2
  echo "Expected workspace venv in python_env/." >&2
  exit 1
fi

"$PYTHON_BIN" -m pip install -r "$SCRIPT_DIR/requirements.txt"

cat > "$TARGET_BIN" <<EOF
#!/usr/bin/env bash
exec "$PYTHON_BIN" "$SCRIPT_DIR/ocr_snip.py"
EOF
chmod +x "$TARGET_BIN"

echo "Installed launcher: $TARGET_BIN"

echo "If needed, install system packages (Ubuntu/Debian):"
echo "  sudo apt update"
echo "  sudo apt install -y tesseract-ocr gnome-screenshot xclip libnotify-bin"
echo "  # Or Wayland capture stack"
echo "  sudo apt install -y grim slurp wl-clipboard"

if ! command -v grim >/dev/null 2>&1 \
  && ! command -v gnome-screenshot >/dev/null 2>&1 \
  && ! command -v flameshot >/dev/null 2>&1 \
  && ! command -v spectacle >/dev/null 2>&1 \
  && ! command -v maim >/dev/null 2>&1; then
  echo
  echo "Warning: no screenshot backend found. Install at least one backend listed above."
fi

echo
if command -v gsettings >/dev/null 2>&1; then
  KEY_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/"
  LIST=$(gsettings get org.gnome.settings-daemon.plugins.media-keys custom-keybindings)

  if [[ "$LIST" == "@as []" || "$LIST" == "[]" ]]; then
    NEW_LIST="['$KEY_PATH']"
  elif [[ "$LIST" == *"$KEY_PATH"* ]]; then
    NEW_LIST="$LIST"
  else
    NEW_LIST="${LIST%]} , '$KEY_PATH']"
    NEW_LIST="${NEW_LIST//,]/]}"
    NEW_LIST="${NEW_LIST//  / }"
  fi

  gsettings set org.gnome.settings-daemon.plugins.media-keys custom-keybindings "$NEW_LIST"
  gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$KEY_PATH name "OCR Snip"
  gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$KEY_PATH command "$TARGET_BIN"
  gsettings set org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$KEY_PATH binding "<Super><Shift>z"

  echo "GNOME shortcut set: Super+Shift+Z -> OCR Snip"
else
  echo "gsettings not found. Please set shortcut manually to command: $TARGET_BIN"
fi
