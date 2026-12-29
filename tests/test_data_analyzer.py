import unittest
import pandas as pd

from modules.data_analyzer import analyze_dataframe


class TestAnalyzeDataframe(unittest.TestCase):

    def setUp(self):
        self.df = pd.DataFrame({
            "Age": [20, 22, 24, 26, 28],
            "Salary": [20000, 22000, 24000, 26000, 28000],
            "Department": ["IT", "HR", "IT", "Sales", "HR"]
        })

    def test_dataset_dimensions(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(stats["rows"], 5)
        self.assertEqual(stats["columns"], 3)

    def test_numeric_columns(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(stats["numeric_columns"], 2)

    def test_missing_values(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(stats["missing_total"], 0)

    def test_duplicate_rows(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(stats["duplicates"], 0)

    def test_correlation(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(len(stats["correlations"]), 1)
        self.assertEqual(stats["correlations"][0]["value"], 1.0)

    def test_quality_score(self):
        stats = analyze_dataframe(self.df)[0]
        self.assertEqual(stats["quality_score"], 100)
        self.assertEqual(stats["quality_label"], "Excellent")

    def test_empty_dataset_rejected(self):
        with self.assertRaises(ValueError):
            analyze_dataframe(pd.DataFrame())

    def test_preview_generated(self):
        preview = analyze_dataframe(self.df)[1]
        self.assertIn("data-table", preview)
        self.assertIn("Salary", preview)


if __name__ == "__main__":
    unittest.main(verbosity=2)
