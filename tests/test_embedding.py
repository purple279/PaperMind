from src.chunking.chunker import chunk_pdf
from src.embeddings.embedder import Embedder

chunks = chunk_pdf(
    "data/papers/attention-is-all-you-need.pdf"
)

embedder = Embedder()

texts = [
    chunk["text"]
    for chunk in chunks
]

vectors = embedder.generate_embeddings(texts)

print("\nEMBEDDING REPORT")
print("Number of chunks:", len(chunks))
print("Embedding shape:", vectors.shape)
print("First vector dimensions:", vectors[0][:10])
print("Vector data type:", vectors.dtype)
