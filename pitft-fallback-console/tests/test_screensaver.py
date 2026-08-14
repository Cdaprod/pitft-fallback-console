import unittest
from PIL import Image
from pitft_console.screensaver import WAVES, WaveScreensaver, palette_for_mode, wave_points
class ScreensaverTests(unittest.TestCase):
 def test_geometry(self):
  points=wave_points(240,135,123.5,WAVES[1]); self.assertEqual((len(points),points[0][0],points[-1][0]),(240,0,239)); self.assertTrue(all(0<=y<135 for _,y in points))
 def test_motion_and_palette(self):
  self.assertNotEqual(wave_points(240,135,0,WAVES[0]),wave_points(240,135,1,WAVES[0])); self.assertNotEqual(palette_for_mode("wifi_connected"),palette_for_mode("ap_waiting"))
 def test_render(self):
  image=Image.new("RGB",(240,135)); WaveScreensaver().render(image,2,"searching"); self.assertGreater(len(image.getcolors(240*135) or []),3)
