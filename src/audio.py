import threading
import logging
import numpy as np
import sounddevice as sd
from PyQt6.QtCore import pyqtSignal, QObject
from src.config import Config
from typing import Optional, List

# Configure logging
logger = logging.getLogger(__name__)


class AudioRecorder(QObject):
    """
    Handles audio recording using sounddevice.
    Emits signals for finished recording, amplitude updates, and waveform data.
    """

    finished = pyqtSignal(object, float)  # Emits (numpy_array, duration_seconds)
    amplitude_update = pyqtSignal(float)
    waveform_update = pyqtSignal(object)  # Emits numpy array for visualizer

    def __init__(self):
        super().__init__()
        self.recording = False
        self.audio_data: List[np.ndarray] = []
        self.stream: Optional[sd.InputStream] = None
        self.lock = threading.Lock()

    def start_recording(self):
        """Starts the audio input stream."""
        self.recording = True
        self.audio_data = []
        try:
            self.stream = sd.InputStream(
                callback=self.callback,
                channels=Config.CHANNELS,
                samplerate=Config.SAMPLE_RATE,
            )
            self.stream.start()
            logger.info("Audio stream started.")
        except Exception as e:
            logger.error(f"Failed to start audio stream: {e}")

    def stop_recording(self):
        """Stops the audio stream and returns the recording data."""
        self.recording = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            logger.info("Audio stream stopped.")

        with self.lock:
            if not self.audio_data:
                return
            audio_np = np.concatenate(self.audio_data, axis=0).flatten()

        duration = len(audio_np) / Config.SAMPLE_RATE
        self.finished.emit(audio_np, duration)

    def get_current_audio(self) -> Optional[np.ndarray]:
        """Returns the current audio buffer as a numpy array."""
        with self.lock:
            if not self.audio_data:
                return None
            return np.concatenate(self.audio_data, axis=0)

    def callback(self, indata: np.ndarray, frames: int, time, status: sd.CallbackFlags):
        """Callback for sounddevice input stream."""
        if status:
            logger.warning(f"Audio callback status: {status}")

        if self.recording:
            data = indata.copy()
            with self.lock:
                self.audio_data.append(data)

            # Calculate amplitude
            amplitude = np.linalg.norm(data) * 10
            self.amplitude_update.emit(amplitude)

            # Emit raw data for waveform (downsample for performance)
            downsample_factor = 10
            downsampled = data[::downsample_factor].flatten()
            self.waveform_update.emit(downsampled)


def _play_tone(freq, duration=0.2, volume=0.1, attack=0.02, release=0.05):
    """Helper to generate and play a gentle sine wave tone with full ADSR to prevent clicking."""
    try:
        fs = 44100
        total_samples = int(fs * duration)
        t = np.linspace(0, duration, total_samples, False)

        # Envelope Generation
        envelope = np.ones(total_samples)

        # Attack (Linear fade in)
        attack_samples = int(attack * fs)
        if attack_samples > 0:
            envelope[:attack_samples] = np.linspace(0, 1, attack_samples)

        # Release (Linear fade out at the very end)
        release_samples = int(release * fs)
        if release_samples > 0 and release_samples < total_samples:
            envelope[-release_samples:] = np.linspace(1, 0, release_samples)

        # Pure Sine
        audio = np.sin(2 * np.pi * freq * t) * envelope * volume

        sd.play(audio.astype(np.float32), fs)
        sd.wait()
    except Exception:
        logger.exception("Failed to play tone")
        pass


def play_start_sound():
    """Gentle rising major triad (C4 -> E4 -> G4)."""

    def _sequence():
        # Overlap slightly by keeping duration short but release long
        _play_tone(261.63, 0.2, 0.1, release=0.1)  # C4
        _play_tone(329.63, 0.2, 0.1, release=0.1)  # E4
        _play_tone(392.00, 0.3, 0.1, release=0.15)  # G4

    threading.Thread(target=_sequence).start()


def play_stop_sound():
    """Gentle falling major triad (G4 -> E4 -> C4)."""

    def _sequence():
        _play_tone(392.00, 0.2, 0.1, release=0.1)  # G4
        _play_tone(329.63, 0.2, 0.1, release=0.1)  # E4
        _play_tone(261.63, 0.3, 0.1, release=0.15)  # C4

    threading.Thread(target=_sequence).start()


def play_success_sound():
    """Short, soft 'bubble' pop."""

    def _sound():
        try:
            fs = 44100
            duration = 0.15
            t = np.linspace(0, duration, int(fs * duration), False)

            # Sine sweep (Bubble effect): 800Hz -> 400Hz
            freq = np.linspace(800, 400, len(t))
            phase = 2 * np.pi * np.cumsum(freq) / fs

            # Bell curve envelope
            envelope = np.sin(np.pi * t / duration)

            audio = np.sin(phase) * envelope * 0.15
            sd.play(audio.astype(np.float32), fs)
        except Exception:
            logger.exception("Failed to play success sound")
            pass

    threading.Thread(target=_sound).start()
