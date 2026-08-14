import unittest
from PIL import Image,ImageFont
from pitft_console.boot import BootAnimation,boot_progress,phase_for_progress
class BootAnimationTests(unittest.TestCase):
 def test_progress_advances_and_caps_until_runtime_state(self):
  self.assertEqual(boot_progress(-1),0); self.assertLess(boot_progress(1),boot_progress(5)); self.assertEqual(boot_progress(100),.95)
 def test_phase_boundaries(self):
  self.assertEqual(phase_for_progress(0).title,"SPI DISPLAY"); self.assertEqual(phase_for_progress(.5).title,"SYSTEM SERVICES"); self.assertEqual(phase_for_progress(.9).title,"NETWORK AGENT")
 def test_frame_contains_progress_and_wave_colors(self):
  image=Image.new("RGB",(240,135),"black"); font=ImageFont.load_default(); self.assertEqual(BootAnimation(font,font).render(image,4.5),.5); self.assertGreater(len(image.getcolors(240*135) or []),6)
