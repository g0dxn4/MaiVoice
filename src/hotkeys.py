"""
Global hotkey listener using evdev (works on both X11 and Wayland).
Monitors ALL keyboard devices via select() for reliability.
"""

import logging
import threading
import select
import evdev
from evdev import InputDevice, ecodes
from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

# Extended key map: config hotkey strings -> evdev key code sets
_KEY_MAP = {
    "ctrl": {ecodes.KEY_LEFTCTRL, ecodes.KEY_RIGHTCTRL},
    "alt": {ecodes.KEY_LEFTALT, ecodes.KEY_RIGHTALT},
    "shift": {ecodes.KEY_LEFTSHIFT, ecodes.KEY_RIGHTSHIFT},
    "super": {ecodes.KEY_LEFTMETA, ecodes.KEY_RIGHTMETA},
    # Digits
    "0": {ecodes.KEY_0}, "1": {ecodes.KEY_1}, "2": {ecodes.KEY_2},
    "3": {ecodes.KEY_3}, "4": {ecodes.KEY_4}, "5": {ecodes.KEY_5},
    "6": {ecodes.KEY_6}, "7": {ecodes.KEY_7}, "8": {ecodes.KEY_8},
    "9": {ecodes.KEY_9},
    # Letters a-z
    **{chr(c): {getattr(ecodes, f"KEY_{chr(c).upper()}")}
       for c in range(ord('a'), ord('z') + 1)},
    # F-keys
    **{f"f{n}": {getattr(ecodes, f"KEY_F{n}")} for n in range(1, 13)},
    # Common extras
    "space": {ecodes.KEY_SPACE},
    "tab": {ecodes.KEY_TAB},
    "esc": {ecodes.KEY_ESC},
    "enter": {ecodes.KEY_ENTER},
    "backspace": {ecodes.KEY_BACKSPACE},
    "delete": {ecodes.KEY_DELETE},
    "minus": {ecodes.KEY_MINUS},
    "equal": {ecodes.KEY_EQUAL},
    "grave": {ecodes.KEY_GRAVE},
}


def _parse_hotkey(hotkey_str: str) -> list[set[int]]:
    """Parse '<ctrl>+<alt>+0' into a list of evdev key code sets."""
    parts = hotkey_str.lower().split("+")
    combo = []
    for part in parts:
        key_name = part.strip("<>").strip()
        if key_name in _KEY_MAP:
            combo.append(_KEY_MAP[key_name])
        else:
            logger.warning(f"Unknown key in hotkey: {part}")
    return combo


def _combo_matches(combo: list[set[int]], active_keys: set[int]) -> bool:
    """Check if all parts of a combo are satisfied by the currently active keys."""
    return all(key_set & active_keys for key_set in combo)


def _find_all_keyboards() -> list[InputDevice]:
    """Find all keyboard devices. Filters by key count + letter keys."""
    keyboards = []
    for path in evdev.list_devices():
        try:
            dev = InputDevice(path)
            caps = dev.capabilities()
            key_caps = caps.get(ecodes.EV_KEY, [])
            # Must have letters and modifiers to be a real keyboard
            has_letters = sum(
                1 for k in key_caps if ecodes.KEY_A <= k <= ecodes.KEY_Z
            ) >= 10
            has_ctrl = ecodes.KEY_LEFTCTRL in key_caps
            if has_letters and has_ctrl:
                logger.info(f"Monitoring keyboard: {dev.name} ({dev.path})")
                keyboards.append(dev)
            else:
                dev.close()
        except Exception:
            continue
    return keyboards


class HotkeyListener(QObject):
    """
    Listens for global hotkeys using evdev.
    Emits Qt signals for thread-safe callbacks.
    Monitors ALL keyboards and handles hot-plug.
    """

    hotkey_triggered = pyqtSignal(str)  # Emits the action name (e.g., "en", "es")

    def __init__(self):
        super().__init__()
        self._combos: list[tuple[list[set[int]], str]] = []
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._running = False
        self._rescan_interval = 10  # iterations (seconds) between hot-plug rescans

    def set_hotkeys(self, hotkeys: dict[str, str]):
        """
        Set or update hotkey bindings. Thread-safe.
        Args:
            hotkeys: Mapping of hotkey strings to action names.
                     e.g. {'<ctrl>+<alt>+0': 'en'}
        """
        new_combos = []
        for hotkey_str, action in hotkeys.items():
            combo = _parse_hotkey(hotkey_str)
            if combo:
                new_combos.append((combo, action))
        with self._lock:
            self._combos = new_combos

    def start(self):
        """Start listening in a background thread."""
        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Signal the listener to stop."""
        self._running = False

    def _listen_loop(self):
        devices = _find_all_keyboards()
        if not devices:
            logger.error(
                "No keyboard devices found. "
                "Ensure your user is in the 'input' group: sudo usermod -aG input $USER"
            )
            return

        active_keys: set[int] = set()
        fired: set[int] = set()
        rescan_counter = 0

        try:
            while self._running:
                # Use select with timeout for clean shutdown
                try:
                    readable, _, _ = select.select(devices, [], [], 1.0)
                except (ValueError, OSError):
                    # Device was disconnected, rescan
                    devices = self._recover_devices(devices)
                    active_keys.clear()
                    fired.clear()
                    continue

                rescan_counter += 1
                if rescan_counter >= self._rescan_interval:
                    rescan_counter = 0
                    devices = self._rescan_devices(devices)

                for dev in readable:
                    try:
                        for event in dev.read():
                            if event.type != ecodes.EV_KEY:
                                continue

                            if event.value == 1:  # Key down
                                active_keys.add(event.code)
                                with self._lock:
                                    for i, (combo, action) in enumerate(self._combos):
                                        if i not in fired and _combo_matches(combo, active_keys):
                                            fired.add(i)
                                            self.hotkey_triggered.emit(action)
                            elif event.value == 0:  # Key up
                                active_keys.discard(event.code)
                                with self._lock:
                                    for i, (combo, _) in enumerate(self._combos):
                                        if i in fired and not _combo_matches(combo, active_keys):
                                            fired.discard(i)
                    except OSError:
                        logger.warning(f"Device disconnected: {dev.path}")
                        devices = self._recover_devices(devices)
                        active_keys.clear()
                        fired.clear()
                        break
        finally:
            for dev in devices:
                try:
                    dev.close()
                except Exception:
                    pass

    def _recover_devices(self, old_devices: list[InputDevice]) -> list[InputDevice]:
        """Close broken devices and rescan."""
        for dev in old_devices:
            try:
                dev.close()
            except Exception:
                pass
        new_devices = _find_all_keyboards()
        if not new_devices:
            logger.warning("No keyboards found after disconnect. Will retry...")
        return new_devices

    def _rescan_devices(self, current_devices: list[InputDevice]) -> list[InputDevice]:
        """Check for hot-plugged keyboards without disrupting existing ones."""
        current_paths = {dev.path for dev in current_devices}
        for path in evdev.list_devices():
            if path not in current_paths:
                try:
                    dev = InputDevice(path)
                    caps = dev.capabilities()
                    key_caps = caps.get(ecodes.EV_KEY, [])
                    has_letters = sum(
                        1 for k in key_caps if ecodes.KEY_A <= k <= ecodes.KEY_Z
                    ) >= 10
                    has_ctrl = ecodes.KEY_LEFTCTRL in key_caps
                    if has_letters and has_ctrl:
                        logger.info(
                            f"Hot-plugged keyboard detected: {dev.name} ({dev.path})"
                        )
                        current_devices.append(dev)
                    else:
                        dev.close()
                except Exception:
                    continue
        return current_devices
