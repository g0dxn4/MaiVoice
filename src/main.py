import sys
import os
import signal
import subprocess
import psutil
import gc
import logging
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from src.config import Config
from src.hotkeys import HotkeyListener
from src.audio import AudioRecorder, play_success_sound, play_start_sound, play_stop_sound
from src.transcriber import TranscriberWorker
from src.settings import SettingsDialog

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MaiVoiceApp:
    """
    Main application controller for MaiVoice.
    Tray-only app with click-to-record and customizable hotkeys.
    """
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.setApplicationName(Config.APP_NAME)
        self.app.setOrganizationName(Config.APP_NAME)

        # Load persisted settings
        Config.load()

        # Initialize Components
        self.recorder = AudioRecorder()
        self.transcriber = TranscriberWorker(self.recorder)

        # State
        self.is_recording = False
        self.is_ready = False
        self.current_lang = None

        # System Tray
        self._setup_tray()

        # Connect Signals
        self.recorder.finished.connect(self._on_recording_finished)
        self.transcriber.transcription_done.connect(self._on_transcription_done)
        self.transcriber.model_loaded.connect(self._on_model_loaded)

        # Start Transcriber Thread
        self.transcriber.start()

        # Setup Hotkeys
        self.listener = HotkeyListener()
        self._apply_hotkeys()
        self.listener.hotkey_triggered.connect(self._on_hotkey)
        self.listener.start()

        # Memory Monitor
        self.memory_timer = QTimer()
        self.memory_timer.timeout.connect(self._check_memory)
        self.memory_timer.start(5000)  # Check every 5s

    def _setup_tray(self):
        """Initialize the system tray icon and menu."""
        self.tray_icon = QSystemTrayIcon(self.app)
        self._update_tray_icon(recording=False)
        self.tray_icon.setToolTip("MaiVoice — Loading...")

        self.tray_menu = QMenu()

        self.action_en = self.tray_menu.addAction(self._menu_label_en())
        self.action_en.triggered.connect(lambda: self._toggle_recording("en"))

        self.action_es = self.tray_menu.addAction(self._menu_label_es())
        self.action_es.triggered.connect(lambda: self._toggle_recording("es"))

        self.tray_menu.addSeparator()

        settings_action = self.tray_menu.addAction("Settings")
        settings_action.triggered.connect(self._open_settings)

        quit_action = self.tray_menu.addAction("Quit MaiVoice")
        quit_action.triggered.connect(self._quit_app)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.show()

    def _menu_label_en(self) -> str:
        return f"Record English ({self._format_hotkey(Config.HOTKEY_EN)})"

    def _menu_label_es(self) -> str:
        return f"Record Spanish ({self._format_hotkey(Config.HOTKEY_ES)})"

    @staticmethod
    def _format_hotkey(hotkey_str: str) -> str:
        """Convert '<ctrl>+<alt>+0' to 'Ctrl+Alt+0' for display."""
        parts = hotkey_str.split("+")
        formatted = []
        for part in parts:
            key = part.strip("<>").strip()
            formatted.append(key.capitalize())
        return "+".join(formatted)

    def _update_tray_icon(self, recording: bool = False):
        """Generate tray icon: purple 'M' (idle) or red 'R' (recording)."""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        color = Config.RECORDING_COLOR if recording else Config.THEME_COLOR
        painter.setBrush(QColor(color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, 56, 56)

        painter.setPen(QColor("white"))
        font = QFont(Config.FONT_FAMILY, 32, QFont.Weight.Bold)
        painter.setFont(font)
        letter = "R" if recording else "M"
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, letter)

        painter.end()
        self.tray_icon.setIcon(QIcon(pixmap))

    def _update_menu_state(self):
        """Update menu labels and enabled state based on recording state."""
        if self.is_recording:
            if self.current_lang == "en":
                self.action_en.setText("Stop Recording")
                self.action_es.setEnabled(False)
            else:
                self.action_es.setText("Stop Recording")
                self.action_en.setEnabled(False)
        else:
            self.action_en.setText(self._menu_label_en())
            self.action_es.setText(self._menu_label_es())
            self.action_en.setEnabled(self.is_ready)
            self.action_es.setEnabled(self.is_ready)

    def _apply_hotkeys(self):
        """Apply current hotkey bindings to the listener."""
        self.listener.set_hotkeys({
            Config.HOTKEY_EN: "en",
            Config.HOTKEY_ES: "es",
        })

    def _on_hotkey(self, action: str):
        """Handle hotkey signal (thread-safe via Qt signal)."""
        self._toggle_recording(action)

    def _on_model_loaded(self):
        """Callback when transcriber is ready."""
        self.is_ready = True
        self.tray_icon.setToolTip("MaiVoice — Ready")
        self.tray_icon.showMessage(
            Config.APP_NAME,
            "Ready! Use hotkeys or tray menu to record.",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )
        self._update_menu_state()
        logger.info("MaiVoice is ready.")

    def _toggle_recording(self, lang: str):
        """Toggle recording state."""
        if not self.is_ready:
            return

        if self.is_recording:
            if self.current_lang == lang:
                self._stop_recording()
            # If different lang, ignore (can't switch mid-recording)
        else:
            self._start_recording(lang)

    def _start_recording(self, lang: str):
        """Start recording audio."""
        logger.info(f"Started recording ({lang})...")
        self.is_recording = True
        self.current_lang = lang

        play_start_sound()

        self.transcriber.set_language(lang)
        self.recorder.start_recording()

        self._update_tray_icon(recording=True)
        self._update_menu_state()
        self.tray_icon.setToolTip(f"MaiVoice — Recording ({lang.upper()})...")

    def _stop_recording(self):
        """Stop recording and trigger transcription."""
        logger.info("Stopped recording...")
        self.is_recording = False

        play_stop_sound()

        self.recorder.stop_recording()

        self._update_tray_icon(recording=False)
        self._update_menu_state()
        self.tray_icon.setToolTip("MaiVoice — Transcribing...")

    def _on_recording_finished(self, data: object, duration: float):
        """Callback when audio recording is finished."""
        self.transcriber.transcribe_final(data)

    def _on_transcription_done(self, text: str):
        """Callback when transcription is complete."""
        logger.info(f"Final: {text}")
        self.current_lang = None
        self.tray_icon.setToolTip("MaiVoice — Ready")

        if text:
            self._copy_to_clipboard(text + " ")
            logger.info("Copied to clipboard.")
            play_success_sound()

            # Show notification with result
            display = text if len(text) <= 100 else text[:100] + "..."
            self.tray_icon.showMessage(
                "Transcription Complete",
                f"{display}\n\n(Copied to clipboard)",
                QSystemTrayIcon.MessageIcon.Information,
                5000,
            )
        else:
            self.tray_icon.showMessage(
                Config.APP_NAME,
                "No speech detected.",
                QSystemTrayIcon.MessageIcon.Warning,
                3000,
            )

    @staticmethod
    def _copy_to_clipboard(text: str):
        """Copy text to clipboard. Uses wl-copy on Wayland (Qt clipboard
        doesn't persist without window focus), falls back to xclip/Qt."""
        session = os.environ.get("XDG_SESSION_TYPE", "")
        if session == "wayland":
            try:
                result = subprocess.run(
                    ["wl-copy"],
                    input=text.encode(),
                    timeout=5,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if result.returncode == 0:
                    return
                logger.error(f"wl-copy failed (exit code {result.returncode})")
            except FileNotFoundError:
                logger.warning("wl-copy not found, falling back to Qt clipboard")
            except subprocess.TimeoutExpired:
                logger.warning("wl-copy timed out, falling back to Qt clipboard")
        elif session == "x11":
            try:
                result = subprocess.run(
                    ["xclip", "-selection", "clipboard"],
                    input=text.encode(),
                    timeout=5,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if result.returncode == 0:
                    return
            except FileNotFoundError:
                logger.warning("xclip not found, falling back to Qt clipboard")
            except subprocess.TimeoutExpired:
                pass
        QApplication.clipboard().setText(text)

    def _open_settings(self):
        """Open the settings dialog."""
        dialog = SettingsDialog()
        dialog.settings_changed.connect(self._apply_settings)
        dialog.exec()

    def _apply_settings(self):
        """Apply settings after dialog closes."""
        self._apply_hotkeys()
        self._update_menu_state()
        logger.info("Settings applied.")

    def _check_memory(self):
        """Monitor memory usage and trigger GC if limit exceeded."""
        process = psutil.Process()
        mem_mb = process.memory_info().rss / 1024 / 1024
        if mem_mb > Config.MAX_MEMORY_MB:
            logger.warning(f"Memory limit exceeded ({mem_mb:.0f}MB). Cleaning up...")
            gc.collect()

    def _quit_app(self):
        """Cleanly exit the application."""
        self.listener.stop()
        self.transcriber.stop()
        self.tray_icon.hide()
        self.app.quit()

    def run(self):
        """Start the Qt event loop."""
        sys.exit(self.app.exec())


if __name__ == "__main__":
    # Handle Ctrl+C gracefully
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    maivoice = MaiVoiceApp()
    maivoice.run()
