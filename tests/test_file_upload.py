import unittest
import io
import pandas as pd

from modules.data_analyzer import load_dataset


class TestFileUpload(unittest.TestCase):

    def test_valid_csv(self):
        file = io.BytesIO(b"Name,Age\nAli,20\nSara,25")
        file.filename = "data.csv"

        df = load_dataset(file)

        self.assertEqual(df.shape, (2, 2))
        self.assertEqual(list(df.columns), ["Name", "Age"])

    def test_valid_excel(self):
        buffer = io.BytesIO()
        pd.DataFrame({
            "Name": ["Ali", "Sara"],
            "Age": [20, 25]
        }).to_excel(buffer, index=False)

        buffer.seek(0)
        buffer.filename = "data.xlsx"

        df = load_dataset(buffer)

        self.assertEqual(df.shape, (2, 2))

    def test_empty_file(self):
        file = io.BytesIO(b"")
        file.filename = "empty.csv"

        with self.assertRaises(ValueError):
            load_dataset(file)

    def test_unsupported_format(self):
        file = io.BytesIO(b"some content")
        file.filename = "data.txt"

        with self.assertRaises(ValueError):
            load_dataset(file)

    def test_invalid_csv_extra_fields(self):
        content = b"Name,Age\nAli,20,Extra"

        file = io.BytesIO(content)
        file.filename = "invalid.csv"

        with self.assertRaises(ValueError):
            load_dataset(file)

    def test_invalid_excel(self):
        file = io.BytesIO(b"not a real excel file")
        file.filename = "broken.xlsx"

        with self.assertRaises(ValueError):
            load_dataset(file)


if __name__ == "__main__":
    unittest.main(verbosity=2)
