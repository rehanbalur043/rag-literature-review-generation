# smoke_test.py  — Phase 1 quick validation
import sys
sys.path.insert(0, '.')

from backend.app.services.parser_service import ParserService
from backend.app.services.chunker_service import ChunkerService
from backend.app.services.embedding_service import LocalEmbeddingProvider
from backend.app.services.vector_index_service import VectorIndexService
import shutil, os

print("=== PHASE 1 SMOKE TEST ===\n")

# 1. Parse
parser = ParserService()
doc = parser.parse('uploads/sample_paper_1.txt', 'txt')
assert doc.full_text, "full_text is empty!"
print(f"[1] PASS  Parser   | Title: {doc.title[:50]}  | Year: {doc.year}")

# 2. Chunk
chunker = ChunkerService(max_tokens=256, overlap_tokens=64)
chunks = chunker.chunk_document(doc, doc_id='smoke-doc-1')
assert len(chunks) > 0, "No chunks produced!"
print(f"[2] PASS  Chunker  | Chunks: {len(chunks)}  | First section: '{chunks[0].section_title}'")

# 3. Embed
embedder = LocalEmbeddingProvider()
embeddings = embedder.embed([c.chunk_text for c in chunks])
assert len(embeddings) == len(chunks), "Embedding count mismatch!"
assert len(embeddings[0]) > 100, "Embedding dimension too small!"
print(f"[3] PASS  Embedder | Vectors: {len(embeddings)}  | Dimensions: {len(embeddings[0])}")

# 4. Index
index = VectorIndexService(persist_dir='./smoke_chroma')
index.index_chunks(chunks, embeddings)
count = index.count()
assert count > 0, "Nothing indexed in Chroma!"
print(f"[4] PASS  Chroma   | Indexed: {count} chunks")

# 5. Retrieve
q_emb = embedder.embed(['attention mechanism transformer'])[0]
results = index.query(q_emb, top_k=3)
ids = results['ids'][0]
assert len(ids) > 0, "No results returned!"
print(f"[5] PASS  Retrieval| Retrieved: {len(ids)} chunks")
print(f"          Top chunk ID: {ids[0]}")

# 6. Second document
doc2 = parser.parse('uploads/sample_paper_2.txt', 'txt')
chunks2 = chunker.chunk_document(doc2, doc_id='smoke-doc-2')
emb2 = embedder.embed([c.chunk_text for c in chunks2])
index.index_chunks(chunks2, emb2)
print(f"[6] PASS  Multi-doc| Added {len(chunks2)} chunks from Paper 2")

# 7. Delete document
index.delete_document('smoke-doc-1')
results_after = index.query(q_emb, top_k=10)
remaining_docs = set(m['doc_id'] for m in results_after['metadatas'][0])
assert 'smoke-doc-1' not in remaining_docs, "Delete failed!"
print(f"[7] PASS  Delete   | smoke-doc-1 removed, remaining doc_ids: {remaining_docs}")

# Cleanup
shutil.rmtree('./smoke_chroma', ignore_errors=True)

print("\n=== ALL 7 SMOKE TESTS PASSED ✓ ===")
print("Phase 1 pipeline is working correctly.")