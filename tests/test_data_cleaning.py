import unittest
import pandas as pd

from modules.data_analyzer import clean_dataframe


class TestDataCleaning(unittest.TestCase):

    def setUp(self):
        self.df = pd.DataFrame({
            "Age": [20, 30, None, 40],
            "Salary": [20000, None, 30000, 40000],
            "Department": ["IT", "HR", None, "IT"]
        })

    def test_smart_cleaning(self):
        cleaned, summary = clean_dataframe(self.df, strategy="smart")
        self.assertEqual(cleaned.isnull().sum().sum(), 0)

    def test_mean_cleaning(self):
        cleaned, summary = clean_dataframe(self.df, strategy="mean")
        self.assertEqual(cleaned["Age"].isnull().sum(), 0)
        self.assertEqual(cleaned["Salary"].isnull().sum(), 0)
        self.assertEqual(cleaned["Department"].isnull().sum(), 1)

    def test_median_cleaning(self):
        cleaned, summary = clean_dataframe(self.df, strategy="median")
        self.assertEqual(cleaned["Age"].isnull().sum(), 0)
        self.assertEqual(cleaned["Salary"].isnull().sum(), 0)

    def test_mode_cleaning(self):
        cleaned, summary = clean_dataframe(self.df, strategy="mode")
        self.assertEqual(cleaned.isnull().sum().sum(), 0)

    def test_drop_rows(self):
        cleaned, summary = clean_dataframe(self.df, strategy="drop_rows")
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned.isnull().sum().sum(), 0)

    def test_none_strategy(self):
        cleaned, summary = clean_dataframe(self.df, strategy="none")
        self.assertEqual(cleaned.isnull().sum().sum(), 3)

    def test_remove_duplicates(self):
        df = pd.DataFrame({
            "Name": ["Ali", "Sara", "Ali"],
            "Age": [20, 25, 20]
        })
        cleaned, summary = clean_dataframe(
            df, strategy="none", remove_duplicates=True
        )
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(summary["duplicates_removed"], 1)

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            clean_dataframe(self.df, strategy="invalid")


if __name__ == "__main__":
    unittest.main(verbosity=2)
