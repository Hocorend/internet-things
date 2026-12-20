import os
import threading

from gpiozero import Button, Device, PWMLED
from gpiozero.pins.mock import MockFactory, MockPin, MockPWMPin

from config import BLINK_INTERVAL, BUTTON_PIN, CHASE_STEP, LED_PINS

MODES = ("off", "on", "blink", "chase")
IDLE_WAIT = 3600


def _is_raspberry_pi() -> bool:
    try:
        with open("/proc/device-tree/model") as model:
            return "raspberry pi" in model.read().lower()
    except OSError:
        return False


class Garland:
    def __init__(self) -> None:
        if os.environ.get("GARLAND_MOCK") == "1" or not _is_raspberry_pi():
            Device.pin_factory = MockFactory(pin_class=MockPWMPin)
        self.leds = [PWMLED(pin) for pin in LED_PINS]
        self.emulator = isinstance(self.leds[0].pin, MockPin)
        self.button = Button(BUTTON_PIN)
        self.button.when_pressed = self.toggle
        self._mode = "off"
        self._last_mode = "on"
        self._lock = threading.Lock()
        self._wake = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            raise ValueError(f"Неизвестный режим {mode!r}. Доступные: {', '.join(MODES)}")
        with self._lock:
            if mode != "off":
                self._last_mode = mode
            self._mode = mode
        self._wake.set()

    def toggle(self) -> None:
        with self._lock:
            mode = "off" if self._mode != "off" else self._last_mode
        self.set_mode(mode)

    def state(self) -> dict:
        with self._lock:
            mode = self._mode
        return {
            "mode": mode,
            "is_on": mode != "off",
            "emulator": self.emulator,
            "pins": list(LED_PINS),
            "button_pin": BUTTON_PIN,
            "modes": list(MODES),
        }

    def _current_mode(self) -> str:
        with self._lock:
            return self._mode

    def _run(self) -> None:
        while True:
            mode = self._current_mode()
            if mode == "off":
                self._all(0)
                self._sleep(IDLE_WAIT, mode)
            elif mode == "on":
                self._all(1)
                self._sleep(IDLE_WAIT, mode)
            elif mode == "blink":
                self._all(1)
                if self._sleep(BLINK_INTERVAL, mode):
                    continue
                self._all(0)
                self._sleep(BLINK_INTERVAL, mode)
            elif mode == "chase":
                for led in self.leds:
                    led.value = 1
                    if self._sleep(CHASE_STEP, mode):
                        break
                    led.value = 0

    def _all(self, value: float) -> None:
        for led in self.leds:
            led.value = value

    def _sleep(self, seconds: float, mode: str) -> bool:
        self._wake.wait(seconds)
        self._wake.clear()
        return self._current_mode() != mode
