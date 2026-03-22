#!/usr/bin/env python3
"""System-wide OCR snip tool for Linux.

Flow:
1) User triggers hotkey.
2) Screen region selector opens.
3) Selected region is OCR'd.
4) Result is copied to clipboard and printed.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image
import pytesseract


def run_cmd(cmd: list[str], capture_output: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        check=False,
        text=True,
        capture_output=capture_output,
    )


def has_cmd(name: str) -> bool:
    return shutil.which(name) is not None


def wait_for_file(file_path: Path, timeout_s: float = 2.0) -> bool:
    """Wait briefly because some screenshot tools write output asynchronously."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if file_path.exists() and file_path.stat().st_size > 0:
            return True
        time.sleep(0.05)
    return file_path.exists() and file_path.stat().st_size > 0


def take_partial_screenshot(output_file: Path) -> tuple[bool, str]:
    """Try available screenshot backends until one succeeds.

    Returns:
        (success, message)
    """
    errors: list[str] = []

    # Wayland-friendly path (grim + slurp)
    if has_cmd('grim') and has_cmd('slurp'):
        region = run_cmd(['slurp'], capture_output=True)
        if region.returncode == 0 and region.stdout.strip():
            shot = run_cmd(
                ['grim', '-g', region.stdout.strip(), str(output_file)],
                capture_output=True,
            )
            if shot.returncode == 0 and wait_for_file(output_file):
                return True, 'Capture succeeded with grim+slurp.'
            errors.append(f"grim failed: {(shot.stderr or '').strip() or 'no stderr'}")
        else:
            errors.append('slurp selection cancelled or failed')

    # GNOME (X11/Wayland depending on setup)
    if has_cmd('gnome-screenshot'):
        shot = run_cmd(
            ['gnome-screenshot', '-a', '-f', str(output_file)],
            capture_output=True,
        )
        if shot.returncode == 0 and wait_for_file(output_file):
            return True, 'Capture succeeded with gnome-screenshot.'
        errors.append(f"gnome-screenshot failed: {(shot.stderr or '').strip() or 'no stderr'}")

    # Flameshot fallback
    if has_cmd('flameshot'):
        shot = run_cmd(['flameshot', 'gui', '-p', str(output_file)], capture_output=True)
        if shot.returncode == 0 and wait_for_file(output_file):
            return True, 'Capture succeeded with flameshot.'
        errors.append(f"flameshot failed: {(shot.stderr or '').strip() or 'no stderr'}")

    # KDE Spectacle fallback
    if has_cmd('spectacle'):
        shot = run_cmd(['spectacle', '-brno', str(output_file)], capture_output=True)
        if shot.returncode == 0 and wait_for_file(output_file):
            return True, 'Capture succeeded with spectacle.'
        errors.append(f"spectacle failed: {(shot.stderr or '').strip() or 'no stderr'}")

    # X11 fallback (maim + slop)
    if has_cmd('maim'):
        shot = run_cmd(['maim', '-s', str(output_file)], capture_output=True)
        if shot.returncode == 0 and wait_for_file(output_file):
            return True, 'Capture succeeded with maim.'
        errors.append(f"maim failed: {(shot.stderr or '').strip() or 'no stderr'}")

    if not errors:
        return (
            False,
            'No supported screenshot tool found. Install one: grim+slurp, gnome-screenshot, flameshot, spectacle, or maim.',
        )

    return False, '; '.join(errors)


def copy_to_clipboard(text: str) -> bool:
    if has_cmd('wl-copy'):
        proc = subprocess.Popen(['wl-copy'], stdin=subprocess.PIPE, text=True)
        proc.communicate(text)
        return proc.returncode == 0

    if has_cmd('xclip'):
        proc = subprocess.Popen(
            ['xclip', '-selection', 'clipboard'], stdin=subprocess.PIPE, text=True
        )
        proc.communicate(text)
        return proc.returncode == 0

    if has_cmd('xsel'):
        proc = subprocess.Popen(['xsel', '--clipboard', '--input'], stdin=subprocess.PIPE, text=True)
        proc.communicate(text)
        return proc.returncode == 0

    return False


def notify(title: str, message: str) -> None:
    if has_cmd('notify-send'):
        run_cmd(['notify-send', title, message])


def main() -> int:
    try:
        with tempfile.TemporaryDirectory(prefix='ocr-snip-') as tmp_dir:
            img_path = Path(tmp_dir) / 'capture.png'

            captured, capture_message = take_partial_screenshot(img_path)
            if not captured:
                notify('OCR Snip', 'Capture failed. See terminal/log output.')
                print(f'Capture failed: {capture_message}', file=sys.stderr)
                return 1

            image = Image.open(img_path)
            text = pytesseract.image_to_string(image).strip()

            if not text:
                notify('OCR Snip', 'No text detected.')
                return 2

            copied = copy_to_clipboard(text)
            if copied:
                notify('OCR Snip', 'Text copied to clipboard.')
            else:
                notify('OCR Snip', 'Text extracted (clipboard tool not found).')

            print(text)
            return 0

    except pytesseract.TesseractNotFoundError:
        print('Tesseract not found. Install package: tesseract-ocr', file=sys.stderr)
        return 3
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'OCR snip failed: {exc}', file=sys.stderr)
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
