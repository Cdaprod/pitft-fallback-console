import tempfile, unittest
from pathlib import Path
from pitft_console.usb_host import UsbHostDiagnostics
class UsbHostDiagnosticsTests(unittest.TestCase):
 def test_missing_interface(self):
  with tempfile.TemporaryDirectory() as root:
   state=UsbHostDiagnostics(net_root=Path(root)/"net").collect(now=1)
   self.assertFalse(state["available"])
 def test_infers_peer(self):
  self.assertEqual(UsbHostDiagnostics.infer_peer("10.55.0.1/30"),"10.55.0.2")
