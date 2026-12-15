from src.ingestion.ingestion_pipeline import process_pdf

pages = process_pdf(
    "data/papers/attention-is-all-you-need.pdf"
)

for page in pages:

    print(f"\n--- PAGE {page['page_number']} ---")

    for i, line in enumerate(page["lines"]):

        if len(line) < 90:
            print(repr(line))
