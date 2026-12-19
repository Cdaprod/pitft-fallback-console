"""Mini PiTFT display, QR, progress, and two-button controller."""

from __future__ import annotations

import logging
import signal
import time
from typing import Iterable

import board
import digitalio
from PIL import Image, ImageDraw, ImageFont
from adafruit_rgb_display import st7789

from .actions import AP_MODES, ButtonAction, lower_hold_action, lower_tap_action
from .boot import BOOT_FPS, BOOT_MIN_SECONDS, BootAnimation
from .buttons import DebouncedButton
from .config import Settings, load_settings
from .metrics import hostname, system_lines, uptime_text
from .screensaver import WaveScreensaver
from .state import publish_command, read_json


LOG = logging.getLogger("pitft-display")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
PAGES = ("system", "network", "usb")
AP_QR_LOCK_MODES = {"starting_ap", "ap_waiting"}


class ConsoleDisplay:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.running = True
        self.page_index = 0
        self.last_network_mode = ""
        self.presentation = "active"
        self.last_interaction = time.monotonic()
        self.screensaver_started = 0.0
        self.render_due = 0.0
        self.ap_show_credentials = False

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
        self.screensaver = WaveScreensaver()
        self.boot_animation = BootAnimation(self.title_font, self.small_font)
        self.boot_started = time.monotonic()
        self.boot_active = not self.settings.state_path.exists()
        if self.boot_active:
            self.boot_animation.render(self.image, 0.0)
            self.draw = ImageDraw.Draw(self.image)
            self.flush()

        self.chord_active = False
        self.chord_started = 0.0
        self.shutdown_sent = False
        self.lower_started = 0.0
        self.lower_long_sent = False
        self.upper_wake_consumed = False
        self.lower_wake_consumed = False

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
            if self.ap_show_credentials:
                self.render_ap_credentials(state)
            else:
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

    def render_ap_credentials(self, state: dict) -> None:
        self.clear()
        self.draw_text_lines((
            "SSH READY" if state.get("mode") == "ap_connected" else "FALLBACK AP",
            f"SSID: {state.get('ap_ssid', '--')}",
            f"PASS: {state.get('ap_password', '--')}",
            f"SSH: {state.get('ap_ip', '10.42.0.1')}",
            f"Clients: {state.get('clients', 0)}",
        ))
        self.flush()

    def render_usb_status(self, state: dict) -> None:
        usb = state.get("usb_host") if isinstance(state.get("usb_host"), dict) else {}
        self.clear()
        self.draw_text_lines((
            "USB HOST",
            f"Link: {usb.get('operstate', 'waiting')}",
            f"Pi: {usb.get('local_address') or '--'}",
            f"Host: {usb.get('host_address') or '--'}",
            f"RTT: {usb.get('latency_ms') or '--'} ms",
        ))
        self.flush()

    def render_qr_page(self, state: dict) -> None:
        # Lazy import keeps the first hardware frame fast.
        import qrcode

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
        elif page == "network":
            self.render_network_status(state)
        else:
            self.render_usb_status(state)

    def wake(self, now: float) -> bool:
        if self.presentation == "active":
            return False
        self.presentation = "active"
        self.backlight.value = True
        self.last_interaction = now
        self.render_due = 0.0
        return True

    def enter_screensaver(self, now: float) -> None:
        if self.settings.screensaver_enabled:
            self.presentation = "screensaver"
            self.screensaver_started = now
            self.backlight.value = True
            self.render_due = 0.0

    def execute_action(self, action: ButtonAction, now: float, state: dict) -> None:
        if action.name == "toggle_ap_view":
            self.ap_show_credentials = not self.ap_show_credentials
            self.page_index = PAGES.index("network")
            self.render_due = 0.0
            return
        if action.name == "screensaver":
            self.enter_screensaver(now)
            return
        messages = {
            "show_ssh": ("SSH READY", f"ssh {state.get('ip', '--')}", "#40FF40"),
            "enable_ap": ("STARTING AP", "Preparing recovery Wi-Fi", "#FFFF00"),
            "retry_wifi": ("RETRYING WI-FI", "Fallback AP will pause", "#FFFF00"),
            "refresh_usb": ("TESTING USB", "Refreshing host link", "#409CFF"),
            "toggle_usb_details": ("USB HOST", "Host diagnostics", "#409CFF"),
        }
        title, subtitle, color = messages[action.name]
        self.render_message(title, subtitle, color)
        self.last_interaction = now
        self.render_due = now + 1.5
        if action.command:
            publish_command(self.settings.command_path, action.command)

    def handle_buttons(self, now: float, state: dict) -> None:
        upper_event = self.upper.update(now)
        lower_event = self.lower.update(now)

        if upper_event == "down":
            self.upper_wake_consumed = self.wake(now)
            self.last_interaction = now
        if lower_event == "down":
            self.lower_started = now
            self.lower_long_sent = False
            self.lower_wake_consumed = self.wake(now)
            self.last_interaction = now

        if self.upper.pressed and self.lower.pressed:
            if not self.chord_active:
                self.chord_active = True
                self.chord_started = now
                self.shutdown_sent = False
                self.wake(now)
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

        mode = str(state.get("mode", "initializing"))
        if self.lower.pressed and not self.lower_long_sent and not self.lower_wake_consumed and now - self.lower_started >= self.settings.button_hold_seconds:
            self.lower_long_sent = True
            self.execute_action(lower_hold_action(mode, PAGES[self.page_index]), now, state)

        if upper_event == "up":
            if not self.upper_wake_consumed:
                self.page_index = (self.page_index + 1) % len(PAGES)
                self.render_due = 0.0
            self.upper_wake_consumed = False

        if lower_event == "up":
            if not self.lower_long_sent and not self.lower_wake_consumed:
                self.execute_action(lower_tap_action(mode, PAGES[self.page_index]), now, state)
            self.lower_wake_consumed = False

    def update_idle(self, now: float, mode: str) -> None:
        if mode in AP_QR_LOCK_MODES:
            self.wake(now)
            self.last_interaction = now
        elif self.presentation == "active" and self.settings.screensaver_enabled and now - self.last_interaction >= self.settings.screensaver_timeout:
            self.enter_screensaver(now)
        elif self.presentation == "screensaver" and self.settings.backlight_timeout > 0 and now - self.screensaver_started >= self.settings.backlight_timeout:
            self.presentation = "off"
            self.backlight.value = False

    def run(self) -> None:
        while self.running:
            now = time.monotonic()
            if self.boot_active:
                elapsed = now - self.boot_started
                if self.settings.state_path.exists() and elapsed >= BOOT_MIN_SECONDS:
                    self.boot_active = False
                    self.render_due = 0.0
                else:
                    if now >= self.render_due:
                        self.boot_animation.render(self.image, elapsed)
                        self.draw = ImageDraw.Draw(self.image)
                        self.flush()
                        self.render_due = now + 1.0 / BOOT_FPS
                    time.sleep(0.02)
                    continue
            state = read_json(
                self.settings.state_path,
                {"mode": "initializing", "progress": 5, "message": "Starting network agent"},
            )
            self.handle_buttons(now, state)
            mode = str(state.get("mode", ""))

            if mode in AP_MODES and self.last_network_mode not in AP_MODES:
                self.page_index = PAGES.index("network")
                self.wake(now)
                self.render_due = 0.0
            self.last_network_mode = mode
            self.update_idle(now, mode)

            if self.presentation == "active" and now >= self.render_due and not self.shutdown_sent:
                self.render(state)
                self.render_due = now + 1.0
            elif self.presentation == "screensaver" and now >= self.render_due:
                self.screensaver.render(self.image, now, mode)
                self.draw = ImageDraw.Draw(self.image)
                self.flush()
                self.render_due = now + 1.0 / self.settings.screensaver_fps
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
