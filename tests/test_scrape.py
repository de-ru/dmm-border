import unittest
import urllib.error
from unittest.mock import MagicMock, Mock, patch

import requests

from scripts.scrape import P舍Client


class P舍ClientTests(unittest.TestCase):
    def setUp(self):
        self.client = P舍Client()
        self.client.use_requests = False
        self.client.opener = Mock()

    @patch("scripts.scrape.time.sleep")
    def test_retries_transient_connection_error(self, sleep):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"data": []}'
        self.client.opener.open.side_effect = [
            urllib.error.URLError("temporary network error"),
            response,
        ]

        result = self.client.get_json("https://example.test/data")

        self.assertEqual(result, {"data": []})
        self.assertEqual(self.client.opener.open.call_count, 2)
        sleep.assert_called_once_with(1)

    @patch("scripts.scrape.time.sleep")
    def test_does_not_retry_forbidden_response(self, sleep):
        error = urllib.error.HTTPError(
            "https://example.test/data",
            403,
            "Forbidden",
            hdrs=None,
            fp=None,
        )
        self.client.opener.open.side_effect = error

        with self.assertRaises(urllib.error.HTTPError):
            self.client.get_json("https://example.test/data")

        self.client.opener.open.assert_called_once()
        sleep.assert_not_called()

    @patch("scripts.scrape.time.sleep")
    def test_requests_backend_retries_server_error(self, sleep):
        self.client.use_requests = True
        self.client.session = Mock()
        response = Mock()
        response.json.return_value = {"data": []}
        server_error = requests.HTTPError(
            "503 Service Unavailable",
            response=Mock(status_code=503),
        )
        self.client.session.get.side_effect = [server_error, response]

        result = self.client.get_json("https://example.test/data")

        self.assertEqual(result, {"data": []})
        self.assertEqual(self.client.session.get.call_count, 2)
        sleep.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
