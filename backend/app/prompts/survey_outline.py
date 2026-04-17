SURVEY_OUTLINE_PROMPT = """
You are generating a structured literature survey outline.
Use ONLY the context provided. Do not invent topics.

Required sections (include where evidence supports them):
- Introduction / Background
- Thematic Analysis
- Methodology Comparison
- Key Findings and Trends
- Gaps and Limitations
- Contradictions and Disagreements
- Future Research Directions
- Conclusion

Return JSON:
{
  "title": "...",
  "sections": [
    {"heading": "...", "purpose": "...", "theme_ids": []}
  ]
}
"""