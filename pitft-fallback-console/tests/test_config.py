import tempfile
import unittest
from pathlib import Path

from pitft_console.config import load_settings


class ConfigTests(unittest.TestCase):
    def test_loads_and_validates_settings(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.env"
            path.write_text(
                "\n".join(
                    (
                        "WIFI_INTERFACE=wlan0",
                        "HOTSPOT_CONNECTION=pitft-fallback",
                        "AP_SSID=CDA-RPI-ZW2",
                        "AP_PASSWORD=0123456789abcdef",
                        "AP_ADDRESS=10.42.0.1/24",
                        "AUTO_FALLBACK=true",
                        "FALLBACK_TIMEOUT=30",
                        "DISPLAY_ROTATION=90",
                        "SCREENSAVER_ENABLED=true",
                        "SCREENSAVER_TIMEOUT=45",
                        "SCREENSAVER_FPS=8",
                        "BACKLIGHT_TIMEOUT=240",
                    )
                )
            )
            settings = load_settings(path)
            self.assertEqual(settings.ap_ip, "10.42.0.1")
            self.assertTrue(settings.auto_fallback)
            self.assertEqual(settings.display_rotation, 90)
            self.assertTrue(settings.screensaver_enabled)
            self.assertEqual(settings.screensaver_timeout, 45)
            self.assertEqual(settings.screensaver_fps, 8)
            self.assertEqual(settings.backlight_timeout, 240)

    def test_rejects_short_ap_password(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.env"
            path.write_text("AP_SSID=test\nAP_PASSWORD=short\n")
            with self.assertRaisesRegex(ValueError, "AP_PASSWORD"):
                load_settings(path)

    def test_rejects_backlight_timeout_before_screensaver(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.env"
            path.write_text(
                "AP_SSID=test\nAP_PASSWORD=01234567\n"
                "SCREENSAVER_TIMEOUT=60\nBACKLIGHT_TIMEOUT=30\n"
            )
            with self.assertRaisesRegex(ValueError, "BACKLIGHT_TIMEOUT"):
                load_settings(path)


if __name__ == "__main__":
    unittest.main()
