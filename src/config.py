from PyQt6.QtCore import QSettings


class Config:
    # App Settings
    APP_NAME = "MaiVoice"
    VERSION = "2.0.0"

    # Audio Settings
    SAMPLE_RATE = 16000
    CHANNELS = 1

    # Whisper Settings
    # Available: tiny, base, small, medium, large-v3, Systran/faster-distil-whisper-large-v3
    FINAL_MODEL_SIZE = 'Systran/faster-distil-whisper-large-v3'
    LIVE_MODEL_SIZE = 'tiny'  # Ultra-fast for real-time feedback
    DEVICE = "cuda"  # GPU Acceleration
    COMPUTE_TYPE = "float16"  # Optimal for RTX 3070

    # Default Hotkeys
    DEFAULT_HOTKEY_EN = '<ctrl>+<alt>+0'
    DEFAULT_HOTKEY_ES = '<ctrl>+<alt>+9'

    # Active Hotkeys (loaded from QSettings or defaults)
    HOTKEY_EN = DEFAULT_HOTKEY_EN
    HOTKEY_ES = DEFAULT_HOTKEY_ES

    # Model Keep-Alive
    MODEL_TIMEOUT = 30  # Seconds before unloading idle model

    # UI Settings
    FONT_FAMILY = "Sans"  # Generic alias; resolves to system default on Linux
    THEME_COLOR = "#6C5CE7"
    RECORDING_COLOR = "#FF4444"

    # Safety
    MAX_MEMORY_MB = 6144  # Increased for Large model

    @classmethod
    def load(cls):
        """Load hotkey settings from QSettings."""
        settings = QSettings(cls.APP_NAME, cls.APP_NAME)
        cls.HOTKEY_EN = settings.value("hotkey_en", cls.DEFAULT_HOTKEY_EN)
        cls.HOTKEY_ES = settings.value("hotkey_es", cls.DEFAULT_HOTKEY_ES)

    @classmethod
    def save(cls):
        """Save hotkey settings to QSettings."""
        settings = QSettings(cls.APP_NAME, cls.APP_NAME)
        settings.setValue("hotkey_en", cls.HOTKEY_EN)
        settings.setValue("hotkey_es", cls.HOTKEY_ES)
        settings.sync()
