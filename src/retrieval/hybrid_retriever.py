class HybridRetriever:

    def __init__(
        self,
        semantic_retriever,
        keyword_retriever,
        rrf_k: int = 60
    ):
        self.semantic_retriever = semantic_retriever
        self.keyword_retriever = keyword_retriever
        self.rrf_k = rrf_k
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        candidate_k: int = 10,
        document_name: str | None = None
    ):
        semantic_results = self.semantic_retriever.retrieve(
            query=query,
            top_k=candidate_k,
            document_name=document_name
        )
        keyword_results = self.keyword_retriever.retrieve(
            query=query,
            top_k=candidate_k,
            document_name=document_name
        )
        fused_results = {}
        retrieval_sources = [
            ("semantic", semantic_results),
            ("keyword", keyword_results)
        ]
        for source_name, results in retrieval_sources:
            for rank, result in enumerate(results, start=1):
                chunk_id = result["chunk_id"]
                if chunk_id not in fused_results:
                    fused_results[chunk_id] = {
                        "chunk_id": chunk_id,
                        "text": result["text"],
                        "metadata": result["metadata"],
                        "rrf_score": 0.0,
                        "semantic_rank": None,
                        "keyword_rank": None,
                        "distance": None,
                        "bm25_score": None
                    }
                fused_results[chunk_id]["rrf_score"] += (
                    1.0 / (self.rrf_k + rank)
                )
                if source_name == "semantic":
                    fused_results[chunk_id]["semantic_rank"] = rank
                    fused_results[chunk_id]["distance"] = result.get("distance")
                else:
                    fused_results[chunk_id]["keyword_rank"] = rank
                    fused_results[chunk_id]["bm25_score"] = result.get("score")
        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["rrf_score"],
            reverse=True
        )
        return ranked_results[:top_k]