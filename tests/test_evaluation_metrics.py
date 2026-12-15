from src.evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank
)

retrieved_ids = [
    "chunk_9",
    "chunk_12",
    "chunk_14",
    "chunk_13",
    "chunk_33"
]

relevant_ids = [
    "chunk_12",
    "chunk_13"
]


print("Precision@5:", precision_at_k(
    retrieved_ids, relevant_ids, k=5
))

print("Recall@5:", recall_at_k(
    retrieved_ids, relevant_ids, k=5
))

print("MRR:", reciprocal_rank(
    retrieved_ids, relevant_ids
))
