"""Read-only installation diagnostics."""

from __future__ import annotations

import grp
import os
import shutil
import subprocess
from pathlib import Path

from .config import DEFAULT_CONFIG_PATH, load_settings
from .state import read_json


def status(label: str, ok: bool, detail: str = "") -> None:
    marker = "OK" if ok else "FAIL"
    suffix = f" — {detail}" if detail else ""
    print(f"[{marker:4}] {label}{suffix}")


def main() -> None:
    print("PiTFT fallback console diagnostics\n")
    status("SPI device", Path("/dev/spidev0.0").exists(), "/dev/spidev0.0")
    status("NetworkManager CLI", shutil.which("nmcli") is not None)
    status("SSH client/server command", shutil.which("ssh") is not None)
    status("Configuration", DEFAULT_CONFIG_PATH.exists(), str(DEFAULT_CONFIG_PATH))
    try:
        grp.getgrnam("pitft-console")
        status("Runtime group", True, "pitft-console")
    except KeyError:
        status("Runtime group", False, "pitft-console")

    if DEFAULT_CONFIG_PATH.exists():
        try:
            settings = load_settings()
            status("Configuration validation", True)
            state = read_json(settings.state_path)
            status("Network state", bool(state), str(state.get("mode", "missing")))
        except Exception as error:
            status("Configuration validation", False, str(error))

    for unit in ("pitft-network.service", "pitft-display.service", "ssh.service"):
        result = subprocess.run(
            ["systemctl", "is-active", unit], capture_output=True, text=True, check=False
        )
        status(unit, result.stdout.strip() == "active", result.stdout.strip() or "unknown")

    groups = {grp.getgrgid(group_id).gr_name for group_id in os.getgroups()}
    status("Current shell SPI group", "spi" in groups)
    status("Current shell GPIO group", "gpio" in groups)


if __name__ == "__main__":
    main()
