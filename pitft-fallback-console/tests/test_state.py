import tempfile
import time
import unittest
from pathlib import Path

from pitft_console.state import (
    atomic_write_json,
    consume_command,
    publish_command,
    read_json,
    wifi_qr_payload,
)


class StateTests(unittest.TestCase):
    def test_atomic_state_round_trip(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "state.json"
            atomic_write_json(path, {"mode": "ap_waiting", "progress": 82})
            self.assertEqual(read_json(path)["mode"], "ap_waiting")

    def test_command_is_consumed_once(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "command.json"
            publish_command(path, "retry_wifi")
            self.assertEqual(consume_command(path), "retry_wifi")
            self.assertIsNone(consume_command(path))

    def test_expired_command_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "command.json"
            atomic_write_json(path, {"command": "poweroff", "created_at": time.time() - 60})
            self.assertIsNone(consume_command(path, max_age=5))

    def test_wifi_qr_escapes_delimiters(self):
        payload = wifi_qr_payload("CDA;Pi", "pass:word,123")
        self.assertEqual(payload, r"WIFI:T:WPA;S:CDA\;Pi;P:pass\:word\,123;H:false;;")


if __name__ == "__main__":
    unittest.main()
