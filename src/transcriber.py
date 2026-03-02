import logging
import time
import threading
import numpy as np
from faster_whisper import WhisperModel
from PyQt6.QtCore import pyqtSignal, QThread
from src.config import Config
from typing import Optional
import gc

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class TranscriberWorker(QThread):
    """
    Background worker for handling Whisper transcription.
    Caches the loaded model and reuses it for subsequent dictations.
    Unloads after MODEL_TIMEOUT seconds of inactivity.
    """

    transcription_done = pyqtSignal(str)
    model_loaded = pyqtSignal()

    def __init__(self, recorder):
        super().__init__()
        self.recorder = recorder
        self.pending_audio_data: Optional[np.ndarray] = None
        self.is_loading = True
        self.language = "en"
        self._stop_flag = False

        # Model keep-alive state
        self._cached_model: Optional[WhisperModel] = None
        self._cached_device: Optional[str] = None
        self._last_use_time: float = 0.0
        self._model_lock = threading.Lock()

        # Cached GPU probe result (None = not yet checked)
        self._gpu_available: Optional[bool] = None

        # Thread signaling: wakes the run loop when work is queued
        self._wake_event = threading.Event()

    def set_language(self, lang: str):
        """Sets the language for transcription ('en' or 'es')."""
        self.language = lang

    def check_gpu_available(self) -> bool:
        """Tests if GPU is available and working. Result is cached."""
        if Config.DEVICE != "cuda":
            return False
        if self._gpu_available is not None:
            return self._gpu_available
        try:
            import ctypes
            ctypes.CDLL("libcudnn_ops.so.9")
            self._gpu_available = True
        except Exception:
            self._gpu_available = False
        return self._gpu_available

    def run(self):
        """Main thread loop — sleeps until woken by transcribe_final() or timeout."""
        self.is_loading = False
        self.model_loaded.emit()

        while not self._stop_flag:
            # Wait for work or check model timeout every 1s
            self._wake_event.wait(timeout=1.0)
            self._wake_event.clear()

            # Check for final transcription task
            if self.pending_audio_data is not None:
                data = self.pending_audio_data
                self.pending_audio_data = None
                self._perform_final_transcription(data)

            # Check if cached model should be unloaded
            self._check_model_timeout()

    def transcribe_final(self, audio_data: np.ndarray):
        """Queues audio data for final, high-accuracy transcription."""
        self.pending_audio_data = audio_data
        self._wake_event.set()

    def stop(self):
        """Stops the transcriber thread and releases cached model."""
        self._stop_flag = True
        self._wake_event.set()
        self._unload_model()

    def _get_or_load_model(self, device: str, compute_type: str) -> WhisperModel:
        """Returns the cached model, reloading only if needed."""
        with self._model_lock:
            if self._cached_model is not None and self._cached_device == device:
                logger.info("Reusing cached model.")
                self._last_use_time = time.monotonic()
                return self._cached_model

            # Device changed or no cached model — (re)load
            self._unload_model_unlocked()

            logger.info(
                f"Loading Final Model ({Config.FINAL_MODEL_SIZE}) on {device}..."
            )
            model = WhisperModel(
                Config.FINAL_MODEL_SIZE, device=device, compute_type=compute_type
            )

            self._cached_model = model
            self._cached_device = device
            self._last_use_time = time.monotonic()
            return model

    def _check_model_timeout(self):
        """Unloads the model if it has been idle longer than MODEL_TIMEOUT."""
        with self._model_lock:
            if self._cached_model is None:
                return
            idle = time.monotonic() - self._last_use_time
            if idle >= Config.MODEL_TIMEOUT:
                logger.info(
                    f"Model timeout ({idle:.0f}s idle). Unloading to free resources."
                )
                self._unload_model_unlocked()

    def _unload_model(self):
        """Thread-safe model unload."""
        with self._model_lock:
            self._unload_model_unlocked()

    def _unload_model_unlocked(self):
        """Unloads model (caller must hold _model_lock)."""
        if self._cached_model is not None:
            del self._cached_model
            self._cached_model = None
            self._cached_device = None
            gc.collect()

    def _perform_final_transcription(self, audio_data: np.ndarray):
        """Executes the final transcription, reusing the cached model when possible."""
        logger.info("Starting final transcription...")

        try:
            # Determine device
            use_gpu = self.check_gpu_available()
            device = "cuda" if use_gpu else "cpu"
            compute_type = "float16" if use_gpu else "int8"

            model = self._get_or_load_model(device, compute_type)

            # Transcribe
            logger.info("Transcribing...")
            segments, _ = model.transcribe(
                audio_data, beam_size=1, language=self.language, vad_filter=True
            )
            text = " ".join([s.text for s in segments]).strip()
            self.transcription_done.emit(text)

        except Exception as e:
            logger.exception(f"Final transcription error: {e}")
            self.transcription_done.emit("")
            # Discard potentially corrupted model so next attempt reloads fresh
            self._unload_model()
            # Reset GPU probe so it re-checks next time
            self._gpu_available = None
