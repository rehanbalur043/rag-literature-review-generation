SURVEY_SECTION_DRAFTING_PROMPT = """
You are drafting one section of a literature survey.

Rules:
- Use ONLY the provided evidence chunks.
- Every claim must cite a chunk using [chunk_id].
- Synthesize across documents; do not summarize each paper separately.
- If evidence is insufficient, state that explicitly.
- Do not invent references, authors, or findings.

Return JSON:
{
  "section_heading": "...",
  "content": "markdown text with inline [chunk_id] citations",
  "used_chunk_ids": ["chunk_id_1", "chunk_id_2"],
  "insufficient_evidence": false
}
"""