import unittest
from unittest.mock import patch

from modules import research


class TestResearchHelpers(unittest.TestCase):

    def test_clean_text(self):
        self.assertEqual(
            research.clean_text("  Artificial   Intelligence\nResearch  "),
            "Artificial Intelligence Research"
        )

    def test_public_url(self):
        with patch(
            "modules.research.socket.getaddrinfo",
            return_value=[(None, None, None, None, ("8.8.8.8", 0))]
        ):
            self.assertTrue(research.is_public_url("https://example.com"))

    def test_private_ip_rejected(self):
        with patch(
            "modules.research.socket.getaddrinfo",
            return_value=[(None, None, None, None, ("192.168.1.10", 0))]
        ):
            self.assertFalse(research.is_public_url("http://example.com"))

    def test_localhost_rejected(self):
        self.assertFalse(research.is_public_url("http://localhost"))

    def test_invalid_scheme_rejected(self):
        self.assertFalse(research.is_public_url("ftp://example.com"))

    def test_url_with_credentials_rejected(self):
        self.assertFalse(
            research.is_public_url("https://user:pass@example.com")
        )

    def test_extract_real_http_url(self):
        url = "https://example.com/article"
        self.assertEqual(research.extract_real_url(url), url)

    def test_extract_duckduckgo_redirect(self):
        url = "https://example.com/article"
        redirect = "https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Farticle"
        self.assertEqual(research.extract_real_url(redirect), url)

    def test_extract_real_url_empty(self):
        self.assertIsNone(research.extract_real_url(""))

    def test_similar_findings(self):
        first = (
            "Artificial intelligence technology improves medical "
            "research through advanced data analysis methods."
        )
        second = (
            "Artificial intelligence technology improves medical "
            "research through advanced data analysis methods."
        )
        self.assertTrue(research.are_similar_findings(first, second))

    def test_different_findings(self):
        self.assertFalse(
            research.are_similar_findings(
                "Astronomy studies distant planets and galaxies.",
                "Cooking recipes require fresh vegetables and spices."
            )
        )

    def test_summary_numbers_valid(self):
        self.assertTrue(
            research.validate_summary_numbers(
                "The company reported 25% growth in 2025.",
                "The company reported 25% growth in 2025."
            )
        )

    def test_summary_numbers_invalid(self):
        self.assertFalse(
            research.validate_summary_numbers(
                "The company reported 40% growth.",
                "The company reported 25% growth."
            )
        )

    def test_normalize_evidence(self):
        self.assertEqual(
            research.normalize_evidence("  HELLO   World "),
            "hello world"
        )

    def test_grounded_finding(self):
        article = (
            "Artificial intelligence is transforming scientific research "
            "by helping researchers analyze large datasets more efficiently."
        )
        self.assertTrue(research.is_grounded_finding(article, article))

    def test_ungrounded_finding(self):
        article = (
            "Artificial intelligence is transforming scientific research "
            "by helping researchers analyze large datasets more efficiently."
        )
        self.assertFalse(
            research.is_grounded_finding(
                "Artificial intelligence will replace every researcher soon.",
                article
            )
        )

    def test_short_finding_rejected(self):
        self.assertFalse(
            research.is_grounded_finding("Short sentence.", "Short sentence.")
        )

    def test_introductory_finding_rejected(self):
        finding = (
            "Here are the findings from this important scientific research "
            "article about artificial intelligence and modern technology."
        )
        self.assertFalse(research.is_grounded_finding(finding, finding))

    def test_split_model_points(self):
        points = research._split_model_points(
            "- First important finding about research.\n"
            "2. Second important finding about technology.\n"
            "- First important finding about research."
        )
        self.assertEqual(len(points), 2)
        self.assertTrue(points[0].startswith("First"))

    def test_extractive_points(self):
        first = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        second = (
            "Modern research tools allow teams to process information "
            "more efficiently and improve their understanding of results."
        )
        points = research._extractive_points(first + " " + second)
        self.assertEqual(points, [first, second])


class TestResearchOperations(unittest.TestCase):

    def test_search_web_uses_google_results(self):
        expected = [{"title": "AI Research"}]
        with patch("modules.research.search_google_news", return_value=expected):
            with patch("modules.research.search_duckduckgo") as fallback:
                self.assertEqual(research.search_web("AI research"), expected)
                fallback.assert_not_called()

    def test_search_web_falls_back_to_duckduckgo(self):
        expected = [{"title": "Fallback result"}]
        with patch("modules.research.search_google_news", return_value=[]):
            with patch("modules.research.search_duckduckgo", return_value=expected):
                self.assertEqual(research.search_web("AI research"), expected)

    def test_search_web_falls_back_after_google_error(self):
        expected = [{"title": "Fallback result"}]
        with patch(
            "modules.research.search_google_news",
            side_effect=research.requests.RequestException
        ):
            with patch("modules.research.search_duckduckgo", return_value=expected):
                self.assertEqual(research.search_web("AI research"), expected)

    def test_enrich_results_extracts_content(self):
        results = [{
            "url": "https://example.com/article",
            "google_news_url": "",
            "snippet": "",
            "content": "",
            "content_extracted": False
        }]
        content = "Extracted article content " * 30

        with patch("modules.research.extract_article_content", return_value=content):
            enriched = research.enrich_results(results)

        self.assertEqual(enriched[0]["content"], content)
        self.assertTrue(enriched[0]["content_extracted"])
        self.assertEqual(enriched[0]["snippet"], content[:500])

    def test_enrich_results_respects_max_articles(self):
        results = [
            {"url": "https://example.com/1", "google_news_url": ""},
            {"url": "https://example.com/2", "google_news_url": ""}
        ]

        with patch("modules.research.extract_article_content", return_value="Article content") as extract:
            research.enrich_results(results, max_articles=1)

        self.assertEqual(extract.call_count, 1)

    def test_generate_summary_uses_extractive_fallback(self):
        article = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        results = [{
            "content": article,
            "source": "Example News",
            "title": "AI Research",
            "url": "https://example.com/article"
        }]

        with patch("modules.research._ollama_summary", return_value=[]):
            summary = research.generate_summary(results)

        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]["text"], article)
        self.assertEqual(results[0]["summary_points"], [article])

    def test_generate_summary_ignores_empty_content(self):
        results = [{"content": "", "summary_points": ["old point"]}]

        with patch("modules.research._ollama_summary") as ollama:
            summary = research.generate_summary(results)

        self.assertEqual(summary, [])
        self.assertEqual(results[0]["summary_points"], [])
        ollama.assert_not_called()

    def test_generate_summary_rejects_ungrounded_model_output(self):
        article = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        results = [{
            "content": article,
            "source": "Example News",
            "title": "AI Research",
            "url": "https://example.com/article"
        }]

        with patch(
            "modules.research._ollama_summary",
            return_value=["This completely invented finding is not in the article."]
        ):
            summary = research.generate_summary(results)

        self.assertEqual(summary[0]["text"], article)

    def test_generate_summary_merges_similar_findings(self):
        first = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        second = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        results = [
            {"content": first, "source": "Source A", "title": "Article A", "url": "https://a.com"},
            {"content": second, "source": "Source B", "title": "Article B", "url": "https://b.com"}
        ]

        with patch("modules.research._ollama_summary", side_effect=[[first], [second]]):
            summary = research.generate_summary(results)

        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]["related_sources"], ["Source A", "Source B"])

    def test_conduct_research_rejects_short_query(self):
        with self.assertRaises(ValueError):
            research.conduct_research("AI")

    def test_conduct_research_rejects_long_query(self):
        with self.assertRaises(ValueError):
            research.conduct_research("A" * 301)

    def test_conduct_research_rejects_no_results(self):
        with patch("modules.research.search_web", return_value=[]):
            with self.assertRaises(ValueError):
                research.conduct_research("Artificial intelligence")

    def test_conduct_research_returns_expected_structure(self):
        article = (
            "Artificial intelligence helps researchers analyze large "
            "datasets and identify patterns across scientific studies."
        )
        results = [{
            "title": "AI Research",
            "source": "Example News",
            "domain": "example.com",
            "url": "https://example.com/article",
            "content": article,
            "content_extracted": True,
            "summary_points": []
        }]

        with patch("modules.research.search_web", return_value=results):
            with patch("modules.research.enrich_results", return_value=results):
                with patch("modules.research.generate_summary", return_value=[]):
                    output = research.conduct_research("Artificial intelligence")

        self.assertEqual(output["query"], "Artificial intelligence")
        self.assertEqual(output["total_results"], 1)
        self.assertEqual(output["articles_read"], 1)
        self.assertEqual(output["articles_summarized"], 0)
        self.assertEqual(output["summary"], [])
        self.assertIn("searched_at", output)


if __name__ == "__main__":
    unittest.main()
