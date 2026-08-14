import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from pitft_console.config import Settings
from pitft_console.network import NetworkManager


class NetworkManagerTests(unittest.TestCase):
    def test_client_count_ignores_failed_entries(self):
        settings = Settings(ap_password="0123456789abcdef")
        manager = NetworkManager(settings)
        responses = (
            CompletedProcess(["iw"], 0, "", ""),
            CompletedProcess(
                ["ip"],
                0,
                "10.42.0.2 lladdr aa:bb:cc:dd:ee:ff REACHABLE\n"
                "10.42.0.3 FAILED\n",
                "",
            ),
        )
        with patch("pitft_console.network.subprocess.run", side_effect=responses):
            self.assertEqual(manager.client_count(), 1)

    def test_associated_station_is_counted_before_neighbor_table(self):
        settings = Settings(ap_password="0123456789abcdef")
        manager = NetworkManager(settings)
        response = CompletedProcess(
            ["iw"], 0, "Station aa:bb:cc:dd:ee:ff (on wlan0)\n", ""
        )
        with patch("pitft_console.network.subprocess.run", return_value=response) as runner:
            self.assertEqual(manager.client_count(), 1)
            runner.assert_called_once()


if __name__ == "__main__":
    unittest.main()
