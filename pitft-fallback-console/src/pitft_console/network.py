"""Root network agent for saved Wi-Fi and fallback access-point modes."""

from __future__ import annotations

import logging
import signal
import subprocess
import time
from dataclasses import dataclass
from typing import Sequence

from .config import Settings, load_settings
from .state import atomic_write_json, consume_command, wifi_qr_payload
from .usb_host import UsbHostDiagnostics


LOG = logging.getLogger("pitft-network")


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


class NetworkManager:
    def __init__(self, settings: Settings):
        self.settings = settings

    def run(self, args: Sequence[str], timeout: float = 15) -> CommandResult:
        command = ["nmcli", *args]
        visible = list(command)
        for index, value in enumerate(visible[:-1]):
            if value.endswith("security.psk"):
                visible[index + 1] = "<redacted>"
        LOG.debug("Running: %s", " ".join(visible))
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return CommandResult(result.returncode, result.stdout.strip(), result.stderr.strip())
        except (OSError, subprocess.TimeoutExpired) as error:
            return CommandResult(124, "", str(error))

    def connection_names(self) -> set[str]:
        result = self.run(["-g", "NAME", "connection", "show"])
        return set(result.stdout.splitlines()) if result.returncode == 0 else set()

    def ensure_hotspot_profile(self) -> None:
        name = self.settings.hotspot_connection
        interface = self.settings.wifi_interface
        if name not in self.connection_names():
            result = self.run(
                [
                    "connection", "add", "type", "wifi", "ifname", interface,
                    "con-name", name, "autoconnect", "no", "ssid", self.settings.ap_ssid,
                ]
            )
            if result.returncode != 0:
                raise RuntimeError(f"Unable to create hotspot profile: {result.stderr}")

        result = self.run(
            [
                "connection", "modify", name,
                "connection.autoconnect", "no",
                "802-11-wireless.mode", "ap",
                "802-11-wireless.band", "bg",
                "802-11-wireless.ssid", self.settings.ap_ssid,
                "802-11-wireless-security.key-mgmt", "wpa-psk",
                "802-11-wireless-security.psk", self.settings.ap_password,
                "ipv4.method", "shared",
                "ipv4.addresses", self.settings.ap_address,
                "ipv6.method", "disabled",
            ]
        )
        if result.returncode != 0:
            raise RuntimeError(f"Unable to configure hotspot profile: {result.stderr}")

    def active_connection(self) -> str:
        result = self.run(
            ["-g", "GENERAL.CONNECTION", "device", "show", self.settings.wifi_interface],
            timeout=5,
        )
        if result.returncode != 0 or result.stdout in {"", "--"}:
            return ""
        return result.stdout.splitlines()[0]

    def interface_ip(self) -> str:
        result = self.run(
            ["-g", "IP4.ADDRESS", "device", "show", self.settings.wifi_interface],
            timeout=5,
        )
        if result.returncode != 0 or not result.stdout:
            return ""
        return result.stdout.splitlines()[0].split("/", 1)[0]

    def start_hotspot(self) -> CommandResult:
        return self.run(
            ["--wait", "20", "connection", "up", self.settings.hotspot_connection],
            timeout=25,
        )

    def stop_hotspot(self) -> CommandResult:
        if self.active_connection() != self.settings.hotspot_connection:
            return CommandResult(0, "already inactive", "")
        return self.run(
            ["--wait", "10", "connection", "down", self.settings.hotspot_connection],
            timeout=15,
        )

    def request_saved_wifi(self) -> None:
        self.stop_hotspot()
        self.run(["device", "set", self.settings.wifi_interface, "autoconnect", "yes"])
        self.run(["device", "wifi", "rescan", "ifname", self.settings.wifi_interface], timeout=12)

    def client_count(self) -> int:
        try:
            wireless = subprocess.run(
                ["iw", "dev", self.settings.wifi_interface, "station", "dump"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            associated = sum(
                1 for line in wireless.stdout.splitlines() if line.startswith("Station ")
            )
            if associated:
                return associated
        except (OSError, subprocess.TimeoutExpired):
            pass

        try:
            result = subprocess.run(
                ["ip", "neigh", "show", "dev", self.settings.wifi_interface],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return 0
        return sum(
            1
            for line in result.stdout.splitlines()
            if "lladdr" in line and not any(state in line for state in ("FAILED", "INCOMPLETE"))
        )


class FallbackAgent:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.nm = NetworkManager(settings)
        self.running = True
        self.search_deadline = time.monotonic() + settings.fallback_timeout
        self.last_state: dict = {}
        self.usb = UsbHostDiagnostics(settings.usb_interface, settings.usb_host_address,
                                      settings.usb_diagnostics_interval, settings.usb_host_agent_port)

    def publish(self, mode: str, progress: int, message: str, **extra) -> None:
        payload = {
            "mode": mode,
            "progress": max(0, min(100, int(progress))),
            "message": message,
            "updated_at": time.time(),
            "ap_ssid": self.settings.ap_ssid,
            "ap_password": self.settings.ap_password,
            "ap_ip": self.settings.ap_ip,
            "qr_payload": wifi_qr_payload(self.settings.ap_ssid, self.settings.ap_password),
            "usb_host": self.usb.collect(),
            **extra,
        }
        if payload != self.last_state:
            atomic_write_json(self.settings.state_path, payload)
            self.last_state = payload

    def retry_wifi(self) -> None:
        self.publish("searching", 10, "Scanning saved Wi-Fi")
        self.nm.request_saved_wifi()
        self.search_deadline = time.monotonic() + self.settings.fallback_timeout

    def start_hotspot(self) -> None:
        self.publish("starting_ap", 60, "Starting recovery AP")
        result = self.nm.start_hotspot()
        if result.returncode != 0:
            LOG.error("Hotspot activation failed: %s", result.stderr)
            self.publish("error", 0, "Fallback AP failed", error=result.stderr[-120:])
            self.search_deadline = time.monotonic() + 10

    def handle_command(self, command: str) -> None:
        LOG.info("Command: %s", command)
        if command == "enable_ap":
            self.start_hotspot()
        elif command in {"disable_ap", "retry_wifi"}:
            self.retry_wifi()
        elif command == "poweroff":
            self.publish("powering_off", 100, "Safe shutdown")
            subprocess.Popen(["systemctl", "poweroff"])
            self.running = False
        elif command == "refresh_usb":
            self.usb.invalidate()
        else:
            LOG.warning("Ignoring unknown command: %s", command)

    def tick(self) -> None:
        command = consume_command(self.settings.command_path)
        if command:
            self.handle_command(command)
            if not self.running:
                return

        active = self.nm.active_connection()
        if active == self.settings.hotspot_connection:
            clients = self.nm.client_count()
            self.publish(
                "ap_connected" if clients else "ap_waiting",
                100 if clients else 82,
                "SSH ready" if clients else "Scan QR to connect",
                connection=active,
                ip=self.settings.ap_ip,
                clients=clients,
            )
            return

        if active:
            self.publish(
                "wifi_connected",
                100,
                "Saved Wi-Fi connected",
                connection=active,
                ip=self.nm.interface_ip(),
                clients=0,
            )
            self.search_deadline = time.monotonic() + self.settings.fallback_timeout
            return

        remaining = max(0.0, self.search_deadline - time.monotonic())
        elapsed_fraction = 1 - (remaining / self.settings.fallback_timeout)
        progress = 10 + int(max(0.0, min(1.0, elapsed_fraction)) * 35)
        self.publish("searching", progress, "Scanning saved Wi-Fi", clients=0)

        if remaining <= 0:
            if self.settings.auto_fallback:
                self.start_hotspot()
            else:
                self.publish("offline", 0, "No saved Wi-Fi found", clients=0)
                self.search_deadline = time.monotonic() + self.settings.fallback_timeout

    def run(self) -> None:
        self.publish("initializing", 5, "Preparing NetworkManager")
        self.nm.ensure_hotspot_profile()
        self.retry_wifi()
        while self.running:
            try:
                self.tick()
            except Exception:
                LOG.exception("Network agent iteration failed")
                self.publish("error", 0, "Network agent error")
            time.sleep(self.settings.state_poll_interval)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()
    agent = FallbackAgent(settings)

    def stop(_signum, _frame):
        agent.running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    agent.run()


if __name__ == "__main__":
    main()
