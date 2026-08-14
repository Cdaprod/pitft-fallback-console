import unittest
from pitft_console.actions import lower_hold_action, lower_tap_action
class ButtonActionTests(unittest.TestCase):
 def test_contextual_taps(self):
  self.assertEqual(lower_tap_action("wifi_connected","system").name,"show_ssh")
  self.assertEqual(lower_tap_action("searching","network").command,"enable_ap")
  self.assertEqual(lower_tap_action("ap_waiting","network").name,"toggle_ap_view")
  self.assertEqual(lower_tap_action("wifi_connected","usb").command,"refresh_usb")
 def test_contextual_holds(self):
  self.assertEqual(lower_hold_action("ap_connected").command,"retry_wifi")
  self.assertEqual(lower_hold_action("wifi_connected").name,"screensaver")
  self.assertEqual(lower_hold_action("wifi_connected","usb").name,"toggle_usb_details")
