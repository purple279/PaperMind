from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore
from src.retrieval.retriever import Retriever

embedder = Embedder()

vector_store = ChromaStore()

retriever = Retriever(
    vector_store=vector_store,
    embedder=embedder
)

query = "What is multi-head attention?"

results = retriever.retrieve(
    query=query,
    top_k=5
)

print("\nRETRIEVAL REPORT")

for index, result in enumerate(results, start=1):

    metadata = result["metadata"]

    print(f"\nResult {index}")
    print("Chunk ID:", result["chunk_id"])
    print("Document:", metadata["document_name"])
    print("Section:", metadata["section"])
    print("Pages:", metadata["page_start"], "-", metadata["page_end"])
    print("Distance:", round(result["distance"], 4))
    print("Text:", result["text"][:500])
