import unittest
from io import BytesIO

from pypdf import PdfWriter

from modules.pdf_intelligence import analyze_pdf, search_pdf


def create_pdf(texts):
    writer = PdfWriter()

    for text in texts:
        page = writer.add_blank_page(width=300, height=300)
        page.insert_text if False else None

    output = BytesIO()
    writer.write(output)
    return output.getvalue()


class TestPDFAnalysis(unittest.TestCase):

    def test_empty_pdf_file(self):
        with self.assertRaises(ValueError):
            analyze_pdf(BytesIO(b""))

    def test_invalid_pdf_file(self):
        with self.assertRaises(ValueError):
            analyze_pdf(BytesIO(b"This is not a PDF"))

    def test_valid_pdf(self):
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)

        output = BytesIO()
        writer.write(output)

        result = analyze_pdf(BytesIO(output.getvalue()))

        self.assertEqual(result["pages_count"], 1)
        self.assertEqual(len(result["pages"]), 1)
        self.assertEqual(result["pages"][0]["page"], 1)

    def test_character_and_word_counts(self):
        result = analyze_pdf(BytesIO(self.create_text_pdf("Hello World")))

        self.assertEqual(result["characters"], 12)
        self.assertEqual(result["words"], 2)

    @staticmethod
    def create_text_pdf(text):
        from reportlab.pdfgen import canvas

        output = BytesIO()
        pdf = canvas.Canvas(output)
        pdf.drawString(50, 250, text)
        pdf.save()
        return output.getvalue()


class TestPDFSearch(unittest.TestCase):

    def setUp(self):
        self.pages = [
            {"page": 1, "text": "Data analysis and research"},
            {"page": 2, "text": "Artificial Intelligence"},
            {"page": 3, "text": "Data cleaning methods"}
        ]

    def test_keyword_found(self):
        result = search_pdf(self.pages, "Data")
        self.assertEqual(len(result), 2)

    def test_search_case_insensitive(self):
        result = search_pdf(self.pages, "artificial")
        self.assertEqual(result[0]["page"], 2)

    def test_keyword_not_found(self):
        self.assertEqual(search_pdf(self.pages, "Python"), [])

    def test_empty_keyword(self):
        self.assertEqual(search_pdf(self.pages, ""), [])

    def test_whitespace_keyword(self):
        self.assertEqual(search_pdf(self.pages, "   "), [])

    def test_page_text_limited_to_1000_characters(self):
        pages = [{"page": 1, "text": "AI " + "x" * 1200}]
        result = search_pdf(pages, "AI")
        self.assertEqual(len(result[0]["text"]), 1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
