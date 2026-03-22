# System-wide OCR Snip (Linux)

Use a global shortcut (`Super+Shift+Z`) to select a screen region and convert it to text.

## What happens

1. Press `Super+Shift+Z`.
2. Drag to select a screen region.
3. OCR runs with Tesseract.
4. Text is copied to clipboard and also printed to stdout.

## Install

Run from this folder:

```bash
bash setup_linux.sh
```

The setup script will:
- install Python requirements into workspace venv
- create launcher at `~/.local/bin/ocr-snip`
- register GNOME custom shortcut for `Super+Shift+Z` if `gsettings` exists

## System dependencies

At least one screenshot backend:
- `grim` + `slurp` (Wayland)
- or `gnome-screenshot`
- or `flameshot`

OCR/clipboard/notification dependencies:
- `tesseract-ocr`
- `xclip` (X11 clipboard) or `wl-copy` (Wayland clipboard)
- `libnotify-bin` (for `notify-send`)

Example (Ubuntu/Debian):

```bash
sudo apt update
sudo apt install -y tesseract-ocr gnome-screenshot xclip libnotify-bin
```

## Notes

- If your desktop environment is not GNOME, set a custom global shortcut manually to command:
  `~/.local/bin/ocr-snip`
- If no text is detected, a desktop notification is shown.
