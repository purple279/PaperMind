from src.ingestion.ingestion_pipeline import process_pdf
from src.chunking.section_detector import detect_sections

pages = process_pdf(
    "data/papers/attention-is-all-you-need.pdf"
)

hierarchy = {
    "section": None,
    "subsection": None,
    "sub_subsection": None
}

for page in pages:

    detected = detect_sections(
        page["lines"],
        hierarchy
    )

    print(f"\n--- PAGE {page['page_number']} ---")

    for item in detected:

        if item["is_heading"]:
            print(
                f"{item['section_number']} "
                f"{item['heading']}"
            )

        elif item["line"].strip():
            print(
                f"  [{item['section']} > "
                f"{item['subsection']} > "
                f"{item['sub_subsection']}] "
                f"{item['line'][:80]}"
            )