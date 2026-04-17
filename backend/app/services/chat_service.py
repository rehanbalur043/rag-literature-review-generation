import json, logging
from .retrieval_service import RetrievalService
from .llm_service import LLMService
from ..prompts.answer_generation import ANSWER_GENERATION_PROMPT
from ..prompts.unsupported_claim_checking import UNSUPPORTED_CLAIM_CHECKING_PROMPT
from ..models.models import RetrievalTrace

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self):
        self.retrieval = RetrievalService()
        self.llm       = LLMService()

    async def answer(self, question: str, workspace_id: str,
                     session_id: str, db) -> dict:
        retrieval = self.retrieval.retrieve(question, workspace_id, top_k=10)
        context   = self._context(retrieval["chunks"])

        try:
            raw  = self.llm.chat(ANSWER_GENERATION_PROMPT,
                                  f"Question: {question}\n\nEvidence:\n{context[:4000]}",
                                  json_mode=True)
            data = json.loads(raw)
        except Exception as e:
            data = {"answer": str(e), "used_chunk_ids": [],
                    "grounded": False, "insufficient_evidence": True}

        try:
            grounded = json.loads(self.llm.chat(
                UNSUPPORTED_CLAIM_CHECKING_PROMPT,
                f"Answer: {data.get('answer','')}\n\nEvidence:\n{context[:2000]}",
                json_mode=True)).get("overall_grounded", True)
        except Exception:
            grounded = data.get("grounded", True)

        citations = [
            {"chunk_id": c["chunk_id"],
             "document_title": c["metadata"].get("document_title", ""),
             "page": c["metadata"].get("page_start", ""),
             "quote": c["chunk_text"][:200],
             "relevance_score": c["semantic_score"]}
            for c in retrieval["chunks"][:5]]

        db.add(RetrievalTrace(
            workspace_id=workspace_id,
            query_original=retrieval["query_original"],
            query_rewritten=retrieval["query_rewritten"],
            retrieved_chunk_ids=[c["chunk_id"] for c in retrieval["chunks"]],
            reranked_chunk_ids=[c["chunk_id"] for c in retrieval["chunks"][:5]],
            scores={"semantic": [c["semantic_score"] for c in retrieval["chunks"]]},
            latency_ms=retrieval["latency_ms"]))
        db.commit()

        return {"answer": data.get("answer", ""), "citations": citations,
                "retrieval_trace": {"query_original": retrieval["query_original"],
                                     "query_rewritten": retrieval["query_rewritten"],
                                     "latency_ms": retrieval["latency_ms"]},
                "grounded": grounded,
                "insufficient_evidence": data.get("insufficient_evidence", False),
                "confidence_score": 0.8 if grounded else 0.4}

    def _context(self, chunks: list) -> str:
        return "\n\n".join(
            f"[{c['chunk_id']}] ({c['metadata'].get('document_title','?')}) "
            f"{c['chunk_text']}" for c in chunks)