import ctypes
import json
import threading
import time
from pathlib import Path

from pynput import keyboard, mouse
from PySide6.QtCore import Qt, QTimer, Signal, QObject, QStandardPaths
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QLabel,
    QPushButton, QComboBox, QSpinBox, QMessageBox
)

# Windows SendInput constants
INPUT_MOUSE = 0
LEFTDOWN, LEFTUP = 0x0002, 0x0004
RIGHTDOWN, RIGHTUP = 0x0008, 0x0010
MIDDLEDOWN, MIDDLEUP = 0x0020, 0x0040
WHEEL = 0x0800
WHEEL_DELTA = 120
ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_ulong


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long), ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong), ("dwExtraInfo", ULONG_PTR),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", INPUT_UNION)]


def send_mouse(flags, data=0):
    event = INPUT()
    event.type = INPUT_MOUSE
    event.union.mi = MOUSEINPUT(0, 0, data, flags, 0, 0)
    sent = ctypes.windll.user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
    if sent != 1:
        raise ctypes.WinError()


BUTTON_FLAGS = {
    "Left mouse": (LEFTDOWN, LEFTUP),
    "Right mouse": (RIGHTDOWN, RIGHTUP),
    "Middle mouse": (MIDDLEDOWN, MIDDLEUP),
}


class InputBridge(QObject):
    pressed = Signal(str)
    released = Signal(str)


class DragEditWidget(QWidget):
    """F1BER Drag Edit v3 integrated into the NOVA TUNE interface."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.armed = False
        self.trigger_is_down = False
        self.mouse_is_down = False
        self.last_release = 0.0
        self.lock = threading.RLock()
        self.keyboard_listener = None
        self.mouse_listener = None
        self.bridge = InputBridge(self)
        self.bridge.pressed.connect(self.handle_trigger_press)
        self.bridge.released.connect(self.handle_trigger_release)
        self.settings_path = Path(
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
        ) / "f1ber_settings.json"
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings = self.load_settings()
        self.build_ui()
        self.start_listeners()

    def load_settings(self):
        defaults = {
            "trigger_key": "e",
            "mouse_button": "Left mouse",
            "scroll": "No scroll",
            "drag_delay": 4,
            "release_cooldown": 15,
        }
        try:
            return {**defaults, **json.loads(self.settings_path.read_text(encoding="utf-8"))}
        except Exception:
            return defaults

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        status_card = QFrame()
        status_card.setObjectName("panel")
        sv = QVBoxLayout(status_card)
        sv.setContentsMargins(20, 18, 20, 18)
        head = QHBoxLayout()
        label = QLabel("F1BER INPUT ENGINE")
        label.setObjectName("eyebrow")
        self.state_label = QLabel("DISARMED")
        self.state_label.setStyleSheet("color:#FFBD69;font-weight:800;")
        head.addWidget(label)
        head.addStretch()
        head.addWidget(self.state_label)
        sv.addLayout(head)
        self.status_label = QLabel("Save settings, arm the macro, then hold your trigger.")
        self.status_label.setObjectName("bodyText")
        self.status_label.setWordWrap(True)
        sv.addWidget(self.status_label)
        actions = QHBoxLayout()
        arm = QPushButton("ARM")
        arm.setObjectName("primaryButton")
        arm.clicked.connect(self.arm)
        disarm = QPushButton("DISARM")
        disarm.setObjectName("secondaryButton")
        disarm.clicked.connect(self.disarm)
        actions.addWidget(arm)
        actions.addWidget(disarm)
        actions.addStretch()
        emergency = QLabel("ESC = emergency stop")
        emergency.setObjectName("muted")
        actions.addWidget(emergency)
        sv.addLayout(actions)
        root.addWidget(status_card)

        config = QFrame()
        config.setObjectName("panel")
        cv = QVBoxLayout(config)
        cv.setContentsMargins(20, 18, 20, 18)
        heading = QLabel("MACRO SETTINGS")
        heading.setObjectName("sectionTitle")
        cv.addWidget(heading)
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(12)
        self.trigger_combo = QComboBox()
        self.trigger_combo.addItems(["e", "h", "f", "g", "r", "q", "t", "Mouse 4", "Mouse 5"])
        self.button_combo = QComboBox()
        self.button_combo.addItems(list(BUTTON_FLAGS))
        self.scroll_combo = QComboBox()
        self.scroll_combo.addItems(["No scroll", "Scroll down", "Scroll up"])
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 2000)
        self.delay_spin.setSuffix(" ms")
        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(0, 5000)
        self.cooldown_spin.setSuffix(" ms")
        fields = [
            ("Trigger key / mouse side button", self.trigger_combo),
            ("Mouse button to hold", self.button_combo),
            ("Scroll before hold", self.scroll_combo),
            ("Drag delay", self.delay_spin),
            ("Release cooldown", self.cooldown_spin),
        ]
        for row, (name, widget) in enumerate(fields):
            text = QLabel(name)
            text.setObjectName("muted")
            grid.addWidget(text, row, 0)
            grid.addWidget(widget, row, 1)
        cv.addLayout(grid)
        save = QPushButton("SAVE SETTINGS")
        save.setObjectName("secondaryButton")
        save.clicked.connect(self.save_settings)
        cv.addWidget(save, alignment=Qt.AlignmentFlag.AlignRight)
        root.addWidget(config)

        live = QFrame()
        live.setObjectName("panel")
        lv = QVBoxLayout(live)
        lv.setContentsMargins(20, 18, 20, 18)
        title = QLabel("LIVE STATUS")
        title.setObjectName("sectionTitle")
        self.trigger_live = QLabel("Trigger: released")
        self.mouse_live = QLabel("Mouse: released")
        self.trigger_live.setObjectName("bodyText")
        self.mouse_live.setObjectName("bodyText")
        explanation = QLabel(
            "Hold the trigger to hold the selected mouse button. Release the trigger to release it. "
            "No repeated clicking — mouse movement remains under your control."
        )
        explanation.setObjectName("muted")
        explanation.setWordWrap(True)
        lv.addWidget(title)
        lv.addWidget(self.trigger_live)
        lv.addWidget(self.mouse_live)
        lv.addWidget(explanation)
        root.addWidget(live)
        root.addStretch()

        self.trigger_combo.setCurrentText(self.settings["trigger_key"])
        self.button_combo.setCurrentText(self.settings["mouse_button"])
        self.scroll_combo.setCurrentText(self.settings["scroll"])
        self.delay_spin.setValue(int(self.settings["drag_delay"]))
        self.cooldown_spin.setValue(int(self.settings["release_cooldown"]))

    def save_settings(self):
        self.settings = {
            "trigger_key": self.trigger_combo.currentText(),
            "mouse_button": self.button_combo.currentText(),
            "scroll": self.scroll_combo.currentText(),
            "drag_delay": self.delay_spin.value(),
            "release_cooldown": self.cooldown_spin.value(),
        }
        try:
            self.settings_path.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
            self.status_label.setText(f"Settings saved locally: {self.settings_path}")
        except OSError as exc:
            QMessageBox.warning(self, "Could not save settings", str(exc))

    @staticmethod
    def key_name(key):
        if key == keyboard.Key.esc:
            return "esc"
        if getattr(key, "char", None):
            return key.char.lower()
        return str(key).replace("Key.", "").lower()

    def start_listeners(self):
        try:
            self.keyboard_listener = keyboard.Listener(
                on_press=self.on_key_press, on_release=self.on_key_release
            )
            self.mouse_listener = mouse.Listener(on_click=self.on_mouse_click)
            self.keyboard_listener.daemon = True
            self.mouse_listener.daemon = True
            self.keyboard_listener.start()
            self.mouse_listener.start()
        except Exception as exc:
            self.status_label.setText(f"Global input listener could not start: {exc}")

    def on_key_press(self, key):
        name = self.key_name(key)
        if name == "esc":
            self.bridge.pressed.emit("esc")
        else:
            self.bridge.pressed.emit(name)

    def on_key_release(self, key):
        self.bridge.released.emit(self.key_name(key))

    def on_mouse_click(self, x, y, button, pressed):
        name = {mouse.Button.x1: "Mouse 4", mouse.Button.x2: "Mouse 5"}.get(button)
        if name:
            (self.bridge.pressed if pressed else self.bridge.released).emit(name)

    def handle_trigger_press(self, name):
        if name == "esc":
            self.disarm()
            return
        if not self.armed or name.casefold() != self.trigger_combo.currentText().casefold():
            return
        with self.lock:
            if self.trigger_is_down:
                return
            cooldown = self.cooldown_spin.value() / 1000.0
            if time.monotonic() - self.last_release < cooldown:
                return
            self.trigger_is_down = True
        self.trigger_live.setText(f"Trigger {name.upper()}: HELD")
        QTimer.singleShot(self.delay_spin.value(), self.activate_mouse)

    def handle_trigger_release(self, name):
        if name.casefold() != self.trigger_combo.currentText().casefold():
            return
        self.release_mouse()
        self.trigger_live.setText("Trigger: released")

    def activate_mouse(self):
        with self.lock:
            if not self.armed or not self.trigger_is_down or self.mouse_is_down:
                return
            try:
                scroll = self.scroll_combo.currentText()
                if scroll != "No scroll":
                    send_mouse(WHEEL, WHEEL_DELTA if scroll == "Scroll up" else -WHEEL_DELTA)
                down, _ = BUTTON_FLAGS[self.button_combo.currentText()]
                send_mouse(down)
                self.mouse_is_down = True
                self.mouse_live.setText(f"Mouse: {self.button_combo.currentText().upper()} HELD")
            except Exception as exc:
                self.disarm()
                QMessageBox.critical(self, "Input error", f"Mouse input failed: {exc}")

    def release_mouse(self):
        with self.lock:
            was_down = self.mouse_is_down
            self.trigger_is_down = False
            self.mouse_is_down = False
            if was_down:
                self.last_release = time.monotonic()
        if was_down:
            try:
                _, up = BUTTON_FLAGS[self.button_combo.currentText()]
                send_mouse(up)
            except Exception:
                pass
        self.mouse_live.setText("Mouse: released")

    def arm(self):
        self.save_settings()
        self.armed = True
        self.state_label.setText("ARMED")
        self.state_label.setStyleSheet("color:#53D69A;font-weight:800;")
        self.status_label.setText(
            f"Armed — hold {self.trigger_combo.currentText()} to hold {self.button_combo.currentText()}."
        )

    def disarm(self):
        self.armed = False
        self.release_mouse()
        self.state_label.setText("DISARMED")
        self.state_label.setStyleSheet("color:#FFBD69;font-weight:800;")
        self.status_label.setText("Disarmed — all held mouse inputs released.")
        self.trigger_live.setText("Trigger: released")

    def shutdown(self):
        self.disarm()
        for listener in (self.keyboard_listener, self.mouse_listener):
            try:
                if listener:
                    listener.stop()
            except Exception:
                pass
