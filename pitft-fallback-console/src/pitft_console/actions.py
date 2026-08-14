"""Hardware-independent button action selection."""

from dataclasses import dataclass

AP_MODES = frozenset({"starting_ap", "ap_waiting", "ap_connected"})


@dataclass(frozen=True)
class ButtonAction:
    """An action requested by a completed button gesture."""

    name: str
    command: str | None = None


def lower_tap_action(network_mode: str, page: str) -> ButtonAction:
    """Resolve a GPIO24 tap from the current context."""
    if page == "usb":
        return ButtonAction("refresh_usb", "refresh_usb")
    if network_mode in AP_MODES:
        return ButtonAction("toggle_ap_view")
    if network_mode == "wifi_connected":
        return ButtonAction("show_ssh")
    return ButtonAction("enable_ap", "enable_ap")


def lower_hold_action(network_mode: str, page: str = "system") -> ButtonAction:
    """Resolve a GPIO24 hold from the current context."""
    if page == "usb":
        return ButtonAction("toggle_usb_details")
    if network_mode in AP_MODES:
        return ButtonAction("retry_wifi", "retry_wifi")
    return ButtonAction("screensaver")
