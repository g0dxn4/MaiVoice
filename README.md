# 🎙️ MaiVoice
> **The High-Performance, Local AI Dictation Tool for Linux.**

MaiVoice is a sleek, privacy-focused voice-to-text utility powered by **Faster-Whisper**. It runs entirely on your machine, using the state-of-the-art `faster-distil-whisper-large-v3` model to deliver instant, accurate transcriptions directly to your clipboard.

## ✨ Features

- **🚀 Smart Performance**: Implements a "Keep-Alive" strategy. The AI model stays loaded for 30 seconds after use for instant subsequent dictations, then unloads to free up your GPU.
- **📋 Clipboard-First Workflow**: Transcribed text is automatically copied to your clipboard. Just paste (`Ctrl+V`) wherever you need it.
- **🔒 100% Local & Private**: No data leaves your machine. Powered by OpenAI's Whisper running locally.
- **🔔 Gentle Sound Design**: Features custom synthesized ADSR audio notifications (soft chimes and pops) that are pleasant to hear all day.
- **👻 Hidden Mode**: Toggle the UI with a hotkey and rely entirely on audio cues for a distraction-free experience.
- **🖥️ System Tray Integration**: Runs quietly in the background with a system tray icon for quick controls.

## 🚀 Quick Start

1.  **Run the launcher**:
    ```bash
    ./run.sh
    ```
    *First run will download the AI model (~3GB).*

2.  **Dictate**:
    - **`Ctrl + Alt + 0`**: Start/Stop **English** Dictation
    - **`Ctrl + Alt + 9`**: Start/Stop **Spanish** Dictation
    - **`Ctrl + Alt + H`**: Show/Hide the UI Overlay

3.  **Paste**:
    - Once you hear the "pop" sound, your text is ready. Press `Ctrl+V` to paste it.

## ⚙️ Configuration

Settings can be tweaked in `src/config.py`:

- **Model**: Defaults to `Systran/faster-distil-whisper-large-v3` (6x faster than standard Large).
- **Timeout**: `MODEL_TIMEOUT` (Default: 30s) controls how long the model stays in VRAM.
- **Hotkeys**: Customize global shortcuts.

## 🔧 Requirements

- Linux (Pop!_OS / Ubuntu / Debian)
- `xdotool` (for window focus management)
- `ffmpeg` (for audio processing)
- Python 3.10+
- NVIDIA GPU (Recommended for best performance)

## 📄 License

Distributed under the MIT License.
