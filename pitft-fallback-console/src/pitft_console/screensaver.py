"""Hardware-independent waveform screensaver rendering."""

from __future__ import annotations

from dataclasses import dataclass
import math

from PIL import Image, ImageDraw


@dataclass(frozen=True)
class Wave:
    """Geometry for one seamless, horizontally scrolling waveform."""

    baseline: float
    amplitude: float
    wavelength: float
    detail: float
    phase: float
    speed: float


WAVES = (
    Wave(28, 12, 120, 2.5, 0.2, 7),
    Wave(68, 14, 96, 3, 1.7, -5),
    Wave(107, 11, 80, 2, 3.1, 9),
)

PALETTES = {
    "connected": ("#20D8F0", "#56E57C", "#A66BFF"),
    "searching": ("#20D8F0", "#F4B942", "#F05BB5"),
    "ap": ("#56E57C", "#438CFF", "#F05BB5"),
    "offline": ("#F05B5B", "#F28C3C", "#F4B942"),
}


def palette_for_mode(mode: str) -> tuple[str, str, str]:
    """Map a network-agent mode to its three waveform colors."""
    if mode == "wifi_connected":
        return PALETTES["connected"]
    if mode in {"starting_ap", "ap_waiting", "ap_connected"}:
        return PALETTES["ap"]
    if mode in {"initializing", "searching", "retrying_wifi"}:
        return PALETTES["searching"]
    return PALETTES["offline"]


class WaveScreensaver:
    """Render three continuous waveform tracks without display hardware."""

    def __init__(self, width: int = 240, height: int = 135, scale: int = 2):
        if width < 1 or height < 1 or scale < 1:
            raise ValueError("width, height, and scale must be positive")
        self.width = width
        self.height = height
        self.scale = scale

    def points(self, wave: Wave, elapsed: float) -> list[tuple[float, float]]:
        """Return viewport points; elapsed time preserves phase between frames."""
        offset = wave.speed * max(0.0, elapsed)
        points = []
        for x in range(self.width):
            virtual_x = x + offset
            primary = math.tau * virtual_x / wave.wavelength + wave.phase
            secondary = primary * 2.37 - wave.phase * 0.5
            y = wave.baseline + wave.amplitude * math.sin(primary)
            y += wave.detail * math.sin(secondary)
            points.append((float(x), y))
        return points

    def render(self, elapsed: float, network_mode: str) -> Image.Image:
        """Render an antialiased RGB frame for the requested network state."""
        size = (self.width * self.scale, self.height * self.scale)
        image = Image.new("RGB", size, "#03050A")
        draw = ImageDraw.Draw(image)
        colors = palette_for_mode(network_mode)
        for wave, color in zip(WAVES, colors):
            points = [
                (round(x * self.scale), round(y * self.scale))
                for x, y in self.points(wave, elapsed)
            ]
            draw.line(points, fill=color, width=2 * self.scale, joint="curve")
        if self.scale == 1:
            return image
        return image.resize((self.width, self.height), Image.Resampling.LANCZOS)
