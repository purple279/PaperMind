from src.vectorstore.chroma_store import ChromaStore
from src.retrieval.keyword_search import KeywordRetriever

vector_store = ChromaStore()

keyword_retriever = KeywordRetriever(vector_store)

query = "Multi-Head Attention"

results = keyword_retriever.retrieve(
    query=query,
    top_k=5
)

print("\nKEYWORD RETRIEVAL REPORT")

for index, result in enumerate(results, start=1):

    metadata = result["metadata"]

    print(f"\nResult {index}")
    print("Chunk ID:", result["chunk_id"])
    print("Document:", metadata["document_name"])
    print("Section:", metadata["section"])
    print("Pages:", metadata["page_start"], "-", metadata["page_end"])
    print("BM25 Score:", round(result["score"], 4))
    print("Text:", result["text"][:500])
