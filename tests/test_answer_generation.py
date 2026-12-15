from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore
from src.retrieval.retriever import Retriever
from src.retrieval.keyword_search import KeywordRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.generation.answer_generator import AnswerGenerator

store = ChromaStore()
embedder = Embedder()

semantic = Retriever(store, embedder)
keyword = KeywordRetriever(store)
hybrid = HybridRetriever(semantic, keyword)

generator = AnswerGenerator()

question = "What is multi-head attention?"

retrieved_chunks = hybrid.retrieve(
    query=question,
    top_k=5,
    candidate_k=20
)

result = generator.generate_answer(
    question=question,
    retrieved_chunks=retrieved_chunks
)

verification = generator.verify_answer(
    answer=result["answer"],
    citations=result["citations"],
    retrieved_chunks=retrieved_chunks
)

print("\nQUESTION:")
print(question)

print("\nGENERATED ANSWER:")
print(result["answer"])

print("\nVALIDATED CITATIONS:")
for citation in result["citations"]:
    print(
        f"Chunk: {citation['chunk_id']} | "
        f"Document: {citation['document_name']} | "
        f"Pages: {citation['page_start']}-{citation['page_end']} | "
        f"Section: {citation['section']}"
    )

print("\nEVIDENCE VERIFICATION:")
print("Status:", verification["status"])
print("Reason:", verification["reason"])
