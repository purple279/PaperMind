from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore

from src.retrieval.retriever import Retriever
from src.retrieval.keyword_search import KeywordRetriever
from src.retrieval.hybrid_retriever import HybridRetriever

vector_store = ChromaStore()
embedder = Embedder()

semantic_retriever = Retriever(vector_store, embedder)
keyword_retriever = KeywordRetriever(vector_store)

hybrid_retriever = HybridRetriever(
    semantic_retriever,
    keyword_retriever
)

query = "What is multi-head attention?"

results = hybrid_retriever.retrieve(
    query=query,
    top_k=5,
    candidate_k=10
)

print("\n========== HYBRID RETRIEVAL REPORT ==========")

for index, result in enumerate(results, start=1):

    print(f"\nRank: {index}")
    print("Chunk ID:", result["chunk_id"])
    print("Section:", result["metadata"]["section"])

    print("RRF Score:", round(result["rrf_score"], 6))
    print("Semantic Rank:", result["semantic_rank"])
    print("Keyword Rank:", result["keyword_rank"])

    print("Cosine Distance:", result["distance"])
    print("BM25 Score:", result["bm25_score"])

    print("\nText:")
    print(result["text"][:500])

    print("-" * 60)
