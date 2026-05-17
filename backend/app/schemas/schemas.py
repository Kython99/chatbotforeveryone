"""Pydantic schemas — request/response models."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
import uuid


# ── Auth ──────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    company_name: str = Field(..., min_length=1, max_length=255)
    tier: str = Field(default="diy", pattern="^(diy|managed|enterprise)$")

    class Config:
        json_schema_extra = {"example": {"email": "team@acme.com", "password": "SecurePass123!", "company_name": "Acme Inc", "tier": "managed"}}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    tier: str
    user_id: str


class UserResponse(BaseModel):
    id: str
    email: str
    company_name: str
    tier: str
    plan_status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ── Widgets ───────────────────────────────────────────────────────────

class WidgetCreateRequest(BaseModel):
    website_name: str = Field(..., min_length=1, max_length=255)
    theme_color: Optional[str] = "#2563eb"
    position: Optional[str] = Field(default="bottom-right", pattern="^(bottom-right|bottom-left)$")

    class Config:
        json_schema_extra = {"example": {"website_name": "acme.com", "theme_color": "#2563eb", "position": "bottom-right"}}


class WidgetUpdateRequest(BaseModel):
    website_name: Optional[str] = None
    theme_color: Optional[str] = None
    position: Optional[str] = None
    is_active: Optional[bool] = None


class WidgetResponse(BaseModel):
    id: str
    token: str
    website_name: str
    theme_color: str
    position: str
    is_active: bool
    created_at: datetime
    last_used_at: Optional[datetime]

    class Config:
        from_attributes = True


class EmbedCodeResponse(BaseModel):
    widget_token: str
    embed_code: str


# ── Chat ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None

    class Config:
        json_schema_extra = {"example": {"message": "What are your pricing plans?", "session_id": "550e8400-e29b-41d4-a716-446655440000"}}


class SourceCitation(BaseModel):
    text: str
    score: float
    document_name: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources: Optional[List[SourceCitation]] = None
    tokens_used: Optional[int] = None


class WebSocketMessage(BaseModel):
    message: str
    session_id: Optional[str] = None


# ── RAG ───────────────────────────────────────────────────────────────

class TextIngestRequest(BaseModel):
    content: str = Field(..., min_length=10, max_length=100000)
    filename: str = Field(..., min_length=1, max_length=255)
    widget_token_id: Optional[str] = None

    class Config:
        json_schema_extra = {"example": {"content": "Our pricing is...", "filename": "pricing.txt"}}


class DocumentUploadResponse(BaseModel):
    upload_url: str
    document_id: str
    fields: dict


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: Optional[int]
    chunk_count: int
    status: str
    error_message: Optional[str]
    created_at: datetime
    processed_at: Optional[datetime]

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int


class RagSearchResponse(BaseModel):
    query: str
    results: List[SourceCitation]
    total: int


# ── Analytics ─────────────────────────────────────────────────────────

class AnalyticsOverview(BaseModel):
    total_chats: int
    total_messages: int
    avg_response_time_ms: int
    storage_used_bytes: int
    storage_limit_bytes: int
    messages_this_month: int
    messages_limit: int


class PopularQuestion(BaseModel):
    question: str
    count: int


class AnalyticsPopularResponse(BaseModel):
    questions: List[PopularQuestion]


class RecentConversation(BaseModel):
    session_id: str
    started_at: datetime
    message_count: int
    last_message_preview: str


class AnalyticsConversationsResponse(BaseModel):
    conversations: List[RecentConversation]


# ── Settings ──────────────────────────────────────────────────────────

class VectorDbConfigRequest(BaseModel):
    provider: str = Field(..., pattern="^(pinecone|weaviate)$")
    api_key: str = Field(..., min_length=10)
    index_name: str = Field(..., min_length=1, max_length=255)
    environment: Optional[str] = None

    class Config:
        json_schema_extra = {"example": {"provider": "pinecone", "api_key": "pk-xxx", "index_name": "cfe-index", "environment": "us-east-1"}}


class VectorDbTestResponse(BaseModel):
    success: bool
    message: str
    document_count: Optional[int] = None


# ── Health ────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    version: str