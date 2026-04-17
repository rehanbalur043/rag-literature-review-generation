from sqlalchemy import (Column, String, Integer, Float, Boolean,
                         Text, DateTime, ForeignKey, JSON)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from .base import Base
import uuid

def new_uuid():
    return str(uuid.uuid4())

def now_utc():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id               = Column(String, primary_key=True, default=new_uuid)
    email            = Column(String, unique=True, nullable=False, index=True)
    hashed_password  = Column(String, nullable=False)
    full_name        = Column(String)
    is_active        = Column(Boolean, default=True)
    created_at       = Column(DateTime, default=now_utc)
    workspaces       = relationship("Workspace", back_populates="owner")

class Workspace(Base):
    __tablename__ = "workspaces"
    id          = Column(String, primary_key=True, default=new_uuid)
    owner_id    = Column(String, ForeignKey("users.id"), nullable=False)
    name        = Column(String, nullable=False)
    description = Column(Text)
    created_at  = Column(DateTime, default=now_utc)
    owner       = relationship("User", back_populates="workspaces")
    documents   = relationship("Document", back_populates="workspace")
    surveys     = relationship("Survey", back_populates="workspace")

class Document(Base):
    __tablename__ = "documents"
    id            = Column(String, primary_key=True, default=new_uuid)
    workspace_id  = Column(String, ForeignKey("workspaces.id"), nullable=False)
    filename      = Column(String, nullable=False)
    title         = Column(String)
    authors       = Column(JSON, default=list)
    year          = Column(Integer)
    file_type     = Column(String)
    file_path     = Column(String)
    status        = Column(String, default="uploaded")
    chunk_count   = Column(Integer, default=0)
    page_count    = Column(Integer, default=0)
    error_message = Column(Text)
    uploaded_at   = Column(DateTime, default=now_utc)
    workspace     = relationship("Workspace", back_populates="documents")
    sections      = relationship("DocumentSection", back_populates="document")

class DocumentSection(Base):
    __tablename__ = "document_sections"
    id          = Column(String, primary_key=True, default=new_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    heading     = Column(String)
    level       = Column(Integer, default=1)
    content     = Column(Text)
    page_start  = Column(Integer)
    page_end    = Column(Integer)
    order_index = Column(Integer)
    document    = relationship("Document", back_populates="sections")

class Survey(Base):
    __tablename__ = "surveys"
    id               = Column(String, primary_key=True, default=new_uuid)
    workspace_id     = Column(String, ForeignKey("workspaces.id"), nullable=False)
    title            = Column(String)
    overview         = Column(Text)
    status           = Column(String, default="pending")
    confidence_score = Column(Float, default=0.0)
    survey_json      = Column(JSON)
    created_at       = Column(DateTime, default=now_utc)
    updated_at       = Column(DateTime, default=now_utc, onupdate=now_utc)
    workspace        = relationship("Workspace", back_populates="surveys")
    sections         = relationship("SurveySection", back_populates="survey")

class SurveySection(Base):
    __tablename__ = "survey_sections"
    id                     = Column(String, primary_key=True, default=new_uuid)
    survey_id              = Column(String, ForeignKey("surveys.id"), nullable=False)
    heading                = Column(String)
    content_markdown       = Column(Text)
    evidence_chunk_ids     = Column(JSON, default=list)
    document_contributions = Column(JSON, default=dict)
    confidence_score       = Column(Float, default=0.0)
    coverage_score         = Column(Float, default=0.0)
    order_index            = Column(Integer)
    survey                 = relationship("Survey", back_populates="sections")

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id           = Column(String, primary_key=True, default=new_uuid)
    workspace_id = Column(String, ForeignKey("workspaces.id"), nullable=False)
    title        = Column(String, default="New Chat")
    created_at   = Column(DateTime, default=now_utc)
    messages     = relationship("ChatMessage", back_populates="session")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id                    = Column(String, primary_key=True, default=new_uuid)
    session_id            = Column(String, ForeignKey("chat_sessions.id"), nullable=False)
    role                  = Column(String)
    content               = Column(Text)
    citations             = Column(JSON, default=list)
    retrieval_trace       = Column(JSON)
    grounded              = Column(Boolean, default=True)
    confidence_score      = Column(Float, default=0.0)
    insufficient_evidence = Column(Boolean, default=False)
    created_at            = Column(DateTime, default=now_utc)
    session               = relationship("ChatSession", back_populates="messages")

class RetrievalTrace(Base):
    __tablename__ = "retrieval_traces"
    id                  = Column(String, primary_key=True, default=new_uuid)
    workspace_id        = Column(String, ForeignKey("workspaces.id"), nullable=False)
    query_original      = Column(Text)
    query_rewritten     = Column(Text)
    retrieved_chunk_ids = Column(JSON, default=list)
    reranked_chunk_ids  = Column(JSON, default=list)
    scores              = Column(JSON, default=dict)
    latency_ms          = Column(Float)
    created_at          = Column(DateTime, default=now_utc)

class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    id                    = Column(String, primary_key=True, default=new_uuid)
    workspace_id          = Column(String, ForeignKey("workspaces.id"), nullable=False)
    target_type           = Column(String)
    target_id             = Column(String)
    groundedness_score    = Column(Float, default=0.0)
    citation_coverage     = Column(Float, default=0.0)
    unsupported_sentences = Column(Integer, default=0)
    total_sentences       = Column(Integer, default=0)
    flags                 = Column(JSON, default=list)
    created_at            = Column(DateTime, default=now_utc)