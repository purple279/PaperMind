class Retriever:
    def __init__(self, vector_store, embedder):
        self.vector_store = vector_store
        self.embedder = embedder

    def retrieve(
            self,
            query : str,
            top_k : int = 5,
            document_name : str | None = None
    ):
        query_embedding = self.embedder.generate_embedding(query)
        where_filter = None
        if document_name:
            where_filter = {
                "document_name" : document_name
            }
        results = self.vector_store.collection.query(
            query_embeddings = [query_embedding.tolist()],
            n_results = top_k,
            where = where_filter,
            include = [
                "documents",
                "metadatas",
                "distances"
            ]
        )
        retieved_chunks = []
        for index in range(len(results['documents'][0])):
            retieved_chunks.append({
                "chunk_id" : results['ids'][0][index],
                "text" : results['documents'][0][index],
                "metadata" : results['metadatas'][0][index],
                "distance" : results['distances'][0][index]
            })
        return retieved_chunks