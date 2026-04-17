from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .models.base import init_db
from .routers import auth, workspaces, documents, surveys, chat, admin
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)

# Create all tables on startup
init_db()

app = FastAPI(
    title="Explainable RAG — Literature Review System",
    version="2.0.0",
    description="Production-ready explainable RAG backend"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(workspaces.router)
app.include_router(documents.router)
app.include_router(surveys.router)
app.include_router(chat.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {"message": "Explainable RAG API v2.0.0 is running"}

@app.get("/health")
def health():
    return {"status": "ok"}