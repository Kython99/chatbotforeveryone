"""Widgets router — CRUD for embed tokens."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.dependencies import get_db, get_current_user
from app.core.security import generate_widget_token
from app.core.config import get_settings
from app.models.database import User, WidgetToken
from app.schemas.schemas import WidgetCreateRequest, WidgetUpdateRequest, WidgetResponse, EmbedCodeResponse

router = APIRouter()
settings = get_settings()


@router.post("", response_model=WidgetResponse, status_code=201)
async def create_widget(
    req: WidgetCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    token = generate_widget_token()
    widget = WidgetToken(
        token=token,
        user_id=user.id,
        website_name=req.website_name,
        theme_color=req.theme_color or "#2563eb",
        position=req.position or "bottom-right",
    )
    db.add(widget)
    await db.commit()
    await db.refresh(widget)
    return _widget_response(widget)


@router.get("", response_model=list[WidgetResponse])
async def list_widgets(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.user_id == user.id).order_by(WidgetToken.created_at.desc())
    )
    return [_widget_response(w) for w in result.scalars().all()]


@router.get("/{widget_id}", response_model=WidgetResponse)
async def get_widget(
    widget_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.id == widget_id, WidgetToken.user_id == user.id)
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    return _widget_response(widget)


@router.patch("/{widget_id}", response_model=WidgetResponse)
async def update_widget(
    widget_id: str,
    req: WidgetUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.id == widget_id, WidgetToken.user_id == user.id)
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    if req.website_name is not None:
        widget.website_name = req.website_name
    if req.theme_color is not None:
        widget.theme_color = req.theme_color
    if req.position is not None:
        widget.position = req.position
    if req.is_active is not None:
        widget.is_active = req.is_active
    await db.commit()
    await db.refresh(widget)
    return _widget_response(widget)


@router.delete("/{widget_id}", status_code=204)
async def delete_widget(
    widget_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.id == widget_id, WidgetToken.user_id == user.id)
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    await db.delete(widget)
    await db.commit()


@router.post("/{widget_id}/regenerate", response_model=WidgetResponse)
async def regenerate_token(
    widget_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.id == widget_id, WidgetToken.user_id == user.id)
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    widget.token = generate_widget_token()
    await db.commit()
    await db.refresh(widget)
    return _widget_response(widget)


@router.get("/{widget_id}/embed-code", response_model=EmbedCodeResponse)
async def get_embed_code(
    widget_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(WidgetToken).where(WidgetToken.id == widget_id, WidgetToken.user_id == user.id)
    )
    widget = result.scalar_one_or_none()
    if not widget:
        raise HTTPException(status_code=404, detail="Widget not found")
    embed_code = (
        f'<script src="https://chatbotforeveryone.com/bot.js" '
        f'data-token="{widget.token}" '
        f'data-api-url="https://api.chatbotforeveryone.com" '
        f'data-theme-color="{widget.theme_color}" '
        f'data-position="{widget.position}"></script>'
    )
    return EmbedCodeResponse(widget_token=widget.token, embed_code=embed_code)


def _widget_response(w: WidgetToken) -> WidgetResponse:
    return WidgetResponse(
        id=str(w.id),
        token=w.token,
        website_name=w.website_name,
        theme_color=w.theme_color,
        position=w.position,
        is_active=w.is_active,
        created_at=w.created_at,
        last_used_at=w.last_used_at,
    )