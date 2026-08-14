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
                    )
                )
            )
            settings = load_settings(path)
            self.assertEqual(settings.ap_ip, "10.42.0.1")
            self.assertTrue(settings.auto_fallback)
            self.assertEqual(settings.display_rotation, 90)

    def test_rejects_short_ap_password(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.env"
            path.write_text("AP_SSID=test\nAP_PASSWORD=short\n")
            with self.assertRaisesRegex(ValueError, "AP_PASSWORD"):
                load_settings(path)


if __name__ == "__main__":
    unittest.main()
