from src.ingestion.pdf_loader import extract_pdf_pages
pages = extract_pdf_pages(
    "data/papers/attention-is-all-you-need.pdf"
)
for page in pages[:2]:
    print(f"\n--- PAGE {page['page_number']} ---\n")
    print(repr(page["text"][:1500]))