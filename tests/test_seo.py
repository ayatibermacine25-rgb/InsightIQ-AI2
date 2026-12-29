import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup

from modules.seo_analyzer import analyze_seo


class TestSEOAnalyzer(unittest.TestCase):

    @patch("modules.seo_analyzer.fetch_page")
    def test_extract_seo_information(self, mock_fetch):
        html = """
        <html>
        <head>
            <title>Complete SEO Analysis Example Website</title>
            <meta name="description" content="This is a detailed description for testing SEO analysis and checking website metadata correctly.">
            <link rel="canonical" href="https://example.com/">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <meta name="robots" content="index, follow">
        </head>
        <body>
            <h1>Main Heading</h1>
            <h2>Section Heading</h2>
            <p>Testing SEO content.</p>
            <a href="/about">About</a>
            <img src="image.jpg" alt="Example image">
        </body>
        </html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertEqual(result["title"], "Complete SEO Analysis Example Website")
        self.assertIn("detailed description", result["description"])
        self.assertEqual(result["h1_count"], 1)
        self.assertEqual(result["h2_count"], 1)
        self.assertEqual(result["canonical"], "https://example.com/")
        self.assertTrue(result["viewport"])
        self.assertEqual(result["robots"], "index, follow")
        self.assertEqual(result["images_count"], 1)
        self.assertEqual(result["images_with_alt"], 1)
        self.assertEqual(result["links_count"], 1)

    @patch("modules.seo_analyzer.fetch_page")
    def test_perfect_page_score(self, mock_fetch):
        title = "A Complete and Optimized SEO Website Title"
        description = "This is a complete meta description designed to have a suitable length for the SEO analysis test."

        html = f"""
        <html>
        <head>
            <title>{title}</title>
            <meta name="description" content="{description}">
            <link rel="canonical" href="https://example.com/">
            <meta name="viewport" content="width=device-width, initial-scale=1">
        </head>
        <body>
            <h1>Main Heading</h1>
            <h2>Section Heading</h2>
            <img src="image.jpg" alt="Example">
            {"<p>Useful website content for SEO testing.</p>" * 60}
        </body>
        </html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertEqual(result["score"], 100)
        self.assertEqual(len(result["checks"]), 9)
        self.assertTrue(all(check["passed"] for check in result["checks"]))

    @patch("modules.seo_analyzer.fetch_page")
    def test_missing_seo_elements(self, mock_fetch):
        html = "<html><head></head><body><p>Simple page.</p></body></html>"
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertEqual(result["title"], "Not found")
        self.assertEqual(result["description"], "Not found")
        self.assertEqual(result["canonical"], "Not found")
        self.assertFalse(result["viewport"])
        self.assertEqual(result["robots"], "Not specified")
        self.assertIn("Add a descriptive page title.", result["recommendations"])
        self.assertIn("Add a meta description.", result["recommendations"])

    @patch("modules.seo_analyzer.fetch_page")
    def test_images_without_alt_text(self, mock_fetch):
        html = """
        <html><body>
            <img src="one.jpg" alt="Image one">
            <img src="two.jpg">
        </body></html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertEqual(result["images_count"], 2)
        self.assertEqual(result["images_with_alt"], 1)
        self.assertIn("Add alt text to images.", result["recommendations"])

    @patch("modules.seo_analyzer.fetch_page")
    def test_no_images(self, mock_fetch):
        html = "<html><body><h1>Heading</h1></body></html>"
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertEqual(result["images_count"], 0)
        self.assertEqual(result["images_with_alt"], 0)

    @patch("modules.seo_analyzer.fetch_page")
    def test_noindex_recommendation(self, mock_fetch):
        html = """
        <html>
        <head><meta name="robots" content="noindex, nofollow"></head>
        <body></body>
        </html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = analyze_seo("https://example.com")

        self.assertIn(
            "Check whether the noindex directive is intentional.",
            result["recommendations"]
        )

    @patch("modules.seo_analyzer.fetch_page")
    def test_none_page_raises_error(self, mock_fetch):
        mock_fetch.return_value = None

        with self.assertRaises(ValueError):
            analyze_seo("https://example.com")


if __name__ == "__main__":
    unittest.main()
