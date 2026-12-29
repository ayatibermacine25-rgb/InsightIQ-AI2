import unittest
import pandas as pd

from modules.data_analyzer import detect_visualizations


class TestVisualizationDetection(unittest.TestCase):

    def setUp(self):
        self.df = pd.DataFrame({
            "Date": ["2026-01-01", "2026-02-01", "2026-03-01"],
            "Department": ["IT", "HR", "Sales"],
            "Age": [22, 30, 25],
            "Salary": [30000, 40000, 35000]
        })

    def test_column_detection(self):
        result = detect_visualizations(self.df)

        self.assertEqual(
            result["numeric_columns"], ["Age", "Salary"]
        )
        self.assertEqual(
            result["categorical_columns"], ["Department"]
        )
        self.assertEqual(
            result["datetime_columns"], ["Date"]
        )

    def test_histogram_recommendations(self):
        result = detect_visualizations(self.df)
        histograms = [
            item for item in result["recommendations"]
            if item["type"] == "histogram"
        ]

        self.assertEqual(len(histograms), 2)

    def test_line_recommendations(self):
        result = detect_visualizations(self.df)
        lines = [
            item for item in result["recommendations"]
            if item["type"] == "line"
        ]

        self.assertEqual(len(lines), 2)

    def test_bar_and_pie_recommendations(self):
        result = detect_visualizations(self.df)

        types = [item["type"] for item in result["recommendations"]]

        self.assertIn("bar", types)
        self.assertIn("pie", types)

    def test_scatter_recommendation(self):
        result = detect_visualizations(self.df)
        scatter = [
            item for item in result["recommendations"]
            if item["type"] == "scatter"
        ]

        self.assertEqual(len(scatter), 1)

    def test_categorical_only_dataset(self):
        df = pd.DataFrame({
            "Department": ["IT", "HR", "IT", "Sales"]
        })

        result = detect_visualizations(df)

        self.assertIn("bar_count", [
            item["type"] for item in result["recommendations"]
        ])

    def test_empty_dataset(self):
        result = detect_visualizations(pd.DataFrame())

        self.assertEqual(result["recommendations"], [])
        self.assertEqual(result["numeric_columns"], [])

    def test_high_category_count_skips_bar_and_pie(self):
        df = pd.DataFrame({
            "Category": [f"Category {i}" for i in range(15)],
            "Value": list(range(15))
        })

        result = detect_visualizations(df)
        types = [item["type"] for item in result["recommendations"]]

        self.assertNotIn("bar", types)
        self.assertNotIn("pie", types)


if __name__ == "__main__":
    unittest.main(verbosity=2)
