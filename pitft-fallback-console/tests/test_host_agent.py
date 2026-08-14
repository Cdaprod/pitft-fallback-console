import importlib.util, unittest
from pathlib import Path
path=Path(__file__).parents[1]/"host"/"pitft_host_agent.py"; spec=importlib.util.spec_from_file_location("agent",path); agent=importlib.util.module_from_spec(spec); spec.loader.exec_module(agent)
class HostAgentTests(unittest.TestCase):
 def test_usb_address(self):
  self.assertEqual(agent.usb_bind_address({"en7":["10.55.0.2"]},"10.55.0.0/24"),"10.55.0.2")
  self.assertEqual(agent.usb_bind_address({"en7":["10.55.0.1"]},"10.55.0.0/24"),"")
