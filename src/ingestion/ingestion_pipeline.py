from src.ingestion.pdf_loader import extract_pdf_pages
from src.preprocessing.text_cleaner import clean_lines

def process_pdf(pdf_path: str) -> list[dict]:

    pages = extract_pdf_pages(pdf_path)

    processed_pages = []

    for page in pages:

        lines = clean_lines(page["lines"])

        processed_pages.append({
            "page_number": page["page_number"],
            "lines": lines,
            "text": "\n".join(lines)
        })

    return processed_pages
