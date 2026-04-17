from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str]
    is_active: bool
    class Config: from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginRequest(BaseModel):
    email: str
    password: str

class WorkspaceCreate(BaseModel):
    name: str
    description: Optional[str] = None

class WorkspaceOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    created_at: datetime
    class Config: from_attributes = True

class DocumentOut(BaseModel):
    id: str
    filename: str
    title: Optional[str]
    authors: Optional[List[str]]
    year: Optional[int]
    file_type: Optional[str]
    status: str
    chunk_count: int
    page_count: int
    error_message: Optional[str]
    uploaded_at: datetime
    class Config: from_attributes = True

class SurveyOut(BaseModel):
    id: str
    title: Optional[str]
    overview: Optional[str]
    status: str
    confidence_score: float
    survey_json: Optional[Any]
    created_at: datetime
    class Config: from_attributes = True

class SurveyGenerateRequest(BaseModel):
    workspace_id: str
    title: Optional[str] = None

class ChatQueryRequest(BaseModel):
    workspace_id: str
    session_id: Optional[str] = None
    question: str

class ChatMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations: Optional[List[Any]]
    retrieval_trace: Optional[Any]
    grounded: bool
    confidence_score: float
    insufficient_evidence: bool
    created_at: datetime
    class Config: from_attributes = True

class ChatSessionOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    class Config: from_attributes = True

class AdminMetricsOut(BaseModel):
    total_documents: int
    total_chunks: int
    total_surveys: int
    total_chat_messages: int
    total_retrieval_traces: int
    avg_groundedness_score: float