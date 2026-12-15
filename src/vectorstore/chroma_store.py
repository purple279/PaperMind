import chromadb
import json

class ChromaStore:

    def __init__(
        self,
        database_path="data/chroma_db",
        collection_name="research_papers"
    ):

        self.client = chromadb.PersistentClient(
            path=database_path
        )

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(self, chunks, embeddings):

        ids = []
        documents = []
        metadatas = []

        for chunk in chunks:

            ids.append(chunk["chunk_id"])
            documents.append(chunk["text"])

            metadatas.append({
                "document_name": chunk["document_name"],
                "section": chunk["section"],
                "page_start": int(chunk["page_start"]),
                "page_end": int(chunk["page_end"]),
                "token_count": int(chunk["token_count"]),
                "content_types": json.dumps(chunk["content_types"]),
                "element_ids": json.dumps(chunk["element_ids"])
            })

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings.tolist(),
            metadatas=metadatas
        )

        return self.collection.count()

    def delete_document(self, document_name):
        self.collection.delete(
            where={"document_name": document_name}
        )
