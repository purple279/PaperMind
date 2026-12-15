import re
from rank_bm25 import BM25Okapi

class KeywordRetriever:
    def __init__(self, vector_store):
        self.collection = vector_store.collection
        stored_data = self.collection.get(
            include=["documents", "metadatas"]
        )
        self.ids = stored_data["ids"]
        self.documents = stored_data["documents"]
        self.metadatas = stored_data["metadatas"]
        if not self.documents:
            raise ValueError("No documents found in ChromaDB.")
        tokenized_documents = [
            self.tokenize(document)
            for document in self.documents
        ]
        self.bm25 = BM25Okapi(tokenized_documents)
    @staticmethod
    def tokenize(text):
        return re.findall(
            r"\b\w+\b",
            text.lower()
        )
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        document_name: str | None = None
    ):
        query_tokens = self.tokenize(query)
        scores = self.bm25.get_scores(query_tokens)
        ranked_indices = sorted(
            range(len(scores)),
            key=lambda index: scores[index],
            reverse=True
        )
        retrieved_chunks = []
        for index in ranked_indices:
            score = float(scores[index])
            if score <= 0:
                continue
            metadata = self.metadatas[index]
            if document_name and metadata["document_name"] != document_name:
                continue
            retrieved_chunks.append({
                "chunk_id": self.ids[index],
                "text": self.documents[index],
                "metadata": metadata,
                "score": score
            })
            if len(retrieved_chunks) == top_k:
                break
        return retrieved_chunks
