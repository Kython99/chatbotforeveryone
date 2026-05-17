"""SQLAlchemy models — multi-tenant SaaS database schema."""
import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Text, DateTime, Integer, Boolean, Float,
    ForeignKey, Enum as SAEnum, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSON, ARRAY
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


class Tier(str, PyEnum):
    DIY = "diy"
    MANAGED = "managed"
    ENTERPRISE = "enterprise"


class PlanStatus(str, PyEnum):
    ACTIVE = "active"
    TRIAL = "trial"
    CANCELLED = "cancelled"


class DocumentStatus(str, PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


# ── Mixin ────────────────────────────────────────────────────────────

class TimestampMixin:
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


# ── Core Tables ──────────────────────────────────────────────────────

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=False)
    tier = Column(SAEnum(Tier), default=Tier.DIY, nullable=False)
    plan_status = Column(SAEnum(PlanStatus), default=PlanStatus.TRIAL, nullable=False)
    stripe_customer_id = Column(String(255), nullable=True)
    is_superadmin = Column(Boolean, default=False, nullable=False)

    widgets = relationship("WidgetToken", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    vector_db_config = relationship("VectorDbConfig", back_populates="user", uselist=False, cascade="all, delete-orphan")


class WidgetToken(Base, TimestampMixin):
    __tablename__ = "widget_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token = Column(String(80), unique=True, nullable=False, index=True)  # cfe_xxx
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    website_name = Column(String(255), nullable=False)
    theme_color = Column(String(20), default="#2563eb")
    position = Column(String(20), default="bottom-right")  # bottom-right | bottom-left
    is_active = Column(Boolean, default=True, nullable=False)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="widgets")
    chat_sessions = relationship("ChatSession", back_populates="widget_token", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_widget_tokens_user_active", "user_id", "is_active"),
    )


class ChatSession(Base, TimestampMixin):
    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    widget_token_id = Column(UUID(as_uuid=True), ForeignKey("widget_tokens.id", ondelete="CASCADE"), nullable=False)
    external_session_id = Column(String(255), nullable=True, index=True)  # client-side UUID
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    ended_at = Column(DateTime, nullable=True)
    metadata = Column(JSON, default={})

    widget_token = relationship("WidgetToken", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, nullable=True)
    sources = Column(JSON, nullable=True)  # RAG citations: [{"text": "...", "score": 0.92}]
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    session = relationship("ChatSession", back_populates="messages")


class Document(Base, TimestampMixin):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    widget_token_id = Column(UUID(as_uuid=True), ForeignKey("widget_tokens.id", ondelete="SET NULL"), nullable=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # pdf | txt | md | url
    file_size_bytes = Column(Integer, nullable=True)
    chunk_count = Column(Integer, default=0)
    status = Column(SAEnum(DocumentStatus), default=DocumentStatus.PENDING, nullable=False)
    error_message = Column(Text, nullable=True)
    storage_path = Column(String(500), nullable=True)  # S3 key
    processed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_documents_user_status", "user_id", "status"),
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    # embedding = Column(ARRAY(Float, dimensions=1), nullable=False)  # use pgvector dialect
    metadata_ = Column("metadata", JSON, default={})

    document = relationship("Document", back_populates="chunks")

    __table_args__ = (
        Index("ix_chunks_document_idx", "document_id"),
    )


class VectorDbConfig(Base, TimestampMixin):
    __tablename__ = "vector_db_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    provider = Column(String(20), nullable=False)  # pinecone | weaviate
    encrypted_api_key = Column(Text, nullable=False)
    index_name = Column(String(255), nullable=False)
    environment = Column(String(50), nullable=True)
    last_tested_at = Column(DateTime, nullable=True)
    is_connected = Column(Boolean, default=False)

    user = relationship("User", back_populates="vector_db_config")