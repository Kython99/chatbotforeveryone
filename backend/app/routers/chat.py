"""Chat router — REST + WebSocket endpoints."""
import time
import uuid
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.dependencies import get_db, get_widget_by_token
from app.models.database import WidgetToken, ChatSession, ChatMessage, User, Tier
from app.schemas.schemas import ChatRequest, ChatResponse, WebSocketMessage
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


# ── REST ──────────────────────────────────────────────────────────────

@router.post("", response_model=ChatResponse)
async def chat_rest(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
    widget: WidgetToken = Depends(get_widget_by_token),
):
    """REST endpoint for chat — used by widget as fallback when WS unavailable."""
    start_time = time.time()
    session_id = req.session_id or str(uuid.uuid4())

    # Resolve session (create if new)
    session = await _get_or_create_session(db, widget, session_id)

    # Get user tier for RAG routing
    result = await db.execute(select(User).where(User.id == widget.user_id))
    user = result.scalar_one_or_none()
    tier = user.tier.value if user else "diy"

    # RAG retrieval
    rag_service = await _get_rag_service(user)
    retrieved = await rag_service.retrieve(req.message, user_id=str(widget.user_id))
    context = _build_context(retrieved)

    # LLM call
    response_text, tokens_used = await _call_llm(req.message, context)

    # Save messages
    user_msg = ChatMessage(session_id=session.id, role="user", content=req.message)
    bot_msg = ChatMessage(session_id=session.id, role="assistant", content=response_text, tokens_used=tokens_used, sources=[{"text": r["text"], "score": r["score"]} for r in retrieved])
    db.add(user_msg)
    db.add(bot_msg)

    latency_ms = int((time.time() - start_time) * 1000)
    await db.commit()

    return ChatResponse(
        response=response_text,
        session_id=session_id,
        sources=[{"text": r["text"], "score": r["score"]} for r in retrieved] if retrieved else None,
        tokens_used=tokens_used,
    )


# ── WebSocket ──────────────────────────────────────────────────────────

@router.websocket("/ws/{widget_token}")
async def websocket_chat(websocket: WebSocket, widget_token: str):
    """WebSocket endpoint for real-time streaming chat."""
    # Validate token
    from app.core.database import get_db as _get_db
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(WidgetToken).where(
                WidgetToken.token == widget_token,
                WidgetToken.is_active == True,  # noqa: E712
            )
        )
        widget = result.scalar_one_or_none()
        if not widget:
            await websocket.close(code=4001)
            return

    await websocket.accept()
    session_id = str(uuid.uuid4())

    try:
        while True:
            data = await websocket.receive_json()
            msg_text = data.get("message", "")
            sid = data.get("session_id", session_id)
            if not msg_text:
                continue

            start = time.time()
            async with AsyncSessionLocal() as db:
                session = await _get_or_create_session(db, widget, sid)
                user_result = await db.execute(select(User).where(User.id == widget.user_id))
                user = user_result.scalar_one_or_none()

            rag_service = await _get_rag_service(user)
            retrieved = await rag_service.retrieve(msg_text, user_id=str(widget.user_id))
            context = _build_context(retrieved)
            response_text, tokens_used = await _call_llm(msg_text, context)
            latency_ms = int((time.time() - start) * 1000)

            await websocket.send_json({
                "response": response_text,
                "session_id": sid,
                "sources": [{"text": r["text"], "score": r["score"]} for r in retrieved] if retrieved else [],
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
            })
    except WebSocketDisconnect:
        pass


# ── Helpers ────────────────────────────────────────────────────────────

async def _get_or_create_session(db: AsyncSession, widget: WidgetToken, external_session_id: str) -> ChatSession:
    result = await db.execute(
        select(ChatSession).where(
            ChatSession.widget_token_id == widget.id,
            ChatSession.external_session_id == external_session_id,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        session = ChatSession(widget_token_id=widget.id, external_session_id=external_session_id)
        db.add(session)
        await db.flush()
    return session


async def _get_rag_service(user):
    from app.services.rag_service import RAGService
    return RAGService()


def _build_context(retrieved: list) -> str:
    if not retrieved:
        return ""
    return "\n\n".join([f"[Source] {r['text']}" for r in retrieved])


async def _call_llm(message: str, context: str) -> tuple[str, int | None]:
    if not settings.openai_api_key:
        return "ChatbotForEveryone is running, but no LLM API key is configured. Please set OPENAI_API_KEY.", None

    system_prompt = (
        "You are ChatbotForEveryone, a helpful AI assistant. "
        "Use the provided context to answer questions accurately and concisely. "
        "If the context is empty or doesn't contain relevant information, "
        "answer based on general knowledge and let the user know."
    )
    if context:
        system_prompt += f"\n\nContext:\n{context}"

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        completion = await client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            temperature=0.7,
            max_tokens=800,
        )
        text = completion.choices[0].message.content or ""
        tokens = completion.usage.total_tokens if hasattr(completion, "usage") else None
        return text, tokens
    except Exception as e:
        return f"ChatbotForEveryone encountered an error: {str(e)}", None