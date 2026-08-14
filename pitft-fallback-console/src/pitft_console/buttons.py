"""Active-low button debouncing."""

from __future__ import annotations

import time


class DebouncedButton:
    def __init__(self, pin, debounce_seconds: float = 0.05):
        self.pin = pin
        self.debounce_seconds = debounce_seconds
        now = time.monotonic()
        self.raw_pressed = not pin.value
        self.pressed = self.raw_pressed
        self.changed_at = now

    def update(self, now: float) -> str | None:
        current = not self.pin.value
        if current != self.raw_pressed:
            self.raw_pressed = current
            self.changed_at = now
        if current != self.pressed and now - self.changed_at >= self.debounce_seconds:
            self.pressed = current
            return "down" if current else "up"
        return None
