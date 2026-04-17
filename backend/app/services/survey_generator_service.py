import json
import logging
import re

from .retrieval_service import RetrievalService
from .llm_service import LLMService
from ..prompts.survey_outline import SURVEY_OUTLINE_PROMPT
from ..prompts.survey_section_drafting import SURVEY_SECTION_DRAFTING_PROMPT
from ..prompts.contradiction_analysis import CONTRADICTION_ANALYSIS_PROMPT
from ..models.models import Survey, SurveySection, Document

logger = logging.getLogger(__name__)


class SurveyGeneratorService:

    def __init__(self):
        self.retrieval = RetrievalService()
        self.llm       = LLMService()

    # ── Internal context for LLM prompts ONLY — never shown to users ──

    def _context(self, chunks: list) -> str:
        return "\n\n".join(
            f"[{c['chunk_id']}] ({c['metadata'].get('document_title','?')}, "
            f"p.{c['metadata'].get('page_start','?')}) {c['chunk_text']}"
            for c in chunks)

    # ── Clean readable content from chunks (LLM fallback) ─────────────

    def _clean_content(self, chunks: list, heading: str) -> str:
        if not chunks:
            return f"Insufficient evidence found for '{heading}'."

        seen  = set()
        paras = []

        for chunk in chunks:
            text = chunk.get("chunk_text", "").strip()
            if not text or text in seen:
                continue

            lines = [
                l.strip() for l in text.split("\n")
                if l.strip()
                and not l.strip().startswith("Title:")
                and not l.strip().startswith("Authors:")
                and not l.strip().startswith("Year:")
                and not l.strip().startswith("Abstract:")
            ]
            clean = " ".join(lines).strip()
            if len(clean) < 20:
                continue

            seen.add(text)
            meta   = chunk.get("metadata", {})
            source = meta.get("document_title", "")
            year   = meta.get("year", "")
            ref    = f" ({source}, {year})" if source else ""
            paras.append(f"{clean}{ref}")

        return "\n\n".join(paras) if paras else f"Insufficient evidence found for '{heading}'."

    # ── Strip leaked chunk IDs from any string ─────────────────────────

    @staticmethod
    def _strip_ids(text: str) -> str:
        text = re.sub(r'\[[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\]\s*\([^)]*\)\s*', '', text)
        text = re.sub(r'\[[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\]', '', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    # ── Safe JSON parser ───────────────────────────────────────────────

    @staticmethod
    def _parse(raw: str, fallback: dict) -> dict:
        if not raw or not raw.strip():
            return fallback
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = "\n".join(
                l for l in cleaned.split("\n")
                if not l.startswith("```")).strip()
        try:
            return json.loads(cleaned)
        except Exception:
            s = cleaned.find("{")
            e = cleaned.rfind("}") + 1
            if s != -1 and e > s:
                try:
                    return json.loads(cleaned[s:e])
                except Exception:
                    pass
        return fallback

    # ── Cancellation check helper ──────────────────────────────────────

    def _is_cancelled(self, survey_id: str, db) -> bool:
        try:
            db.expire_all()  # force re-read from DB
            fresh = db.query(Survey).filter(Survey.id == survey_id).first()
            return fresh is not None and fresh.status == "cancelled"
        except Exception:
            return False

    # ── Main pipeline ──────────────────────────────────────────────────

    async def generate(self, survey_id: str, workspace_id: str, db):
        survey = None
        try:
            survey = db.query(Survey).filter(Survey.id == survey_id).first()
            if not survey:
                return

            survey.status = "generating"
            db.commit()

            # 1. Check documents
            docs = db.query(Document).filter(
                Document.workspace_id == workspace_id,
                Document.status == "indexed").all()

            if not docs:
                survey.status      = "failed"
                survey.survey_json = {
                    "survey_title": survey.title or "Literature Survey",
                    "overview":     "No indexed documents found in this workspace.",
                    "sections":     [], "contradictions": [], "doc_count": 0}
                db.commit()
                return

            logger.info(f"Generating survey — {len(docs)} docs in workspace {workspace_id}")

            # ── Cancel check #1 ───────────────────────────────────────
            if self._is_cancelled(survey_id, db):
                logger.info(f"Survey {survey_id} cancelled before retrieval")
                return

            # 2. Global retrieval — reduced for speed
            global_ret   = self.retrieval.retrieve(
                "main themes methods findings limitations future work",
                workspace_id, top_k=10)
            context_text = self._context(global_ret["chunks"])
            doc_titles   = [d.title or d.filename for d in docs]

            # ── Cancel check #2 ───────────────────────────────────────
            if self._is_cancelled(survey_id, db):
                logger.info(f"Survey {survey_id} cancelled before outline")
                return

            # 3. Outline — reduced context for speed
            outline_raw = self.llm.chat(
                SURVEY_OUTLINE_PROMPT,
                f"Documents: {doc_titles}\n\nContext:\n{context_text[:2000]}",
                json_mode=True)

            outline = self._parse(outline_raw, {
                "title":    survey.title or "Literature Survey",
                "overview": "",
                "sections": [
                    {"heading": "Introduction & Background"},
                    {"heading": "Methodology"},
                    {"heading": "Key Findings"},
                    {"heading": "Limitations & Future Work"},
                ]})

            sections_plan = outline.get("sections") or [
                {"heading": "Introduction & Background"},
                {"heading": "Methodology"},
                {"heading": "Key Findings"},
                {"heading": "Limitations & Future Work"},
            ]

            # Cap at 4 sections for speed
            sections_plan = sections_plan[:4]
            logger.info(f"Outline: {len(sections_plan)} sections planned")

            # 4. Draft each section
            for idx, plan in enumerate(sections_plan):

                # ── Cancel check #3 — top of every section ────────────
                if self._is_cancelled(survey_id, db):
                    logger.info(f"Survey {survey_id} cancelled at section {idx+1}/{len(sections_plan)}")
                    _finalize_partial(survey, survey_id, outline, docs, db)
                    return

                heading = plan.get("heading", f"Section {idx + 1}")
                logger.info(f"Drafting [{idx+1}/{len(sections_plan)}]: {heading}")

                # Retrieve — reduced top_k for speed
                sec_ret = self.retrieval.retrieve(heading, workspace_id, top_k=5)
                sec_ctx = self._context(sec_ret["chunks"])

                # Single LLM call — reduced context for speed
                sec_raw = self.llm.chat(
                    SURVEY_SECTION_DRAFTING_PROMPT,
                    f"Section: {heading}\n\nEvidence:\n{sec_ctx[:2000]}",
                    json_mode=True)

                sec_data = self._parse(sec_raw, {
                    "section_heading": heading,
                    "content":         "",
                    "used_chunk_ids":  []})

                # Strip leaked chunk IDs
                content = self._strip_ids(sec_data.get("content", "").strip())

                # Fallback if LLM returned empty
                if not content or len(content) < 30 or "LLM error" in content:
                    logger.warning(f"LLM content empty for '{heading}' — using chunk fallback")
                    content = self._clean_content(sec_ret["chunks"], heading)

                if not content or not content.strip():
                    content = self._clean_content(sec_ret["chunks"], heading)

                # Confidence from chunk count — no extra LLM call
                chunk_count = len(sec_ret["chunks"])
                conf_score  = min(1.0, round(chunk_count / 5, 2))

                # Document contributions
                doc_contribs: dict = {}
                for chunk in sec_ret["chunks"]:
                    did = chunk["metadata"].get("doc_id", "unknown")
                    doc_contribs[did] = doc_contribs.get(did, 0) + 1

                db.add(SurveySection(
                    survey_id=survey_id,
                    heading=sec_data.get("section_heading", heading),
                    content_markdown=content,
                    evidence_chunk_ids=sec_data.get("used_chunk_ids", []),
                    document_contributions=doc_contribs,
                    confidence_score=conf_score,
                    coverage_score=min(1.0, chunk_count / 5),
                    order_index=idx))
                db.commit()
                logger.info(f"  ✓ Section '{heading}' saved ({len(content)} chars)")

            # ── Cancel check #4 — after all sections ──────────────────
            if self._is_cancelled(survey_id, db):
                logger.info(f"Survey {survey_id} cancelled after sections")
                _finalize_partial(survey, survey_id, outline, docs, db)
                return

            # 5. Finalise — skip contradiction LLM call for speed
            saved = (
                db.query(SurveySection)
                .filter(SurveySection.survey_id == survey_id)
                .order_by(SurveySection.order_index)
                .all())

            avg_conf = sum(s.confidence_score for s in saved) / max(len(saved), 1)

            survey.status           = "done"
            survey.confidence_score = round(avg_conf, 3)
            survey.survey_json      = {
                "survey_title":   survey.title or "Literature Survey",
                "overview":       outline.get("overview") or outline.get("title", ""),
                "sections": [
                    {
                        "heading":    s.heading,
                        "content":    self._strip_ids(s.content_markdown),
                        "confidence": s.confidence_score,
                    }
                    for s in saved
                ],
                "contradictions": [],
                "doc_count":      len(docs),
            }
            db.commit()
            logger.info(f"✅ Survey {survey_id} complete — {len(saved)} sections, avg_conf={avg_conf:.2f}")

        except Exception as e:
            logger.error(f"Survey pipeline crashed: {e}", exc_info=True)
            if survey:
                survey.status      = "failed"
                survey.survey_json = {
                    "survey_title": "Literature Survey",
                    "overview":     f"Generation failed: {str(e)}",
                    "sections":     [], "contradictions": [], "doc_count": 0}
                db.commit()


# ── Finalize partial survey on cancellation ────────────────────────────────────

def _finalize_partial(survey, survey_id: str, outline: dict, docs: list, db):
    try:
        saved = (
            db.query(SurveySection)
            .filter(SurveySection.survey_id == survey_id)
            .order_by(SurveySection.order_index)
            .all())

        avg_conf = sum(s.confidence_score for s in saved) / max(len(saved), 1)

        survey.status           = "cancelled"
        survey.confidence_score = round(avg_conf, 3)
        survey.survey_json      = {
            "survey_title": survey.title or "Literature Survey",
            "overview":     outline.get("overview") or "(Cancelled by user)",
            "sections": [
                {
                    "heading":    s.heading,
                    "content":    SurveyGeneratorService._strip_ids(s.content_markdown),
                    "confidence": s.confidence_score,
                }
                for s in saved
            ],
            "contradictions": [],
            "doc_count":      len(docs),
        }
        db.commit()
        logger.info(f"Partial survey saved — {len(saved)} sections before cancel")
    except Exception as e:
        logger.error(f"Failed to save partial survey: {e}")