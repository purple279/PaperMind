import json

from pathlib import Path

from src.embeddings.embedder import Embedder
from src.vectorstore.chroma_store import ChromaStore

from src.retrieval.retriever import Retriever
from src.retrieval.keyword_search import KeywordRetriever
from src.retrieval.hybrid_retriever import HybridRetriever

from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank
)

dataset_path = Path("data/processed/evaluation_dataset.json")

with open(dataset_path, "r", encoding="utf-8") as file:
    evaluation_data = json.load(file)

vector_store = ChromaStore(collection_name="research_papers")
embedder = Embedder()

semantic_retriever = Retriever(vector_store, embedder)
keyword_retriever = KeywordRetriever(vector_store)

hybrid_retriever = HybridRetriever(
    semantic_retriever,
    keyword_retriever
)

retrievers = {
    "Semantic": semantic_retriever,
    "BM25": keyword_retriever,
    "Hybrid": hybrid_retriever
}

TOP_K = 5
CANDIDATE_K = 20

overall_results = {}

for retriever_name, retriever in retrievers.items():

    print(f"\n{'=' * 60}")
    print(f"EVALUATING: {retriever_name}")
    print("=" * 60)

    precision_scores = []
    recall_scores = []
    mrr_scores = []

    for item in evaluation_data:

        question = item["question"]
        relevant_ids = item["relevant_chunk_ids"]

        # Retrieve chunks
        if retriever_name == "Hybrid":

            results = retriever.retrieve(
                query=question,
                top_k=TOP_K,
                candidate_k=CANDIDATE_K
            )

        else:

            results = retriever.retrieve(
                query=question,
                top_k=TOP_K
            )

        retrieved_ids = [
            result["chunk_id"]
            for result in results
        ]

        precision = precision_at_k(
            retrieved_ids,
            relevant_ids,
            TOP_K
        )

        recall = recall_at_k(
            retrieved_ids,
            relevant_ids,
            TOP_K
        )

        mrr = reciprocal_rank(
            retrieved_ids,
            relevant_ids
        )

        precision_scores.append(precision)
        recall_scores.append(recall)
        mrr_scores.append(mrr)

        print(f"\nQuestion: {question}")
        print("Retrieved:", retrieved_ids)
        print("Expected:", relevant_ids)

        print(f"Precision@{TOP_K}: {precision:.3f}")
        print(f"Recall@{TOP_K}: {recall:.3f}")
        print(f"MRR: {mrr:.3f}")

    overall_results[retriever_name] = {
        "Precision@5": sum(precision_scores) / len(precision_scores),
        "Recall@5": sum(recall_scores) / len(recall_scores),
        "MRR": sum(mrr_scores) / len(mrr_scores)
    }

print("\n\n========== FINAL RETRIEVAL COMPARISON ==========")

for name, metrics in overall_results.items():

    print(f"\n{name}")

    for metric_name, score in metrics.items():
        print(f"{metric_name}: {score:.3f}")
