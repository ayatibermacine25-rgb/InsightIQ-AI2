import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup

from modules import competitor_monitoring as cm


class TestCompetitorMonitoring(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.db_patcher = patch.object(cm, "DATABASE_PATH", self.db_path)
        self.db_patcher.start()

    def tearDown(self):
        self.db_patcher.stop()
        self.temp_dir.cleanup()

    def make_data(self, title="Example", description="Description",
                  headings=None, content_hash="hash1"):
        return {
            "url": "https://example.com",
            "title": title,
            "description": description,
            "headings": headings if headings is not None else ["Main heading"],
            "content_hash": content_hash
        }

    @patch("modules.competitor_monitoring.fetch_page")
    def test_extract_website_data(self, mock_fetch):
        html = """
        <html>
        <head>
            <title>Example Website</title>
            <meta name="description" content="Example description">
        </head>
        <body>
            <h1>Main heading</h1>
            <h2>Services</h2>
            <p>Website content</p>
            <script>hidden content</script>
        </body>
        </html>
        """
        mock_fetch.return_value = BeautifulSoup(html, "html.parser")

        result = cm.extract_website_data("https://example.com")

        self.assertEqual(result["title"], "Example Website")
        self.assertEqual(result["description"], "Example description")
        self.assertEqual(result["headings"], ["Main heading", "Services"])
        self.assertNotIn("hidden content", result["content_hash"])
        self.assertEqual(len(result["content_hash"]), 64)

    @patch("modules.competitor_monitoring.fetch_page")
    def test_none_page_raises_error(self, mock_fetch):
        mock_fetch.return_value = None

        with self.assertRaises(ValueError):
            cm.extract_website_data("https://example.com")

    def test_first_snapshot(self):
        result = cm.save_snapshot(self.make_data())

        self.assertEqual(result["status"], "First monitoring")
        self.assertEqual(result["changes"], [])
        self.assertTrue(result["checked_at"])

    def test_unchanged_snapshot(self):
        data = self.make_data()
        cm.save_snapshot(data)

        result = cm.save_snapshot(data)

        self.assertEqual(result["status"], "No changes detected")
        self.assertEqual(result["changes"], [])

    def test_title_change_detected(self):
        cm.save_snapshot(self.make_data())

        result = cm.save_snapshot(self.make_data(title="New title"))

        self.assertEqual(result["status"], "Changes detected")
        self.assertIn("Page title changed.", result["changes"])

    def test_description_change_detected(self):
        cm.save_snapshot(self.make_data())

        result = cm.save_snapshot(
            self.make_data(description="New description")
        )

        self.assertIn("Meta description changed.", result["changes"])

    def test_headings_change_detected(self):
        cm.save_snapshot(self.make_data())

        result = cm.save_snapshot(
            self.make_data(headings=["New heading"])
        )

        self.assertIn("Page headings changed.", result["changes"])

    def test_content_change_detected(self):
        cm.save_snapshot(self.make_data())

        result = cm.save_snapshot(
            self.make_data(content_hash="different_hash")
        )

        self.assertIn("Website content changed.", result["changes"])

    def test_multiple_changes_detected(self):
        cm.save_snapshot(self.make_data())

        result = cm.save_snapshot(
            self.make_data(
                title="New title",
                description="New description",
                headings=["New heading"],
                content_hash="different_hash"
            )
        )

        self.assertEqual(result["status"], "Changes detected")
        self.assertEqual(len(result["changes"]), 4)

    def test_snapshot_saved_in_database(self):
        cm.save_snapshot(self.make_data())

        with sqlite3.connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT url, title FROM competitor_snapshots"
            ).fetchone()

        self.assertEqual(row, ("https://example.com", "Example"))

    @patch("modules.competitor_monitoring.extract_website_data")
    def test_monitor_competitors_success(self, mock_extract):
        mock_extract.return_value = self.make_data()

        results = cm.monitor_competitors(["https://example.com"])

        self.assertEqual(len(results), 1)
        self.assertTrue(results[0]["success"])
        self.assertEqual(results[0]["status"], "First monitoring")

    @patch("modules.competitor_monitoring.extract_website_data")
    def test_duplicate_urls_removed(self, mock_extract):
        mock_extract.return_value = self.make_data()

        results = cm.monitor_competitors([
            "https://example.com",
            "https://example.com",
            " https://example.com "
        ])

        self.assertEqual(len(results), 1)
        self.assertEqual(mock_extract.call_count, 1)

    def test_empty_urls_rejected(self):
        with self.assertRaises(ValueError):
            cm.monitor_competitors(["", "   "])

    def test_more_than_five_urls_rejected(self):
        urls = [f"https://site{i}.com" for i in range(6)]

        with self.assertRaises(ValueError):
            cm.monitor_competitors(urls)

    @patch("modules.competitor_monitoring.extract_website_data")
    def test_failed_website_does_not_stop_monitoring(self, mock_extract):
        mock_extract.side_effect = [
            ValueError("Website unavailable"),
            self.make_data(
                title="Second website",
                content_hash="hash2"
            )
        ]

        results = cm.monitor_competitors([
            "https://first.com",
            "https://example.com"
        ])

        self.assertFalse(results[0]["success"])
        self.assertEqual(results[0]["error"], "Website unavailable")
        self.assertTrue(results[1]["success"])


if __name__ == "__main__":
    unittest.main()
