# Technical Architecture — ChatbotForEveryone

**Author:** Build Manager Agent
**Version:** 1.0
**Status:** Pending approval

---

## 1. Repository Structure

```
chatbotforeveryone/
├── .github/
│   └── workflows/
│       ├── ci.yml          # Lint, type-check, test
│       └── deploy.yml      # Deploy backend + frontend
│
├── backend/
│   ├── Dockerfile
│   ├── docker-compose.yml  # local dev (postgres + redis)
│   ├── requirements.txt
│   ├── alembic/            # DB migrations
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # FastAPI app entry
│   │   ├── config.py       # Settings from env
│   │   ├── dependencies.py # DB session, auth deps
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── routers/       # API route modules
│   │   │   ├── auth.py
│   │   │   ├── widgets.py
│   │   │   ├── chat.py
│   │   │   ├── rag.py
│   │   │   └── analytics.py
│   │   ├── services/       # Business logic
│   │   │   ├── auth_service.py
│   │   │   ├── chat_service.py
│   │   │   ├── rag_service.py
│   │   │   └── vector_db_service.py
│   │   └── core/
│   │       ├── security.py  # JWT, password hashing, token gen
│   │       ├── rate_limiter.py
│   │       └── exceptions.py
│   └── tests/
│       ├── unit/
│       └── integration/
│
├── frontend/
│   ├── apps/
│   │   ├── landing/        # Marketing site (Next.js or Vite SPA)
│   │   └── dashboard/      # User dashboard (React SPA)
│   └── packages/
│       └── widget/         # Embeddable chat widget (React library)
│
└── infrastructure/
    ├── railway/
    │   └── railway.toml
    └── terraform/
        └── main.tf         # AWS/GCP resources (future)
```

---

## 2. Backend — FastAPI

### Tech Details

| Concern | Choice |
|---|---|
| Framework | FastAPI 0.115+ with async views |
| Server | Uvicorn (ASGI, 4 workers) |
| ORM | SQLAlchemy 2.0 (async, asyncpg) |
| Migrations | Alembic |
| Auth | python-jose (JWT HS256), passlib (bcrypt) |
| Rate limiting | Redis (upstash) sliding window |
| Background jobs | Celery + Redis |
| Caching | Redis (question answer cache, 1hr TTL) |
| File storage | S3-compatible (Backblaze B2), boto3 |

### Configuration (Environment Variables)

```bash
# App
APP_ENV=production                    # development | staging | production
APP_NAME=ChatbotForEveryone
DEBUG=false
LOG_LEVEL=info

# Database
DATABASE_URL=postgresql://user:pass@host:5432/cfe
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

# Redis
REDIS_URL=rediss://user:pass@host:6379/0

# Auth
JWT_SECRET=<256-bit-hex>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=all-MiniLM-L6-v2
OPENAI_EMBEDDING_DIM=384

# S3
S3_ENDPOINT=https://s3.backblazeb2.com
S3_BUCKET=cfe-documents
S3_ACCESS_KEY=<key>
S3_SECRET_KEY=<secret>

# Stripe
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_DIY=price_...
STRIPE_PRICE_MANAGED=price_...
STRIPE_PRICE_ENTERPRISE=price_...

# CORS
ALLOWED_ORIGINS=https://chatbotforeveryone.com,https://www.chatbotforeveryone.com
```

### Database Models (Key Details)

**Widget Token Generation:**
```python
import secrets
def generate_widget_token() -> str:
    """32 bytes random hex → 64 char token"""
    return f"cfe_{secrets.token_hex(32)}"
```

**Chat Message Rate Limit (Redis):**
```python
def check_rate_limit(token: str, tier: Tier) -> bool:
    limit = {"diy": 5000, "managed": 20000, "enterprise": 100000}[tier]
    key = f"ratelimit:{token}:{datetime.utcnow().strftime('%Y-%m')}"
    count = redis.incr(key)
    if count == 1:
        redis.expire(key, 86400 * 31)  # Monthly reset
    return count <= limit
```

---

## 3. RAG Pipeline — Technical Spec

### Embedding Model

- **Model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Dimension:** 384 floats
- **Embedding batch size:** 32 (to manage memory)
- **Device:** CPU (no GPU required for this model)

### Chunking Strategy

```python
CHUNK_SIZE = 500          # characters
CHUNK_OVERLAP = 50        # characters
MIN_CHUNK_LENGTH = 50     # drop very short chunks

def chunk_text(text: str) -> list[str]:
    """Recursive character split with overlap."""
    if len(text) <= CHUNK_SIZE:
        return [text] if len(text) >= MIN_CHUNK_LENGTH else []
    
    split_point = text.rfind(' ', 0, CHUNK_SIZE)  # word boundary
    if split_point == -1:
        split_point = CHUNK_SIZE
    
    chunk = text[:split_point]
    remainder = text[split_point + CHUNK_OVERLAP:]
    return [chunk] + chunk_text(remainder)
```

### Vector Search (pgvector)

```sql
-- HNSW index for approximate nearest neighbor search
CREATE INDEX ON documents_chunks
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 128);

-- Query: top 4 most similar chunks
SELECT chunk_text, metadata,
       1 - (embedding <=> $1::vector) AS similarity
FROM documents_chunks d
JOIN documents doc ON doc.id = d.document_id
WHERE doc.user_id = $2
ORDER BY embedding <=> $1::vector
LIMIT 4;
```

### BYO Vector DB (DIY) — Pinecone Integration

```python
from pinecone import Pinecone

class PineconeService:
    def __init__(self, api_key: str, index_name: str, environment: str = "us-east-1"):
        self.pc = Pinecone(api_key)
        self.index = self.pc.Index(index_name)
        self.embedding_dim = 384
    
    def upsert_chunks(self, chunks: list[dict]):
        vectors = [{
            "id": chunk["id"],
            "values": self._embed(chunks["text"]),
            "metadata": {"text": chunk["text"]}
        } for chunk in chunks]
        self.index.upsert(vectors)
    
    def search(self, query_embedding: list[float], top_k: int = 4) -> list[dict]:
        result = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        return [{"text": r["metadata"]["text"], "score": r["score"]}
                for r in result["matches"]]
    
    def _embed(self, text: str) -> list[float]:
        # Uses same sentence-transformers model
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return model.encode(text).tolist()
```

---

## 4. Frontend — React Architecture

### Tech Details

| Concern | Choice |
|---|---|
| Framework | React 18 + TypeScript 5 |
| Bundler | Vite 5 |
| Routing | React Router 6 |
| State management | Zustand (simple, minimal boilerplate) |
| API client | Axios (interceptors for JWT refresh) |
| Styling | Tailwind CSS 3 |
| Forms | React Hook Form + Zod |
| Charts | Recharts (analytics) |
| Testing | Vitest + Playwright |

### State Architecture

```typescript
// stores/authStore.ts
interface AuthState {
  user: User | null
  token: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  isAuthenticated: boolean
}

// stores/chatStore.ts
interface ChatState {
  messages: Message[]
  sendMessage: (text: string) => Promise<void>
  startSession: (widgetToken: string) => void
}
```

### API Client Setup

```typescript
// lib/api.ts
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,  // httpOnly cookie for JWT
})

api.interceptors.request.use(config => {
  const token = authStore.getState().token
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  response => response,
  async error => {
    if (error.response?.status === 401) {
      // Attempt refresh → redirect to login on failure
      await authService.refresh()
    }
    return Promise.reject(error)
  }
)
```

### Widget Embed Library

```typescript
// packages/widget/src/index.tsx
export interface ChatbotForEveryoneConfig {
  token: string               // required, widget token
  apiUrl?: string             // default: https://api.chatbotforeveryone.com
  wsUrl?: string              // default: wss://api.chatbotforeveryone.com/ws
  themeColor?: string         // default: #2563eb
  position?: 'bottom-right' | 'bottom-left'
  welcomeMessage?: string
}

export function init(config: ChatbotForEveryoneConfig) {
  // 1. Validate token format (cfe_...)
  // 2. Create FAB button + chat window
  // 3. Connect WebSocket or fall back to REST
  // 4. Handle token refresh / reconnect
}

window.ChatbotForEveryone = { init }
```

---

## 5. Security Implementation

### Password Hashing

```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
```

### Widget Token Security

```python
import secrets
import re

WIDGET_TOKEN_RE = re.compile(r'^cfe_[a-f0-9]{64}$')

def generate_widget_token() -> str:
    return f"cfe_{secrets.token_hex(32)}"

def validate_widget_token(token: str) -> bool:
    return bool(WIDGET_TOKEN_RE.match(token))
```

### JWT Auth

```python
from jose import jwt, JWTError

ALGORITHM = "HS256"
SECRET_KEY = os.environ["JWT_SECRET"]

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=24))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
```

### BYO Vector DB Credential Encryption

```python
from cryptography.fernet import Fernet

fernet = Fernet(settings.ENCRYPTION_KEY)  # 32-byte key from env

def store_vector_db_creds(user_id: UUID, provider: str, api_key: str):
    encrypted_key = fernet.encrypt(api_key.encode())
    # Store encrypted_key in vector_db_configs table
    pass

def get_vector_db_creds(user_id: UUID) -> dict:
    row = db.query(VectorDbConfig).filter_by(user_id=user_id).first()
    return {
        "provider": row.provider,
        "api_key": fernet.decrypt(row.encrypted_api_key).decode(),
        "index_name": row.index_name
    }
```

---

## 6. Background Jobs (Celery)

```python
# tasks/document_tasks.py
from celery import Celery
celery_app = Celery("cfe", broker=os.environ["REDIS_URL"])

@celery_app.task(bind=True, max_retries=3)
def process_document(self, document_id: UUID, user_id: UUID):
    try:
        doc = get_document(document_id)
        
        # 1. Download from S3
        content = download_from_s3(doc.storage_path)
        
        # 2. Extract text
        text = extract_text(content, doc.file_type)  # pdfminer / bs4
        
        # 3. Chunk
        chunks = chunk_text(text)
        
        # 4. Embed
        embeddings = embed_chunks(chunks)  # batch encode
        
        # 5. Store in pgvector
        upsert_chunks_to_pgvector(document_id, chunks, embeddings)
        
        # 6. Update status
        update_document_status(document_id, "done", chunk_count=len(chunks))
        
    except Exception as exc:
        update_document_status(document_id, "failed", error=str(exc))
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
```

---

## 7. CI/CD Pipeline

### GitHub Actions — CI

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Python setup
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install backend deps
        run: pip install -r backend/requirements.txt
      
      - name: Run flake8
        run: flake8 backend/app --max-line-length=100 --ignore=E501,W503
      
      - name: Run mypy
        run: mypy backend/app --ignore-missing-imports
      
      - name: Run pytest
        run: pytest backend/tests/ -v --tb=short

      - name: Node setup (frontend)
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      
      - name: Install frontend deps
        run: npm ci --workspaces
      
      - name: Lint frontend
        run: npm run lint --workspace=frontend/apps/dashboard
      
      - name: Type check frontend
        run: npm run typecheck --workspace=frontend/apps/dashboard
      
      - name: Test frontend
        run: npm test --workspace=frontend/apps/dashboard -- --coverage
```

### GitHub Actions — Deploy

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Railway-deploy/action@v2
        with:
          railway_token: ${{ secrets.RAILWAY_TOKEN }}
          service: backend
      
  deploy-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to Vercel
        run: npx vercel --prod --token=${{ secrets.VERCEL_TOKEN }}
```

---

## 8. Monitoring & Observability

### Health Check Endpoint

```python
@app.get("/health")
async def health():
    db_ok = await check_db_connection()
    redis_ok = await check_redis()
    return {
        "status": "healthy" if db_ok and redis_ok else "degraded",
        "database": "ok" if db_ok else "error",
        "redis": "ok" if redis_ok else "error",
        "version": os.environ.get("APP_VERSION", "dev")
    }
```

### Sentry Integration

```python
import sentry_sdk
sentry_sdk.init(
    dsn=os.environ["SENTRY_DSN"],
    environment=settings.APP_ENV,
    traces_sample_rate=0.1,  # 10% of transactions sampled
    send_pii=False,
)
```

### Frontend Error Boundary

```typescript
class ErrorBoundary extends React.Component {
  componentDidCatch(error: Error, info: ErrorInfo) {
    Sentry.captureException(error, { extra: info })
    this.setState({ hasError: true })
  }
}
```

---

## 9. Performance Targets

| Metric | Target | How |
|---|---|---|
| Time to First Byte (TTFB) | < 200ms | Vercel Edge, CDN caching |
| Chat API response (p95) | < 1.5s (no RAG), < 3s (with RAG) | Redis cache, async processing |
| Document processing | < 60s for 10-page PDF | Celery worker, batch embedding |
| Widget JS bundle | < 50KB gzipped | Vite tree-shaking, code splitting |
| pgvector ANN latency | < 50ms | HNSW index (m=16, ef=128) |
| LLM call latency | < 2s | OpenAI API, gpt-4o-mini |

---

## 10. Future Considerations (Post-MVP)

- [ ] Multi-region deployment (EU + US data residency for GDPR)
- [ ] Fine-tuning custom LLM on platform conversation data
- [ ] A/B testing for widget conversation flows
- [ ] Native mobile SDK (iOS/Android WebView wrapper)
- [ ] Zapier / Make.com integration
- [ ] White-label option for agencies
- [ ] Conversation export to CSV/JSON for training data

---

*Status: Pending Kaien approval*