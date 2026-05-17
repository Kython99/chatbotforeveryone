"""Security utilities — JWT, password hashing, widget token generation."""
import secrets
import re
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from cryptography.fernet import Fernet
from .config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
WIDGET_TOKEN_RE = re.compile(r"^cfe_[a-f0-9]{64}$")


# ── Passwords ──────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT ────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    settings = get_settings()
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes))
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> Optional[dict]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None


# ── Widget Tokens ──────────────────────────────────────────────────

def generate_widget_token() -> str:
    """Generate a 64-char hex token prefixed with cfe_ (256-bit entropy)."""
    return f"cfe_{secrets.token_hex(32)}"


def validate_widget_token(token: str) -> bool:
    """Validate widget token format."""
    return bool(WIDGET_TOKEN_RE.match(token))


# ── Encryption (Fernet) ──────────────────────────────────────────────

_fernet: Optional[Fernet] = None


def get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        settings = get_settings()
        if not settings.encryption_key:
            raise RuntimeError("ENCRYPTION_KEY not set in environment")
        _fernet = Fernet(settings.encryption_key.encode())
    return _fernet


def encrypt_value(value: str) -> bytes:
    return get_fernet().encrypt(value.encode())


def decrypt_value(encrypted: bytes) -> str:
    return get_fernet().decrypt(encrypted).decode()