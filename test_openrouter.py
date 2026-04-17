# test_openrouter.py — Quick OpenRouter connection test
import os, sys
from pathlib import Path
from dotenv import load_dotenv

# Try multiple possible .env locations
env_paths = [
    Path('.env'),
    Path('backend/.env'),
    Path('backend\\.env'),
]

loaded = False
for p in env_paths:
    if p.exists():
        load_dotenv(p)
        print(f"✅ Loaded .env from: {p.resolve()}")
        loaded = True
        break

if not loaded:
    print("❌ No .env file found. Searched:")
    for p in env_paths:
        print(f"   {p.resolve()} — NOT FOUND")
    print("\n📌 FIX: Create a .env file in your project root:")
    print(f"   D:\\GenAi CP\\explainable-rag\\.env")
    sys.exit(1)

api_key = os.getenv("OPENROUTER_API_KEY", "")
if not api_key or "YOUR-KEY-HERE" in api_key:
    print("❌ ERROR: OPENROUTER_API_KEY is missing or still has placeholder.")
    print("   Open your .env and set:  OPENROUTER_API_KEY=sk-or-v1-xxxxxxxx")
    sys.exit(1)

print(f"✅ API key found: {api_key[:16]}...")

from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    default_headers={
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Explainable RAG Survey System"
    }
)

model = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
print(f"✅ Using model : {model}")
print("   Sending test message to OpenRouter...\n")

response = client.chat.completions.create(
    model=model,
    messages=[
        {"role": "system", "content": "You are a research assistant."},
        {"role": "user",   "content": "In one sentence, what is a Transformer in AI?"}
    ],
    max_tokens=100,
    temperature=0.3
)

answer = response.choices[0].message.content
print(f"✅ Model responded:\n   {answer}")
print(f"\n✅ Tokens used : {response.usage.total_tokens}")
print("\n=== OPENROUTER CONNECTION SUCCESSFUL ===")