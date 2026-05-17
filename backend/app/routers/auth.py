"""Auth router — register, login, logout, /me."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.dependencies import get_db
from app.core.security import hash_password, verify_password, create_access_token
from app.core.exceptions import UnauthorizedException
from app.models.database import User
from app.schemas.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == req.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=req.email,
        hashed_password=hash_password(req.password),
        company_name=req.company_name,
        tier=req.tier,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token({"sub": str(user.id), "tier": user.tier.value})
    return TokenResponse(access_token=token, tier=user.tier.value, user_id=str(user.id))


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == req.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": str(user.id), "tier": user.tier.value})
    return TokenResponse(access_token=token, tier=user.tier.value, user_id=str(user.id))


@router.get("/me", response_model=UserResponse)
async def me(db: AsyncSession = Depends(get_db), user: User = Depends(__import__("app.dependencies", fromlist=["get_current_user"]).get_current_user)):
    return UserResponse(
        id=str(user.id),
        email=user.email,
        company_name=user.company_name,
        tier=user.tier.value,
        plan_status=user.plan_status.value,
        created_at=user.created_at,
    )


@router.post("/logout")
async def logout():
    # JWT is stateless; client discards token. Server can maintain a denylist in Redis.
    return {"message": "Logged out — please discard your token"}