import unittest
from unittest.mock import MagicMock, patch

import electricity_breakdown as eb


class TestElectricityBreakdown(unittest.TestCase):
    @patch("electricity_breakdown.requests.get")
    def test_fetch_electricity_flows_history_uses_correct_endpoint(self, mock_get: MagicMock) -> None:
        expected_data = {"flows": []}
        mock_response = MagicMock()
        mock_response.json.return_value = expected_data
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = eb.fetch_electricity_flows_history(zone="FR", auth_token="UFusP6hNW4PcWr4pAxB4")

        mock_get.assert_called_once_with(
            "https://api.electricitymaps.com/v3/electricity-flows/history",
            headers={"auth-token": "UFusP6hNW4PcWr4pAxB4"},
            params={"zone": "FR"},
        )
        self.assertEqual(result, expected_data)

    @patch("electricity_breakdown.requests.get")
    def test_fetch_electricity_mix_past_uses_correct_endpoint(self, mock_get: MagicMock) -> None:
        expected_data = {"mix": []}
        mock_response = MagicMock()
        mock_response.json.return_value = expected_data
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = eb.fetch_electricity_mix_past(zone="FR", datetime_str="2026-04-25 16:39", auth_token="UFusP6hNW4PcWr4pAxB4")

        mock_get.assert_called_once_with(
            "https://api.electricitymaps.com/v4/electricity-mix/past",
            headers={"auth-token": "UFusP6hNW4PcWr4pAxB4"},
            params={"zone": "FR", "datetime": "2026-04-25 16:39"},
        )
        self.assertEqual(result, expected_data)


if __name__ == "__main__":
    unittest.main()
