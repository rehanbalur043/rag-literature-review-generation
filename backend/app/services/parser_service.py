# backend/app/services/parser_service.py

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParsedSection:
    heading: str
    level: int
    content: str
    page_start: int
    page_end: int
    order_index: int


@dataclass
class ParsedDocument:
    filename: str
    title: Optional[str]
    authors: list
    year: Optional[int]
    sections: list
    full_text: str
    page_count: int
    references: list = field(default_factory=list)


class ParserService:

    def parse(self, file_path: str, file_type: str) -> ParsedDocument:
        if file_type == "pdf":
            return self._parse_pdf(file_path)
        elif file_type == "docx":
            return self._parse_docx(file_path)
        elif file_type in ("txt", "md"):
            return self._parse_text(file_path, file_type)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    # ── TXT / MD ──────────────────────────────────────────────────
    def _parse_text(self, path: str, file_type: str) -> ParsedDocument:
        with open(path, "r", encoding="utf-8") as f:
            full_text = f.read()

        sections = self._detect_text_sections(full_text)
        title    = self._extract_title_heuristic(full_text)
        authors  = self._extract_authors_heuristic(full_text)
        year     = self._extract_year_heuristic(full_text)
        refs     = self._extract_references(full_text)

        return ParsedDocument(
            filename=path.split("\\")[-1].split("/")[-1],
            title=title,
            authors=authors,
            year=year,
            sections=sections,
            full_text=full_text,
            page_count=1,
            references=refs
        )

    def _detect_text_sections(self, text: str) -> list:
        sections = []
        lines    = text.split("\n")
        order    = 0
        current_heading = "(unstructured)"
        current_content = []

        heading_pattern = re.compile(
            r'^(#{1,3}\s+.+|[A-Z][A-Za-z\s]{2,60}:?\s*)$'
        )

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if heading_pattern.match(stripped) and len(stripped) < 80:
                # Save previous section
                if current_content:
                    sections.append(ParsedSection(
                        heading=current_heading,
                        level=1,
                        content="\n".join(current_content),
                        page_start=1,
                        page_end=1,
                        order_index=order
                    ))
                    order += 1
                current_heading = stripped.rstrip(":")
                current_content = []
            else:
                current_content.append(stripped)

        # Save last section
        if current_content:
            sections.append(ParsedSection(
                heading=current_heading,
                level=1,
                content="\n".join(current_content),
                page_start=1,
                page_end=1,
                order_index=order
            ))

        return sections

    # ── PDF ───────────────────────────────────────────────────────
    def _parse_pdf(self, path: str) -> ParsedDocument:
        try:
            import pdfplumber
        except ImportError:
            raise ImportError("Install pdfplumber: pip install pdfplumber")

        full_text_parts = []
        sections        = []
        page_count      = 0

        with pdfplumber.open(path) as pdf:
            page_count = len(pdf.pages)
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                full_text_parts.append(text)
                sections.extend(self._detect_sections_in_page(text, i + 1))

        full_text = "\n".join(full_text_parts)
        return ParsedDocument(
            filename=path.split("\\")[-1].split("/")[-1],
            title=self._extract_title_heuristic(full_text),
            authors=self._extract_authors_heuristic(full_text),
            year=self._extract_year_heuristic(full_text),
            sections=sections,
            full_text=full_text,
            page_count=page_count,
            references=self._extract_references(full_text)
        )

    def _detect_sections_in_page(self, text: str, page_num: int) -> list:
        sections = []
        lines    = text.split("\n")
        heading_pattern = re.compile(r'^(\d+\.?\d*\.?\s+)?([A-Z][^.]{3,80})$')
        for line in lines:
            line = line.strip()
            if heading_pattern.match(line):
                level = 1 if line and line[0].isdigit() else 2
                sections.append(ParsedSection(
                    heading=line, level=level, content="",
                    page_start=page_num, page_end=page_num, order_index=0
                ))
        return sections

    # ── DOCX ──────────────────────────────────────────────────────
    def _parse_docx(self, path: str) -> ParsedDocument:
        try:
            import docx
        except ImportError:
            raise ImportError("Install python-docx: pip install python-docx")

        document  = docx.Document(path)
        sections  = []
        full_parts = []
        order     = 0
        current_heading = "(unstructured)"
        current_content = []

        for para in document.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            if para.style.name.startswith("Heading"):
                if current_content:
                    sections.append(ParsedSection(
                        heading=current_heading, level=1,
                        content="\n".join(current_content),
                        page_start=1, page_end=1, order_index=order
                    ))
                    order += 1
                current_heading = text
                current_content = []
            else:
                current_content.append(text)
            full_parts.append(text)

        if current_content:
            sections.append(ParsedSection(
                heading=current_heading, level=1,
                content="\n".join(current_content),
                page_start=1, page_end=1, order_index=order
            ))

        full_text = "\n".join(full_parts)
        return ParsedDocument(
            filename=path.split("\\")[-1].split("/")[-1],
            title=self._extract_title_heuristic(full_text),
            authors=self._extract_authors_heuristic(full_text),
            year=self._extract_year_heuristic(full_text),
            sections=sections,
            full_text=full_text,
            page_count=1,
            references=self._extract_references(full_text)
        )

    # ── HELPERS ───────────────────────────────────────────────────
    def _extract_title_heuristic(self, text: str) -> Optional[str]:
        for line in text.split("\n"):
            line = line.strip()
            if line and len(line) > 10:
                return line
        return None

    def _extract_authors_heuristic(self, text: str) -> list:
        pattern = re.compile(
            r'(?:Authors?:|By:?)\s*([A-Z][a-z]+(?: [A-Z][a-z]+)*'
            r'(?:,\s*[A-Z][a-z]+(?: [A-Z][a-z]+)*)*)',
            re.IGNORECASE
        )
        match = pattern.search(text[:2000])
        if match:
            return [a.strip() for a in match.group(1).split(",")]
        return []

    def _extract_year_heuristic(self, text: str) -> Optional[int]:
        matches = re.findall(r'\b((?:19|20)\d{2})\b', text[:3000])
        if matches:
            return int(matches[0])
        return None

    def _extract_references(self, text: str) -> list:
        ref_match = re.search(r'\bReferences?\b', text, re.IGNORECASE)
        if ref_match:
            ref_text = text[ref_match.start():]
            lines = [l.strip() for l in ref_text.split("\n") if l.strip()]
            return lines[1:51]
        return []