import pymupdf
from pathlib import Path

def extract_pdf_pages(pdf_path: str) -> list[dict]:

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_pages = []

    with pymupdf.open(pdf_path) as document:
        for page_index, page in enumerate(document):

            blocks = page.get_text("dict", sort=True)["blocks"]

            extracted_lines = []

            for block in blocks:

                # Ignore image blocks.
                if block.get("type") != 0:
                    continue

                for line in block.get("lines", []):

                    line_text = "".join(
                        span["text"]
                        for span in line["spans"]
                    ).strip()

                    if line_text:
                        extracted_lines.append(line_text)

            extracted_pages.append({
                "page_number": page_index + 1,
                "lines": extracted_lines,
                "text": "\n".join(extracted_lines)
            })

    return extracted_pages
