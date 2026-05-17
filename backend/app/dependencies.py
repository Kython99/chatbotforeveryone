"""Shared FastAPI dependencies — auth, DB session, rate limiting."""
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from .database import get_db
from .security import decode_token
from .exceptions import UnauthorizedException, RateLimitException
from ..models.database import User, WidgetToken, Tier


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Extract JWT from Authorization: Bearer <token>, return User."""
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedException("Missing or invalid Authorization header")
    token = authorization[7:]
    payload = decode_token(token)
    if not payload:
        raise UnauthorizedException("Invalid or expired token")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Invalid token payload")
    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise UnauthorizedException("User not found")
    return user


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Return user if JWT provided, else None."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        return await get_current_user(authorization, db)
    except UnauthorizedException:
        return None


async def get_widget_by_token(
    x_widget_token: Optional[str] = Header(None, alias="X-Widget-Token"),
    db: AsyncSession = Depends(get_db),
) -> WidgetToken:
    """Validate widget token from header, return WidgetToken."""
    if not x_widget_token:
        raise UnauthorizedException("Missing X-Widget-Token header")
    from sqlalchemy import select
    result = await db.execute(
        select(WidgetToken).where(
            WidgetToken.token == x_widget_token,
            WidgetToken.is_active == True,  # noqa: E712
        )
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise UnauthorizedException("Invalid or inactive widget token")
    return widget


def get_tier_message_limit(tier: Tier) -> int:
    return {"diy": 5000, "managed": 20000, "enterprise": 100000}[tier.value]