import os
from unittest.mock import patch

from main import get_public_base_url


def test_valid_https_url():
    with patch.dict(os.environ, {"PUBLIC_BASE_URL": "https://example.com"}):
        assert get_public_base_url() == "https://example.com"
    print("PASSED: Valid HTTPS URL accepted.")


def test_trailing_slash():
    with patch.dict(os.environ, {"PUBLIC_BASE_URL": "https://example.com/"}):
        assert get_public_base_url() == "https://example.com"
    print("PASSED: Trailing slash handled.")


def test_invalid_urls():
    invalid_urls = [
        "",
        "http://example.com",
        "https://",
        "https://user:password@example.com",
        "https://example.com/path",
        "https://example.com?test=1",
        "https://example.com#fragment",
        "https://example.com:invalid",
    ]

    for value in invalid_urls:
        with patch.dict(os.environ, {"PUBLIC_BASE_URL": value}):
            try:
                get_public_base_url()
            except RuntimeError:
                continue
            raise AssertionError(f"Invalid URL was accepted: {value}")

    print("PASSED: All invalid URL configurations rejected.")


if __name__ == "__main__":
    test_valid_https_url()
    test_trailing_slash()
    test_invalid_urls()
    print("\nALL PUBLIC URL TESTS PASSED.")
