from sentence_transformers import SentenceTransformer
import numpy as np

class Embedder:
    def __init__(
            self,
            model_name = "BAAI/bge-small-en-v1.5"
    ):
        self.model = SentenceTransformer(model_name)
    def generate_embeddings(self, texts : list[str]):
        embeddings = self.model.encode(
            texts,
            batch_size = 16,
            show_progress_bar = True,
            normalize_embeddings = True
        )
        return np.asarray(embeddings)
    def generate_embedding(self, text: str):
        embedding = self.model.encode(
            text,
            normalize_embeddings=True
        )
        return np.asarray(embedding)
