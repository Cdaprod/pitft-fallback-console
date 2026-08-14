"""Tests for hardware-independent waveform screensaver geometry."""

import unittest

from pitft_console.screensaver import PALETTES, WAVES, WaveScreensaver, palette_for_mode


class WaveScreensaverTests(unittest.TestCase):
    def setUp(self):
        self.renderer = WaveScreensaver()

    def test_render_has_display_dimensions_and_colored_pixels(self):
        frame = self.renderer.render(2.5, "wifi_connected")

        self.assertEqual((240, 135), frame.size)
        self.assertGreater(len(frame.getcolors(maxcolors=240 * 135)), 1)

    def test_phase_is_deterministic_and_continuous(self):
        initial = self.renderer.points(WAVES[0], 4.0)
        repeated = self.renderer.points(WAVES[0], 4.0)
        advanced = self.renderer.points(WAVES[0], 4.125)

        self.assertEqual(initial, repeated)
        self.assertNotEqual(initial, advanced)
        self.assertLess(abs(initial[0][1] - advanced[0][1]), 2.0)

    def test_geometry_stays_inside_each_track(self):
        for wave in WAVES:
            ys = [point[1] for point in self.renderer.points(wave, 100.0)]
            limit = wave.amplitude + wave.detail
            self.assertGreaterEqual(min(ys), wave.baseline - limit)
            self.assertLessEqual(max(ys), wave.baseline + limit)

    def test_network_modes_select_expected_palettes(self):
        self.assertEqual(PALETTES["connected"], palette_for_mode("wifi_connected"))
        self.assertEqual(PALETTES["ap"], palette_for_mode("ap_waiting"))
        self.assertEqual(PALETTES["searching"], palette_for_mode("searching"))
        self.assertEqual(PALETTES["offline"], palette_for_mode("error"))


if __name__ == "__main__":
    unittest.main()
