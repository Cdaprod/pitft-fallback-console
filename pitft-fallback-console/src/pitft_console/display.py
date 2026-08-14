"""Mini PiTFT display, QR, progress, and two-button controller."""

from __future__ import annotations

import logging
import signal
import time
from typing import Iterable

import board
import digitalio
import qrcode
from PIL import Image, ImageDraw, ImageFont
from adafruit_rgb_display import st7789

from .buttons import DebouncedButton
from .config import Settings, load_settings
from .metrics import hostname, system_lines, uptime_text
from .state import publish_command, read_json


LOG = logging.getLogger("pitft-display")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PAGES = ("system", "network")
AP_MODES = {"starting_ap", "ap_waiting", "ap_connected"}


class ConsoleDisplay:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.running = True
        self.page_index = 0
        self.last_network_mode = ""
        self.screen_on = True
        self.render_due = 0.0

        chip_select = digitalio.DigitalInOut(board.CE0)
        data_command = digitalio.DigitalInOut(board.D25)
        self.backlight = digitalio.DigitalInOut(board.D22)
        self.backlight.switch_to_output(value=True)

        self.display = st7789.ST7789(
            board.SPI(),
            cs=chip_select,
            dc=data_command,
            rst=None,
            baudrate=settings.display_baudrate,
            width=135,
            height=240,
            x_offset=53,
            y_offset=40,
        )

        upper_pin = digitalio.DigitalInOut(board.D23)
        lower_pin = digitalio.DigitalInOut(board.D24)
        upper_pin.switch_to_input()
        lower_pin.switch_to_input()
        self.upper = DebouncedButton(upper_pin)
        self.lower = DebouncedButton(lower_pin)

        self.width = self.display.height
        self.height = self.display.width
        self.image = Image.new("RGB", (self.width, self.height), "black")
        self.draw = ImageDraw.Draw(self.image)
        self.font = ImageFont.truetype(FONT_PATH, 19)
        self.small_font = ImageFont.truetype(FONT_PATH, 11)
        self.title_font = ImageFont.truetype(FONT_PATH, 16)

        self.chord_active = False
        self.chord_started = 0.0
        self.shutdown_sent = False
        self.lower_started = 0.0
        self.lower_long_sent = False

    def clear(self) -> None:
        self.draw.rectangle((0, 0, self.width, self.height), fill="black")

    def flush(self) -> None:
        self.display.image(self.image, self.settings.display_rotation)

    def draw_progress(self, progress: int, color: str = "#35E76F") -> None:
        value = max(0, min(100, progress))
        left, top, right, bottom = 3, self.height - 9, self.width - 3, self.height - 3
        self.draw.rectangle((left, top, right, bottom), outline="#3A4654", fill="#11161D")
        fill_right = left + int((right - left) * value / 100)
        if fill_right > left:
            self.draw.rectangle((left, top, fill_right, bottom), fill=color)

    def draw_text_lines(
        self,
        lines: Iterable[str],
        colors: Iterable[str] | None = None,
    ) -> None:
        palette = colors or ("#FFFFFF", "#FFFF00", "#40FF40", "#409CFF", "#FF50FF")
        y = 1
        for text, color in zip(lines, palette):
            self.draw.text((3, y), text, font=self.font, fill=color)
            y += 25

    def render_system(self) -> None:
        self.clear()
        self.draw_text_lines(system_lines())
        self.flush()

    def render_network_status(self, state: dict) -> None:
        self.clear()
        mode = str(state.get("mode", "initializing"))
        progress = int(state.get("progress", 0))
        message = str(state.get("message", "Starting network agent"))
        connection = str(state.get("connection", "--"))
        ip = str(state.get("ip", "--"))

        if mode == "wifi_connected":
            lines = (
                "NETWORK: ONLINE",
                f"SSID: {connection}",
                f"IP: {ip}",
                f"Host: {hostname()}",
                f"Up: {uptime_text()}",
            )
            self.draw_text_lines(lines, ("#40FF40", "#FFFFFF", "#409CFF", "#FFFF00", "#FF50FF"))
            self.draw_progress(100)
            self.flush()
            return

        if mode in AP_MODES and state.get("qr_payload"):
            self.render_qr_page(state)
            return

        self.draw.text((5, 8), "NETWORK RECOVERY", font=self.title_font, fill="#FFFFFF")
        self.draw.text((5, 41), message[:27], font=self.title_font, fill="#FFFF00")
        self.draw.text((5, 67), f"State: {mode}", font=self.small_font, fill="#7FD7FF")
        self.draw.text((5, 83), f"Progress: {progress}%", font=self.small_font, fill="#AAB6C4")
        if state.get("error"):
            self.draw.text((5, 99), str(state["error"])[:34], font=self.small_font, fill="#FF6969")
        self.draw_progress(progress, "#F5B942" if mode == "error" else "#35E76F")
        self.flush()

    def render_qr_page(self, state: dict) -> None:
        self.clear()
        payload = str(state["qr_payload"])
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=1, box_size=1)
        qr.add_data(payload)
        qr.make(fit=True)
        qr_image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        qr_image = qr_image.resize((112, 112), Image.Resampling.NEAREST)
        self.image.paste(qr_image, (126, 2))

        mode = str(state.get("mode", "ap_waiting"))
        ssid = str(state.get("ap_ssid", "PiTFT-Setup"))
        password = str(state.get("ap_password", ""))
        ip = str(state.get("ap_ip", "10.42.0.1"))
        client_count = int(state.get("clients", 0))

        status = "SSH READY" if mode == "ap_connected" else "SCAN TO JOIN"
        status_color = "#40FF40" if mode == "ap_connected" else "#FFFF00"
        self.draw.text((3, 4), status, font=self.title_font, fill=status_color)
        self.draw.text((3, 28), ssid[:18], font=self.small_font, fill="#FFFFFF")
        self.draw.text((3, 45), f"PASS: {password[:16]}", font=self.small_font, fill="#AAB6C4")
        self.draw.text((3, 62), f"SSH: {ip}", font=self.small_font, fill="#409CFF")
        self.draw.text((3, 79), f"Clients: {client_count}", font=self.small_font, fill="#40FF40")
        self.draw.text((3, 96), "Hold B: retry", font=self.small_font, fill="#FF50FF")
        self.draw_progress(int(state.get("progress", 82)))
        self.flush()

    def render_message(self, title: str, subtitle: str, color: str = "#FFFFFF") -> None:
        self.clear()
        self.draw.text((8, 38), title, font=self.title_font, fill=color)
        self.draw.text((8, 67), subtitle, font=self.small_font, fill="#AAB6C4")
        self.flush()

    def render(self, state: dict) -> None:
        page = PAGES[self.page_index]
        if page == "system":
            self.render_system()
        else:
            self.render_network_status(state)

    def wake(self) -> bool:
        if self.screen_on:
            return False
        self.screen_on = True
        self.backlight.value = True
        self.render_due = 0.0
        return True

    def handle_buttons(self, now: float) -> None:
        upper_event = self.upper.update(now)
        lower_event = self.lower.update(now)

        if self.upper.pressed and self.lower.pressed:
            if not self.chord_active:
                self.chord_active = True
                self.chord_started = now
                self.shutdown_sent = False
                if not self.screen_on:
                    self.screen_on = True
                    self.backlight.value = True
            if not self.shutdown_sent and now - self.chord_started >= 3.0:
                self.shutdown_sent = True
                self.render_message("POWERING OFF", "Safe shutdown requested", "#FF6969")
                publish_command(self.settings.command_path, "poweroff")
            return

        if self.chord_active:
            if not self.upper.pressed and not self.lower.pressed:
                self.chord_active = False
                self.shutdown_sent = False
            return

        if lower_event == "down":
            self.lower_started = now
            self.lower_long_sent = False

        if self.lower.pressed and not self.lower_long_sent and now - self.lower_started >= 2.0:
            self.lower_long_sent = True
            if not self.wake():
                self.page_index = PAGES.index("network")
                self.render_message("RETRYING WI-FI", "Fallback AP will pause", "#FFFF00")
                publish_command(self.settings.command_path, "retry_wifi")
                self.render_due = now + 0.5

        if upper_event == "up":
            if not self.wake():
                self.page_index = (self.page_index + 1) % len(PAGES)
                self.render_due = 0.0

        if lower_event == "up" and not self.lower_long_sent:
            if not self.wake():
                self.screen_on = False
                self.backlight.value = False

    def run(self) -> None:
        while self.running:
            now = time.monotonic()
            self.handle_buttons(now)
            state = read_json(
                self.settings.state_path,
                {"mode": "initializing", "progress": 5, "message": "Starting network agent"},
            )
            mode = str(state.get("mode", ""))

            if mode in AP_MODES and self.last_network_mode not in AP_MODES:
                self.page_index = PAGES.index("network")
                self.screen_on = True
                self.backlight.value = True
                self.render_due = 0.0
            self.last_network_mode = mode

            if self.screen_on and now >= self.render_due and not self.shutdown_sent:
                self.render(state)
                self.render_due = now + 1.0
            time.sleep(0.02)

    def stop(self) -> None:
        self.running = False


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    console = ConsoleDisplay(load_settings())

    def stop(_signum, _frame):
        console.stop()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        console.run()
    finally:
        console.clear()
        console.flush()
        console.backlight.value = False


if __name__ == "__main__":
    main()
