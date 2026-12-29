
from pypdf import PdfReader
from io import BytesIO


def analyze_pdf(file):
    """
    Extract text and information from a valid uploaded PDF.
    """
    content = file.read()

    if not content or not content.strip():
        raise ValueError(
            "The uploaded PDF is empty. Please upload a valid PDF file."
        )

    try:
        reader = PdfReader(BytesIO(content), strict=True)

        if reader.is_encrypted:
            raise ValueError(
                "This PDF is password-protected. Please upload an unlocked PDF."
            )

        pages = []
        full_text = []

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            pages.append({
                "page": page_number,
                "text": text
            })

            full_text.append(text)

        document_text = "\\n".join(full_text)

        return {
            "pages_count": len(reader.pages),
            "text": document_text,
            "characters": len(document_text),
            "words": len(document_text.split()),
            "pages": pages
        }

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            "Invalid or corrupted PDF file. Please upload a valid PDF."
        ) from exc


def search_pdf(pages, keyword):
    """
    Search for a keyword inside extracted PDF pages.
    Returns matching pages with their actual page numbers.
    """
    if not keyword or not keyword.strip():
        return []

    keyword = keyword.casefold()
    results = []

    for page in pages:
        page_text = page.get("text", "")

        if keyword in page_text.casefold():
            results.append({
                "page": page.get("page"),
                "text": page_text[:1000]
            })

    return results
