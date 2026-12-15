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

chunks = {}

for index, chunk_id in enumerate(stored_data["ids"]):

    chunks[chunk_id] = {
        "text": stored_data["documents"][index],
        "metadata": stored_data["metadatas"][index]
    }

print("\n========== RELEVANCE LABEL INSPECTION ==========")

for question_index, item in enumerate(evaluation_data, start=1):

    print("\n" + "=" * 70)
    print(f"QUESTION {question_index}: {item['question']}")

    for chunk_id in item["relevant_chunk_ids"]:

        chunk = chunks.get(chunk_id)

        if chunk is None:
            print(f"\nMissing chunk: {chunk_id}")
            continue

        print(f"\nChunk ID: {chunk_id}")
        print("Section:", chunk["metadata"]["section"])
        print("Text:")
        print(chunk["text"][:600])


print("\nTotal questions:", len(evaluation_data))