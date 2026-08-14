"""Atomic runtime state and command exchange."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any


def atomic_write_json(path: Path, payload: dict[str, Any], mode: int = 0o640) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(payload, separators=(",", ":"), sort_keys=True),
        encoding="utf-8",
    )
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def read_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else (default or {})
    except (OSError, json.JSONDecodeError):
        return default or {}


def publish_command(path: Path, command: str) -> None:
    atomic_write_json(
        path,
        {"command": command, "created_at": time.time(), "pid": os.getpid()},
        mode=0o660,
    )


def consume_command(path: Path, max_age: float = 30.0) -> str | None:
    payload = read_json(path)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        return None

    command = payload.get("command")
    created_at = payload.get("created_at", 0)
    if not isinstance(command, str):
        return None
    if not isinstance(created_at, (int, float)) or time.time() - created_at > max_age:
        return None
    return command


def escape_wifi_qr(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    for character in (";", ",", ":", '"'):
        escaped = escaped.replace(character, f"\\{character}")
    return escaped


def wifi_qr_payload(ssid: str, password: str) -> str:
    return (
        "WIFI:T:WPA;"
        f"S:{escape_wifi_qr(ssid)};"
        f"P:{escape_wifi_qr(password)};"
        "H:false;;"
    )
