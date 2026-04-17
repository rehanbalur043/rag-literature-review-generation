import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from backend.app.services.llm_service import LLMService
from backend.app.prompts.query_rewriting import QUERY_REWRITING_PROMPT

llm = LLMService()
result = llm.chat(
    system_prompt=QUERY_REWRITING_PROMPT,
    user_prompt="Rewrite: compare BERT and Transformer for NLP"
)
print(result)