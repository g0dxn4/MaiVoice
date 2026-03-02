"""
Settings dialog for MaiVoice hotkey configuration.
"""

import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QPushButton, QKeySequenceEdit, QGroupBox, QFormLayout,
)
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QKeySequence
from src.config import Config

logger = logging.getLogger(__name__)

# Map Qt modifier names to config-style names
_QT_MOD_TO_CONFIG = {
    "Ctrl": "<ctrl>",
    "Alt": "<alt>",
    "Shift": "<shift>",
    "Meta": "<super>",
}

# Reverse map for display
_CONFIG_MOD_TO_QT = {v: k for k, v in _QT_MOD_TO_CONFIG.items()}


def hotkey_to_qkeysequence(hotkey_str: str) -> QKeySequence:
    """Convert config hotkey string '<ctrl>+<alt>+0' to QKeySequence."""
    parts = hotkey_str.split("+")
    qt_parts = []
    for part in parts:
        part = part.strip()
        if part in _CONFIG_MOD_TO_QT:
            qt_parts.append(_CONFIG_MOD_TO_QT[part])
        else:
            # Strip angle brackets for plain keys
            key = part.strip("<>").upper()
            qt_parts.append(key)
    return QKeySequence("+".join(qt_parts))


def qkeysequence_to_hotkey(seq: QKeySequence) -> str:
    """Convert QKeySequence back to config-style hotkey string '<ctrl>+<alt>+0'."""
    text = seq.toString()  # e.g. "Ctrl+Alt+0"
    if not text:
        return ""
    parts = text.split("+")
    config_parts = []
    for part in parts:
        part = part.strip()
        if part in _QT_MOD_TO_CONFIG:
            config_parts.append(_QT_MOD_TO_CONFIG[part])
        else:
            config_parts.append(part.lower())
    return "+".join(config_parts)


class SettingsDialog(QDialog):
    """Settings dialog for configuring MaiVoice hotkeys."""

    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MaiVoice Settings")
        self.setMinimumWidth(400)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # Hotkeys group
        hotkey_group = QGroupBox("Hotkeys")
        form = QFormLayout()

        self.en_edit = QKeySequenceEdit()
        self.en_edit.setKeySequence(hotkey_to_qkeysequence(Config.HOTKEY_EN))
        form.addRow("Record English:", self.en_edit)

        self.es_edit = QKeySequenceEdit()
        self.es_edit.setKeySequence(hotkey_to_qkeysequence(Config.HOTKEY_ES))
        form.addRow("Record Spanish:", self.es_edit)

        hotkey_group.setLayout(form)
        layout.addWidget(hotkey_group)

        # Buttons
        button_layout = QHBoxLayout()

        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self._reset_defaults)
        button_layout.addWidget(reset_btn)

        button_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)

        ok_btn = QPushButton("OK")
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self._accept)
        button_layout.addWidget(ok_btn)

        layout.addLayout(button_layout)

    def _reset_defaults(self):
        """Reset hotkey fields to defaults."""
        self.en_edit.setKeySequence(hotkey_to_qkeysequence(Config.DEFAULT_HOTKEY_EN))
        self.es_edit.setKeySequence(hotkey_to_qkeysequence(Config.DEFAULT_HOTKEY_ES))

    def _accept(self):
        """Save settings and close."""
        en_seq = self.en_edit.keySequence()
        es_seq = self.es_edit.keySequence()

        en_hotkey = qkeysequence_to_hotkey(en_seq)
        es_hotkey = qkeysequence_to_hotkey(es_seq)

        if en_hotkey:
            Config.HOTKEY_EN = en_hotkey
        if es_hotkey:
            Config.HOTKEY_ES = es_hotkey

        Config.save()
        self.settings_changed.emit()
        self.accept()
