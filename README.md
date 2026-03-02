# MaiVoice

**Local AI voice dictation for Linux — lives in your system tray.**

MaiVoice is a privacy-focused speech-to-text tool powered by [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper). It runs entirely on your machine using the `faster-distil-whisper-large-v3` model with GPU acceleration for near-instant transcriptions.

## Features

- **Tray-only** — no floating overlay, just a system tray icon with right-click menu
- **Global hotkeys** — evdev-based, works on both X11 and Wayland
- **Customizable keybinds** — change hotkeys via Settings dialog, persisted across restarts
- **Clipboard-first** — transcriptions go straight to your clipboard (`wl-copy` on Wayland)
- **Desktop notifications** — shows transcription results as system notifications
- **Model keep-alive** — GPU model stays loaded for 30s for instant back-to-back dictations, then auto-unloads
- **Sound feedback** — synthesized audio cues for start, stop, and completion
- **100% local** — no data leaves your machine

## Quick Start

```bash
# Install system dependencies
./install-deps.sh

# Launch
./run.sh
```

First run downloads the AI model (~3GB).

## Usage

**Hotkeys** (defaults):
- `Ctrl+Alt+0` — Record/Stop English
- `Ctrl+Alt+9` — Record/Stop Spanish

**Tray menu** (right-click the icon):
- Record English / Record Spanish
- Settings (change hotkeys)
- Quit

**Workflow**: Press hotkey → speak → press hotkey again → hear the pop → `Ctrl+V` to paste.

The tray icon shows a purple **M** when idle and a red **R** when recording.

## Requirements

- Linux (Ubuntu / Pop!_OS / Debian)
- Python 3.10+
- NVIDIA GPU (recommended — falls back to CPU)
- `ffmpeg`, `libportaudio2`
- `wl-clipboard` (Wayland) or `xclip` (X11)
- User must be in the `input` group for global hotkeys:
  ```bash
  sudo usermod -aG input $USER
  # Log out and back in
  ```

## Configuration

Hotkeys are configurable via the Settings dialog (tray menu → Settings).

Other settings in `src/config.py`:
- `FINAL_MODEL_SIZE` — Whisper model (default: `Systran/faster-distil-whisper-large-v3`)
- `MODEL_TIMEOUT` — seconds before unloading idle model (default: 30)
- `DEVICE` / `COMPUTE_TYPE` — GPU settings (default: `cuda` / `float16`)

## License

MIT
