# backend/app/services/vector_index_service.py

import chromadb


class VectorIndexService:

    def __init__(self, persist_dir: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="rag_chunks",
            metadata={"hnsw:space": "cosine"}
        )

    def index_chunks(self, chunks: list, embeddings: list):
        ids   = [c.chunk_id for c in chunks]
        docs  = [c.chunk_text for c in chunks]
        metas = [{
            "doc_id":         c.doc_id,
            "document_title": c.document_title,
            "section_title":  c.section_title,
            "page_start":     c.page_range[0],
            "page_end":       c.page_range[1],
            "token_count":    c.token_count,
            "year":           c.year or 0
        } for c in chunks]
        self.collection.upsert(
            ids=ids, documents=docs,
            embeddings=embeddings, metadatas=metas
        )

    def query(self, query_embedding: list, top_k: int = 10,
              filters: dict = None) -> dict:
        kwargs = dict(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.collection.count() or 1),
            include=["documents", "metadatas", "distances"]
        )
        if filters:
            kwargs["where"] = filters
        return self.collection.query(**kwargs)

    def delete_document(self, doc_id: str):
        self.collection.delete(where={"doc_id": doc_id})

    def count(self) -> int:
        return self.collection.count()