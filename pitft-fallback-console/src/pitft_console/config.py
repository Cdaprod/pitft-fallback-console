"""Configuration loading and validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_CONFIG_PATH = Path("/etc/pitft-console/pitft-console.env")
DEFAULT_RUNTIME_DIR = Path("/run/pitft-console")


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


@dataclass(frozen=True)
class Settings:
    wifi_interface: str = "wlan0"
    hotspot_connection: str = "pitft-fallback"
    ap_ssid: str = "CDA-RPI-ZW2"
    ap_password: str = ""
    ap_address: str = "10.42.0.1/24"
    auto_fallback: bool = True
    fallback_timeout: float = 30.0
    state_poll_interval: float = 1.0
    display_baudrate: int = 24_000_000
    display_rotation: int = 90
    screensaver_enabled: bool = True
    screensaver_timeout: float = 60.0
    screensaver_fps: float = 8.0
    backlight_timeout: float = 300.0
    button_hold_seconds: float = 2.0
    usb_interface: str = "usb0"
    usb_host_address: str = ""
    usb_diagnostics_interval: float = 5.0
    usb_host_agent_port: int = 8765
    runtime_dir: Path = DEFAULT_RUNTIME_DIR

    @property
    def ap_ip(self) -> str:
        return self.ap_address.split("/", 1)[0]

    @property
    def state_path(self) -> Path:
        return self.runtime_dir / "state.json"

    @property
    def command_path(self) -> Path:
        return self.runtime_dir / "command.json"

    def validate(self) -> None:
        if not self.wifi_interface:
            raise ValueError("WIFI_INTERFACE cannot be empty")
        if not self.ap_ssid or len(self.ap_ssid.encode("utf-8")) > 32:
            raise ValueError("AP_SSID must contain 1 to 32 bytes")
        if not 8 <= len(self.ap_password) <= 63:
            raise ValueError("AP_PASSWORD must contain 8 to 63 characters")
        if self.display_rotation not in {0, 90, 180, 270}:
            raise ValueError("DISPLAY_ROTATION must be 0, 90, 180, or 270")
        if self.fallback_timeout < 5:
            raise ValueError("FALLBACK_TIMEOUT must be at least 5 seconds")
        if self.screensaver_timeout < 5:
            raise ValueError("SCREENSAVER_TIMEOUT must be at least 5 seconds")
        if not 1 <= self.screensaver_fps <= 20:
            raise ValueError("SCREENSAVER_FPS must be between 1 and 20")
        if self.backlight_timeout < 0:
            raise ValueError("BACKLIGHT_TIMEOUT cannot be negative")
        if not 0.5 <= self.button_hold_seconds <= 10:
            raise ValueError("BUTTON_HOLD_SECONDS must be between 0.5 and 10")
        if not self.usb_interface:
            raise ValueError("USB_INTERFACE cannot be empty")
        if self.usb_diagnostics_interval < 1:
            raise ValueError("USB_DIAGNOSTICS_INTERVAL must be at least 1 second")
        if not 0 <= self.usb_host_agent_port <= 65535:
            raise ValueError("USB_HOST_AGENT_PORT must be between 0 and 65535")


def load_settings(path: Path = DEFAULT_CONFIG_PATH) -> Settings:
    values = _read_env(path)
    settings = Settings(
        wifi_interface=values.get("WIFI_INTERFACE", "wlan0"),
        hotspot_connection=values.get("HOTSPOT_CONNECTION", "pitft-fallback"),
        ap_ssid=values.get("AP_SSID", "CDA-RPI-ZW2"),
        ap_password=values.get("AP_PASSWORD", ""),
        ap_address=values.get("AP_ADDRESS", "10.42.0.1/24"),
        auto_fallback=_parse_bool(values.get("AUTO_FALLBACK", "true")),
        fallback_timeout=float(values.get("FALLBACK_TIMEOUT", "30")),
        state_poll_interval=float(values.get("STATE_POLL_INTERVAL", "1.0")),
        display_baudrate=int(values.get("DISPLAY_BAUDRATE", "24000000")),
        display_rotation=int(values.get("DISPLAY_ROTATION", "90")),
        screensaver_enabled=_parse_bool(values.get("SCREENSAVER_ENABLED", "true")),
        screensaver_timeout=float(values.get("SCREENSAVER_TIMEOUT", "60")),
        screensaver_fps=float(values.get("SCREENSAVER_FPS", "8")),
        backlight_timeout=float(values.get("BACKLIGHT_TIMEOUT", "300")),
        button_hold_seconds=float(values.get("BUTTON_HOLD_SECONDS", "2")),
        usb_interface=values.get("USB_INTERFACE", "usb0"),
        usb_host_address=values.get("USB_HOST_ADDRESS", ""),
        usb_diagnostics_interval=float(values.get("USB_DIAGNOSTICS_INTERVAL", "5")),
        usb_host_agent_port=int(values.get("USB_HOST_AGENT_PORT", "8765")),
    )
    settings.validate()
    return settings
