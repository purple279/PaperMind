from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore
from src.retrieval.retriever import Retriever
from src.retrieval.keyword_search import KeywordRetriever
from src.retrieval.hybrid_retriever import HybridRetriever
from src.retrieval.reranker import CrossEncoderReranker

from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank
)

import json

TOP_K = 5
CANDIDATE_K = 20

store = ChromaStore()
embedder = Embedder()

semantic = Retriever(store, embedder)
keyword = KeywordRetriever(store)

hybrid = HybridRetriever(semantic, keyword)
reranker = CrossEncoderReranker()

with open(
    "data/processed/evaluation_dataset.json",
    "r",
    encoding="utf-8"
) as file:
    dataset = json.load(file)

precision_scores = []
recall_scores = []
mrr_scores = []

for item in dataset:
    question = item["question"]
    relevant_ids = item["relevant_chunk_ids"]

    candidates = hybrid.retrieve(
        query=question,
        top_k=CANDIDATE_K,
        candidate_k=CANDIDATE_K
    )

    results = reranker.rerank(
        query=question,
        candidates=candidates,
        top_k=TOP_K
    )

    retrieved_ids = [
        result["chunk_id"] for result in results
    ]

    p = precision_at_k(retrieved_ids, relevant_ids, TOP_K)
    r = recall_at_k(retrieved_ids, relevant_ids, TOP_K)
    m = reciprocal_rank(retrieved_ids, relevant_ids)

    precision_scores.append(p)
    recall_scores.append(r)
    mrr_scores.append(m)

    print("\nQuestion:", question)
    print("Retrieved:", retrieved_ids)
    print("Expected:", relevant_ids)
    print("Precision@5:", round(p, 3))
    print("Recall@5:", round(r, 3))
    print("MRR:", round(m, 3))

print("\n========== RERANKER RESULTS ==========")
print("Precision@5:", round(sum(precision_scores) / len(precision_scores), 3))
print("Recall@5:", round(sum(recall_scores) / len(recall_scores), 3))
print("MRR:", round(sum(mrr_scores) / len(mrr_scores), 3))
