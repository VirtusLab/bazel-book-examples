"""Talks to a running stock service. Its address comes from the environment."""

import os
import unittest
import urllib.request

URL = os.environ["STOCK_URL"]


def call(path: str, method: str = "GET") -> str:
    """Sends one request and returns the answer as text."""
    request = urllib.request.Request(URL + path, method=method)
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.read().decode()


class SellTest(unittest.TestCase):
    """One sale changes the stock."""

    def test_a_sale_takes_one_piece(self) -> None:
        """The database starts with three keyboards."""
        assert call("/keyboard") == "3"
        call("/keyboard", method="POST")
        assert call("/keyboard") == "2"


if __name__ == "__main__":
    unittest.main()
