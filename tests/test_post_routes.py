import unittest
import io
from app import app


class TestAnalyzerPost(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_analyzer_without_file(self):
        response = self.client.post("/analyzer", data={})

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"Please select a file first.",
            response.data
        )

    def test_analyzer_with_valid_csv(self):
        csv_data = (
            "Department,Age,Salary\n"
            "IT,22,30000\n"
            "HR,30,40000\n"
            "Sales,25,35000\n"
        )

        response = self.client.post(
            "/analyzer",
            data={
                "file": (
                    io.BytesIO(csv_data.encode("utf-8")),
                    "test_data.csv"
                )
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Dataset overview", response.data)


if __name__ == "__main__":
    unittest.main()
