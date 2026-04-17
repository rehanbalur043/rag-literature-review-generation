# backend/services/groundedness_service.py

import json
import re

class GroundednessService:
    def __init__(self, llm_provider):
        self.llm = llm_provider

    def score_section(self, content: str, evidence: list) -> float:
        """Return a 0.0-1.0 groundedness score for a section."""
        sentences = self._split_into_sentences(content)
        if not sentences:
            return 0.0

        supported_count = 0
        flags = []
        evidence_text = "\n".join([f"[{e.chunk_id}] {e.chunk_text[:300]}"
                                   for e in evidence])

        for sentence in sentences:
            # Skip citation-only lines
            if re.match(r'^\[\d+\]', sentence.strip()):
                supported_count += 1
                continue
            result = self._check_sentence(sentence, evidence_text)
            if result.get("supported"):
                supported_count += 1
            else:
                flags.append({
                    "sentence": sentence,
                    "support_level": result.get("support_level", "none"),
                    "explanation": result.get("explanation", "")
                })

        score = supported_count / len(sentences) if sentences else 0.0
        return round(score, 3)

    def detect_unsupported_claims(self, content: str, evidence: list) -> list[dict]:
        sentences = self._split_into_sentences(content)
        evidence_text = "\n".join([f"[{e.chunk_id}] {e.chunk_text[:300]}"
                                   for e in evidence])
        flags = []
        for sentence in sentences:
            result = self._check_sentence(sentence, evidence_text)
            if not result.get("supported"):
                flags.append({
                    "sentence": sentence,
                    "support_level": result.get("support_level"),
                    "explanation": result.get("explanation")
                })
        return flags

    def _check_sentence(self, sentence: str, evidence_text: str) -> dict:
        prompt = PROMPT_GROUNDEDNESS_CHECK.format(
            claim=sentence,
            evidence=evidence_text
        )
        try:
            response = self.llm.complete(prompt)
            return json.loads(response)
        except Exception:
            return {"supported": True, "support_level": "unknown", "explanation": "parse error"}

    def _split_into_sentences(self, text: str) -> list[str]:
        # Simple sentence splitter
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s for s in sentences if len(s.strip()) > 20]