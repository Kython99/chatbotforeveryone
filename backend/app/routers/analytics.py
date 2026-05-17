"""Analytics router — overview, popular questions, recent conversations."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta
from app.dependencies import get_db, get_current_user
from app.models.database import User, ChatSession, ChatMessage, Document
from app.schemas.schemas import (
    AnalyticsOverview, AnalyticsPopularResponse, PopularQuestion,
    AnalyticsConversationsResponse, RecentConversation
)

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Total sessions
    sessions_result = await db.execute(
        select(func.count(ChatSession.id))
        .join(ChatMessage, ChatSession.id == ChatMessage.session_id)
        .join(ChatSession.widget_token)
        .where(ChatSession.widget_token.has(user_id=user.id))
    )
    total_sessions = sessions_result.scalar() or 0

    # Total messages
    msgs_result = await db.execute(
        select(func.count(ChatMessage.id))
        .join(ChatSession)
        .join(ChatSession.widget_token)
        .where(ChatSession.widget_token.has(user_id=user.id))
    )
    total_messages = msgs_result.scalar() or 0

    # Avg response time (last 100 messages)
    latency_result = await db.execute(
        select(func.avg(ChatMessage.latency_ms))
        .join(ChatSession)
        .join(ChatSession.widget_token)
        .where(
            ChatSession.widget_token.has(user_id=user.id),
            ChatMessage.role == "assistant",
            ChatMessage.latency_ms.isnot(None),
        )
    )
    avg_latency = int(latency_result.scalar() or 0)

    # Storage used
    storage_result = await db.execute(
        select(func.sum(Document.file_size_bytes))
        .where(Document.user_id == user.id)
    )
    storage_used = storage_result.scalar() or 0

    # Storage limit by tier
    storage_limit = {"diy": 0, "managed": 100 * 1024 * 1024, "enterprise": 1024 * 1024 * 1024}[user.tier.value]

    # Messages this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_msgs_result = await db.execute(
        select(func.count(ChatMessage.id))
        .join(ChatSession)
        .join(ChatSession.widget_token)
        .where(
            ChatSession.widget_token.has(user_id=user.id),
            ChatMessage.created_at >= month_start,
        )
    )
    msgs_this_month = month_msgs_result.scalar() or 0

    # Message limit by tier
    msg_limit = {"diy": 5000, "managed": 20000, "enterprise": 100000}[user.tier.value]

    return AnalyticsOverview(
        total_chats=total_sessions,
        total_messages=total_messages,
        avg_response_time_ms=avg_latency,
        storage_used_bytes=storage_used,
        storage_limit_bytes=storage_limit,
        messages_this_month=msgs_this_month,
        messages_limit=msg_limit,
    )


@router.get("/popular", response_model=AnalyticsPopularResponse)
async def popular_questions(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Group recent user messages, return top 10 most frequent."""
    month_start = datetime.utcnow() - timedelta(days=30)
    result = await db.execute(
        select(
            ChatMessage.content,
            func.count(ChatMessage.id).label("count"),
        )
        .join(ChatSession)
        .join(ChatSession.widget_token)
        .where(
            ChatSession.widget_token.has(user_id=user.id),
            ChatMessage.role == "user",
            ChatMessage.created_at >= month_start,
        )
        .group_by(ChatMessage.content)
        .order_by(func.count(ChatMessage.id).desc())
        .limit(10)
    )
    rows = result.all()
    return AnalyticsPopularResponse(
        questions=[PopularQuestion(question=row[0][:200], count=row[1]) for row in rows]
    )


@router.get("/conversations", response_model=AnalyticsConversationsResponse)
async def recent_conversations(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ChatSession)
        .join(ChatMessage, ChatSession.id == ChatMessage.session_id, isouter=True)
        .join(ChatSession.widget_token)
        .where(ChatSession.widget_token.has(user_id=user.id))
        .group_by(ChatSession.id)
        .order_by(ChatSession.started_at.desc())
        .limit(limit)
    )
    sessions = result.scalars().all()

    conversations = []
    for session in sessions:
        msg_result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
        )
        last_msg = msg_result.scalar_one_or_none()
        msg_count_result = await db.execute(
            select(func.count(ChatMessage.id)).where(ChatMessage.session_id == session.id)
        )
        msg_count = msg_count_result.scalar() or 0

        conversations.append(RecentConversation(
            session_id=str(session.id),
            started_at=session.started_at,
            message_count=msg_count,
            last_message_preview=(last_msg.content[:120] if last_msg else "") + ("..." if last_msg and len(last_msg.content) > 120 else ""),
        ))

    return AnalyticsConversationsResponse(conversations=conversations)