import json

from pathlib import Path
from src.vectorstore.chroma_store import ChromaStore

dataset_path = Path("data/processed/evaluation_dataset.json")

with open(dataset_path, "r", encoding="utf-8") as file:
    evaluation_data = json.load(file)

vector_store = ChromaStore()

stored_data = vector_store.collection.get(
    include=["documents", "metadatas"]
)

chunk_ids = set(stored_data["ids"])

print("\n========== DATASET VALIDATION ==========")

for item in evaluation_data:

    question = item["question"]
    relevant_ids = item["relevant_chunk_ids"]

    missing_ids = [
        chunk_id
        for chunk_id in relevant_ids
        if chunk_id not in chunk_ids
    ]

    print("\nQuestion:", question)

    if missing_ids:
        print("MISSING CHUNKS:", missing_ids)
    else:
        print("All chunk IDs exist.")

print("\nTotal questions:", len(evaluation_data))
