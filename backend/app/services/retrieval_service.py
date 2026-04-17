import time, json, logging
from .embedding_service import LocalEmbeddingProvider
from .vector_index_service import VectorIndexService
from .llm_service import LLMService
from ..prompts.query_rewriting import QUERY_REWRITING_PROMPT
import os

logger     = logging.getLogger(__name__)
CHROMA_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

class RetrievalService:
    def __init__(self):
        self.embedder = LocalEmbeddingProvider()
        self.index    = VectorIndexService(persist_dir=CHROMA_DIR)
        self.llm      = LLMService()

    def retrieve(self, query: str, workspace_id: str, top_k: int = 10) -> dict:
        t0 = time.time()
        try:
            rw_raw    = self.llm.chat(QUERY_REWRITING_PROMPT,
                                      f"Rewrite: {query}", json_mode=True)
            rewritten = json.loads(rw_raw).get("rewritten_query", query)
        except Exception:
            rewritten = query

        q_emb   = self.embedder.embed([rewritten])[0]
        results = self.index.query(q_emb, top_k=top_k,
                                   filters={"doc_id": {"$ne": ""}})

        chunk_ids = results["ids"][0]
        docs      = results["documents"][0]
        metas     = results["metadatas"][0]
        distances = results["distances"][0]

        scored_chunks = [
            {"chunk_id": cid, "chunk_text": doc, "metadata": meta,
             "semantic_score": round(1 - dist, 4), "rank": i + 1}
            for i, (cid, doc, meta, dist)
            in enumerate(zip(chunk_ids, docs, metas, distances))
        ]

        return {"query_original": query, "query_rewritten": rewritten,
                "chunks": scored_chunks,
                "latency_ms": round((time.time() - t0) * 1000, 2)}