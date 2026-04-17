import os, json, logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "gemini")
        self.model    = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

        if self.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
            self._genai = genai
        else:
            from openai import OpenAI
            self.client = OpenAI(
                api_key=os.getenv("OPENROUTER_API_KEY"),
                base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
            )

    def chat(self, system_prompt: str, user_message: str,
             json_mode: bool = False) -> str:
        if self.provider == "gemini":
            return self._gemini(system_prompt, user_message, json_mode)
        return self._openrouter(system_prompt, user_message, json_mode)

    def _gemini(self, system_prompt: str, user_message: str,
                json_mode: bool = False) -> str:
        try:
            import google.generativeai as genai
            cfg = genai.GenerationConfig(
                temperature=0.3,
                max_output_tokens=2000,
                response_mime_type="application/json" if json_mode else "text/plain"
            )
            model = genai.GenerativeModel(
                model_name=self.model,
                system_instruction=system_prompt,
                generation_config=cfg
            )
            resp = model.generate_content(user_message)
            return resp.text
        except Exception as e:
            logger.error(f"Gemini error: {e}")
            if json_mode:
                return json.dumps({"error": str(e), "sections": [],
                                   "answer": f"LLM error: {str(e)}",
                                   "grounded": False, "insufficient_evidence": True})
            return f"LLM error: {str(e)}"

    def _openrouter(self, system_prompt: str, user_message: str,
                    json_mode: bool = False) -> str:
        try:
            kwargs = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_message}
                ],
                "temperature": 0.3,
                "max_tokens": 2000,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            resp = self.client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenRouter error: {e}")
            if json_mode:
                return json.dumps({"error": str(e), "sections": [],
                                   "answer": f"LLM error: {str(e)}",
                                   "grounded": False, "insufficient_evidence": True})
            return f"LLM error: {str(e)}"