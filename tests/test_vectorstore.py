from src.chunking.chunker import chunk_pdf
from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore

chunks = chunk_pdf(
    "data/papers/attention-is-all-you-need.pdf"
)

embedder = Embedder()

texts = [
    chunk["text"]
    for chunk in chunks
]

embeddings = embedder.generate_embeddings(texts)

vector_store = ChromaStore()

total = vector_store.add_chunks(
    chunks,
    embeddings
)

print("\nVECTOR DATABASE REPORT")
print("Total stored chunks:", total)