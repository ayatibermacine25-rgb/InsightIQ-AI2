import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup

from modules.company_research import analyze_company, fetch_page


class TestCompanyResearch(unittest.TestCase):

    @patch("modules.company_research.fetch_page")
    def test_extract_company_information(self, mock_fetch):
        html = """
        <html>
            <head>
                <title>Example Company</title>
                <meta name="description" content="A technology company">
            </head>
            <body>
                <h1>Welcome</h1>
                <h2>Our Services</h2>
                <p>Contact us at info@example.com</p>
                <a href="https://www.linkedin.com/company/example">LinkedIn</a>
            </body>
        </html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_company("Example", "https://example.com")

        self.assertEqual(result["company_name"], "Example")
        self.assertEqual(result["title"], "Example Company")
        self.assertEqual(result["description"], "A technology company")
        self.assertIn("info@example.com", result["emails"])
        self.assertIn("linkedin", result["social_links"])
        self.assertEqual(result["domain"], "example.com")

    @patch("modules.company_research.fetch_page")
    def test_company_name_fallback(self, mock_fetch):
        html = "<html><head><title>Company</title></head><body></body></html>"
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_company("", "https://example.com")

        self.assertEqual(result["company_name"], "Company")

    @patch("modules.company_research.fetch_page")
    def test_missing_description(self, mock_fetch):
        html = "<html><head><title>Example</title></head><body></body></html>"
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_company("Example", "https://example.com")

        self.assertEqual(
            result["description"],
            "No company description found."
        )

    @patch("modules.company_research.fetch_page")
    def test_extract_about_and_contact_pages(self, mock_fetch):
        main = """
        <html><head><title>Example</title></head>
        <body>
            <a href="/about">About Us</a>
            <a href="/contact">Contact Us</a>
        </body></html>
        """
        about = "<html><body><p>We build software solutions.</p></body></html>"
        contact = "<html><body><p>Phone: +213 555 123 456</p></body></html>"

        mock_fetch.side_effect = [
            BeautifulSoup(main, "html.parser"),
            BeautifulSoup(about, "html.parser"),
            BeautifulSoup(contact, "html.parser")
        ]

        result = analyze_company("Example", "https://example.com")

        self.assertIn("software solutions", result["about_text"])
        self.assertIn("Phone", result["contact_text"])
        self.assertTrue(result["phones"])

    @patch("modules.company_research.fetch_page")
    def test_phone_numbers_only_from_contact_page(self, mock_fetch):
        main = """
        <html><head><title>Example</title></head>
        <body>
            <p>Phone: +213 555 111 222</p>
            <a href="/contact">Contact</a>
        </body></html>
        """
        contact = "<html><body><p>Call +213 555 333 444</p></body></html>"

        mock_fetch.side_effect = [
            BeautifulSoup(main, "html.parser"),
            BeautifulSoup(contact, "html.parser")
        ]

        result = analyze_company("Example", "https://example.com")

        self.assertTrue(any("333" in phone for phone in result["phones"]))
        self.assertFalse(any("111" in phone for phone in result["phones"]))

    @patch("modules.company_research.fetch_page")
    def test_external_about_page_is_ignored(self, mock_fetch):
        html = """
        <html><head><title>Example</title></head>
        <body>
            <a href="https://other.com/about">About</a>
        </body></html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_company("Example", "https://example.com")

        self.assertEqual(mock_fetch.call_count, 1)
        self.assertEqual(result["about_text"], "")

    @patch("modules.company_research.fetch_page")
    def test_none_page_raises_error(self, mock_fetch):
        mock_fetch.return_value = None

        with self.assertRaises(ValueError):
            analyze_company("Example", "https://example.com")


if __name__ == "__main__":
    unittest.main()
