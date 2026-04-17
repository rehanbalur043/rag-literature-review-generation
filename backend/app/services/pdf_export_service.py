# backend/services/pdf_export_service.py

from weasyprint import HTML, CSS
import markdown
from jinja2 import Template

SURVEY_HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { font-family: 'Georgia', serif; font-size: 12pt; margin: 2.5cm; }
    h1 { font-size: 20pt; color: #1a1a2e; border-bottom: 2px solid #01696f; }
    h2 { font-size: 15pt; color: #01696f; margin-top: 24pt; }
    h3 { font-size: 13pt; color: #333; }
    p  { line-height: 1.7; text-align: justify; }
    .confidence-badge { background: #cedcd8; color: #01696f; 
                        padding: 2px 8px; border-radius: 10px;
                        font-size: 9pt; font-weight: bold; }
    .low-confidence { background: #ddcfc6; color: #964219; }
    .citation { font-size: 9pt; color: #555; }
    .references { margin-top: 30pt; border-top: 1px solid #ccc; padding-top: 15pt; }
    .meta { color: #777; font-size: 10pt; margin-bottom: 20pt; }
    @page { margin: 2.5cm; }
  </style>
</head>
<body>
  <h1>{{ survey.survey_title }}</h1>
  <div class="meta">Generated: {{ survey.generated_at }} | Sections: {{ survey.sections|length }}</div>
  
  <h2>Abstract</h2>
  <p>{{ survey.overview }}</p>

  {% for section in survey.sections %}
  <h2>{{ section.heading }}
    <span class="confidence-badge {% if section.confidence_score < 0.6 %}low-confidence{% endif %}">
      Confidence: {{ (section.confidence_score * 100)|round|int }}%
    </span>
  </h2>
  {{ section.content_markdown | markdown }}
  {% endfor %}

  <div class="references">
    <h2>References</h2>
    {% for ref in survey.references %}
    <p class="citation">[{{ ref.citation_number }}] {{ ref.document_title }}, 
    {{ ref.authors|join(', ') }} ({{ ref.year }}) — p.{{ ref.page }}</p>
    {% endfor %}
  </div>
</body>
</html>
"""

class PDFExportService:
    def export_survey_to_pdf(self, survey: SurveyOutput, output_path: str) -> str:
        md_converter = markdown.Markdown()
        
        template = Template(SURVEY_HTML_TEMPLATE)
        template.globals['markdown'] = lambda text: md_converter.convert(text or "")
        
        html_content = template.render(survey=survey)
        HTML(string=html_content).write_pdf(output_path)
        return output_path