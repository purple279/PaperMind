from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker

pdf_path = "data/papers/attention_is_all_you_need.pdf"

converter = DocumentConverter()

result = converter.convert(pdf_path)

doc = result.document

chunker = HybridChunker()

chunks = list(chunker.chunk(dl_doc=doc))

print("Total chunks:", len(chunks))

for i, chunk in enumerate(chunks[:5]):
    print(f"\nChunk {i}")
    print(chunk.text)
    print(chunk.meta)