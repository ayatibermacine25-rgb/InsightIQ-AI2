import unittest
from unittest.mock import patch

from modules.comparison import compare_websites


class TestWebsiteComparison(unittest.TestCase):

    def setUp(self):
        self.site1 = {
            "url": "https://site1.com",
            "words_count": 100,
            "links_count": 10,
            "images_count": 5,
            "h1": ["Heading 1"],
            "h2": ["Section 1", "Section 2"],
            "common_words": [("data", 5), ("analysis", 3), ("research", 2)]
        }

        self.site2 = {
            "url": "https://site2.com",
            "words_count": 80,
            "links_count": 15,
            "images_count": 3,
            "h1": ["Heading 1", "Heading 2"],
            "h2": ["Section 1"],
            "common_words": [("data", 4), ("intelligence", 3), ("platform", 2)]
        }

    @patch("modules.comparison.analyze_website")
    def test_comparison_metrics(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site2]

        result = compare_websites("https://site1.com", "https://site2.com")

        self.assertEqual(result["metrics"]["words_count"]["site1"], 100)
        self.assertEqual(result["metrics"]["links_count"]["site2"], 15)
        self.assertEqual(result["metrics"]["images_count"]["site1"], 5)
        self.assertEqual(result["metrics"]["h1_count"]["site2"], 2)
        self.assertEqual(result["metrics"]["h2_count"]["site1"], 2)

    @patch("modules.comparison.analyze_website")
    def test_common_words(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site2]

        result = compare_websites("https://site1.com", "https://site2.com")

        self.assertEqual(result["common_words"], ["data"])

    @patch("modules.comparison.analyze_website")
    def test_unique_words(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site2]

        result = compare_websites("https://site1.com", "https://site2.com")

        self.assertEqual(
            result["unique_site1"], ["analysis", "research"]
        )
        self.assertEqual(
            result["unique_site2"], ["intelligence", "platform"]
        )

    @patch("modules.comparison.analyze_website")
    def test_site1_wins(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site2]

        result = compare_websites("https://site1.com", "https://site2.com")

        self.assertEqual(result["site1_advantages"], 3)
        self.assertEqual(result["site2_advantages"], 2)
        self.assertEqual(result["winner"], "https://site1.com")

    @patch("modules.comparison.analyze_website")
    def test_site2_wins(self, mock_analyze):
        site1 = self.site2.copy()
        site2 = self.site1.copy()
        mock_analyze.side_effect = [site1, site2]

        result = compare_websites("https://site2.com", "https://site1.com")

        self.assertEqual(result["winner"], "https://site1.com")

    @patch("modules.comparison.analyze_website")
    def test_tie(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site1.copy()]

        result = compare_websites("https://site1.com", "https://site1.com")

        self.assertEqual(result["site1_advantages"], 0)
        self.assertEqual(result["site2_advantages"], 0)
        self.assertEqual(result["winner"], "Tie")

    @patch("modules.comparison.analyze_website")
    def test_both_websites_are_analyzed(self, mock_analyze):
        mock_analyze.side_effect = [self.site1, self.site2]

        compare_websites("https://site1.com", "https://site2.com")

        self.assertEqual(mock_analyze.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
