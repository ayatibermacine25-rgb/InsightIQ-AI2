import unittest
from unittest.mock import patch, Mock

from modules.website_analyzer import validate_website_url, analyze_website


class TestWebsiteURLValidation(unittest.TestCase):

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_valid_https_url(self, mock_dns):
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        result = validate_website_url("https://example.com")
        self.assertEqual(result, "https://example.com")

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_add_https_automatically(self, mock_dns):
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        result = validate_website_url("example.com")
        self.assertEqual(result, "https://example.com")

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_private_ip_rejected(self, mock_dns):
        mock_dns.return_value = [
            (2, 1, 6, "", ("192.168.1.1", 0))
        ]
        with self.assertRaises(ValueError):
            validate_website_url("http://192.168.1.1")

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_localhost_rejected(self, mock_dns):
        mock_dns.return_value = [
            (2, 1, 6, "", ("127.0.0.1", 0))
        ]
        with self.assertRaises(ValueError):
            validate_website_url("http://localhost")

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_credentials_rejected(self, mock_dns):
        with self.assertRaises(ValueError):
            validate_website_url("https://user:pass@example.com")

    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_unresolvable_domain(self, mock_dns):
        import socket
        mock_dns.side_effect = socket.gaierror
        with self.assertRaises(ValueError):
            validate_website_url("https://unknown-domain.example")


class TestWebsiteAnalysis(unittest.TestCase):

    @patch("modules.website_analyzer.requests.get")
    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_successful_website_analysis(self, mock_dns, mock_get):
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]

        response = Mock()
        response.is_redirect = False
        response.status_code = 200
        response.headers = {"Content-Type": "text/html; charset=utf-8"}
        response.text = """
        <html>
          <head>
            <title>Test Website</title>
            <meta name="description" content="Website description">
          </head>
          <body>
            <h1>Main Heading</h1>
            <h2>Section Heading</h2>
            <p>Research analysis intelligence platform.</p>
            <a href="https://example.com">Link</a>
            <img src="image.jpg">
          </body>
        </html>
        """
        mock_get.return_value = response

        result = analyze_website("https://example.com")

        self.assertEqual(result["status_code"], 200)
        self.assertEqual(result["title"], "Test Website")
        self.assertEqual(result["description"], "Website description")
        self.assertEqual(result["h1"], ["Main Heading"])
        self.assertEqual(result["h2"], ["Section Heading"])
        self.assertEqual(result["links_count"], 1)
        self.assertEqual(result["images_count"], 1)
        self.assertGreater(result["words_count"], 0)

    @patch("modules.website_analyzer.requests.get")
    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_redirect_rejected(self, mock_dns, mock_get):
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        response = Mock()
        response.is_redirect = True
        mock_get.return_value = response

        with self.assertRaises(ValueError):
            analyze_website("https://example.com")

    @patch("modules.website_analyzer.requests.get")
    @patch("modules.website_analyzer.socket.getaddrinfo")
    def test_non_html_rejected(self, mock_dns, mock_get):
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 0))
        ]
        response = Mock()
        response.is_redirect = False
        response.status_code = 200
        response.headers = {"Content-Type": "application/pdf"}
        mock_get.return_value = response

        with self.assertRaises(ValueError):
            analyze_website("https://example.com")


if __name__ == "__main__":
    unittest.main(verbosity=2)
