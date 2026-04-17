import logging
from .parser_service import ParserService
from .chunker_service import ChunkerService
from .embedding_service import LocalEmbeddingProvider
from .vector_index_service import VectorIndexService
from ..models.base import SessionLocal
from ..models.models import Document, DocumentSection
import os

logger     = logging.getLogger(__name__)
CHROMA_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

def run_ingestion(doc_id: str, file_path: str, file_type: str):
    db  = SessionLocal()
    doc = None
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            return
        doc.status = "processing"
        db.commit()

        parser   = ParserService()
        chunker  = ChunkerService(max_tokens=512, overlap_tokens=128)
        embedder = LocalEmbeddingProvider()
        index    = VectorIndexService(persist_dir=CHROMA_DIR)

        parsed         = parser.parse(file_path, file_type)
        doc.title      = parsed.title
        doc.authors    = parsed.authors
        doc.year       = parsed.year
        doc.page_count = parsed.page_count

        for i, sec in enumerate(parsed.sections):
            db.add(DocumentSection(
                document_id=doc_id, heading=sec.heading, level=sec.level,
                content=sec.content, page_start=sec.page_start,
                page_end=sec.page_end, order_index=i))

        chunks         = chunker.chunk_document(parsed, doc_id=doc_id)
        embeddings     = embedder.embed([c.chunk_text for c in chunks])
        index.index_chunks(chunks, embeddings)

        doc.chunk_count = len(chunks)
        doc.status      = "indexed"
        db.commit()
        logger.info(f"Ingested doc {doc_id}: {len(chunks)} chunks")

    except Exception as e:
        logger.error(f"Ingestion failed for {doc_id}: {e}")
        if doc:
            doc.status        = "failed"
            doc.error_message = str(e)
            db.commit()
    finally:
        db.close()