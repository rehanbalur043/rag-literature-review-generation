# backend/app/services/chunker_service.py

from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4
from datetime import datetime, timezone
import tiktoken


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    document_title: str
    authors: list
    year: Optional[int]
    section_title: str
    page_range: tuple
    chunk_text: str
    token_count: int
    references_in_chunk: list
    embedding_model: str
    ingestion_timestamp: str
    vector_id: Optional[str] = None


class ChunkerService:

    def __init__(self, max_tokens: int = 512, overlap_tokens: int = 128):
        self.max_tokens    = max_tokens
        self.overlap_tokens = overlap_tokens
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            self.tokenizer = None

    def _count_tokens(self, text: str) -> int:
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        return len(text.split())   # fallback: word count

    def _encode(self, text: str) -> list:
        if self.tokenizer:
            return self.tokenizer.encode(text)
        return text.split()        # fallback

    def _decode(self, tokens: list) -> str:
        if self.tokenizer:
            return self.tokenizer.decode(tokens)
        return " ".join(tokens)    # fallback

    def chunk_document(self, parsed_doc, doc_id: str) -> list:
        if parsed_doc.sections:
            chunks = self._chunk_by_sections(parsed_doc, doc_id)
            if chunks:
                return chunks
        return self._sliding_window_chunk(parsed_doc, doc_id)

    def _chunk_by_sections(self, parsed_doc, doc_id: str) -> list:
        chunks = []
        for section in parsed_doc.sections:
            text = section.content.strip()
            if not text:
                continue
            tokens = self._encode(text)
            if len(tokens) <= self.max_tokens:
                chunks.append(self._make_chunk(text, doc_id, parsed_doc, section))
            else:
                for sub in self._split_with_overlap(tokens):
                    chunks.append(self._make_chunk(sub, doc_id, parsed_doc, section))
        return chunks

    def _sliding_window_chunk(self, parsed_doc, doc_id: str) -> list:
        tokens  = self._encode(parsed_doc.full_text)
        chunks  = []
        step    = self.max_tokens - self.overlap_tokens
        step    = max(step, 64)
        for i in range(0, len(tokens), step):
            window = tokens[i: i + self.max_tokens]
            text   = self._decode(window)
            ts     = datetime.now(timezone.utc).isoformat()
            chunks.append(Chunk(
                chunk_id=str(uuid4()),
                doc_id=doc_id,
                document_title=parsed_doc.title or parsed_doc.filename,
                authors=parsed_doc.authors,
                year=parsed_doc.year,
                section_title="(unstructured)",
                page_range=(1, parsed_doc.page_count),
                chunk_text=text,
                token_count=len(window),
                references_in_chunk=[],
                embedding_model="",
                ingestion_timestamp=ts
            ))
        return chunks

    def _split_with_overlap(self, tokens: list) -> list:
        parts = []
        step  = self.max_tokens - self.overlap_tokens
        step  = max(step, 64)
        for i in range(0, len(tokens), step):
            parts.append(self._decode(tokens[i: i + self.max_tokens]))
        return parts

    def _make_chunk(self, text: str, doc_id: str, parsed_doc, section) -> Chunk:
        ts = datetime.now(timezone.utc).isoformat()
        return Chunk(
            chunk_id=str(uuid4()),
            doc_id=doc_id,
            document_title=parsed_doc.title or parsed_doc.filename,
            authors=parsed_doc.authors,
            year=parsed_doc.year,
            section_title=section.heading,
            page_range=(section.page_start, section.page_end),
            chunk_text=text,
            token_count=self._count_tokens(text),
            references_in_chunk=[],
            embedding_model="",
            ingestion_timestamp=ts
        )