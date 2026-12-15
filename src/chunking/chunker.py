import pymupdf
from pathlib import Path


def chunk_pdf(
    pdf_path: str,
    document_name: str | None = None,
    max_tokens: int = 400,
    min_tokens: int = 120
) -> list[dict]:

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if document_name is None:
        document_name = pdf_path.stem

    with pymupdf.open(pdf_path) as document:

        # Use PyMuPDF's built-in layout-aware chunking.
        chunked_document = document.to_chunks(
            max_tokens=max_tokens,
            min_tokens=min_tokens,
            tokenizer="cl100k_base",
            respect_section_starts=True,
            table_mode="preserve"
        )

        raw_chunks = chunked_document.to_dicts()

    results = []

    for index, chunk in enumerate(raw_chunks):

        metadata = chunk["metadata"]

        section_path = metadata.get("section_path", [])

        results.append({
            "chunk_id": f"{document_name}_{index}",
            "document_name": document_name,
            "text": chunk["text"],
            "contextualized_text": chunk.get(
                "tagged_content",
                chunk["text"]
            ),
            "section": (
                " > ".join(section_path)
                if section_path else "Unknown"
            ),
            "page_start": metadata.get("page_start"),
            "page_end": metadata.get("page_end"),
            "token_count": metadata.get("token_count"),
            "content_types": metadata.get("types", []),
            "element_ids": metadata.get("element_ids", [])
        })

    return results
