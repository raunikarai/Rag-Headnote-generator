# retrieval/retriever.py

from sentence_transformers import SentenceTransformer
from config.settings import EMBEDDING_MODEL, TOP_K


class Retriever:
    def __init__(self, vector_store):
        self.model = SentenceTransformer(EMBEDDING_MODEL)
        self.store = vector_store

    def retrieve(self, query: str, section: str):
        embedding = self.model.encode(query).tolist()

        return self.store.search(
            query_vector=embedding,
            top_k=TOP_K,
            section=section
        )
