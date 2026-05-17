# Solution Architecture — ChatbotForEveryone

**Author:** Build Manager Agent
**Version:** 1.0
**Status:** Pending approval

---

## 1. Architecture Overview

### High-Level System Context

```
                                      ┌─────────────────────────┐
                                      │     Website Visitor     │
                                      └────────────┬────────────┘
                                                   │
                                          <script> embed
                                                   │
                                                   ▼
┌──────────────────────────────────────────────────────────────┐
│                    PUBLIC EDGE                              │
│   Vercel CDN (landing, static assets)                       │
│   /bot.js — widget JS bundle (CDN-cached)                   │
└──────────────────────────┬─────────────────────────────────┘
                           │
                           ▼ HTTP/WebSocket
┌──────────────────────────────────────────────────────────────┐
│                  FASTAPI BACKEND (Railway)                    │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │  Auth API    │  │  Chat API    │  │  RAG API         │   │
│  │  /auth/*    │  │  /chat       │  │  /rag/*          │   │
│  │              │  │  /ws/*       │  │                  │   │
│  └──────┬───────┘  └──────┬───────┘  └────────┬─────────┘   │
│         │                 │                     │             │
│         └─────────────────┼─────────────────────┘             │
│                           │                                   │
│                    ┌──────▼──────┐                           │
│                    │  Core Logic  │                           │
│                    │  Services    │                           │
│                    └──────┬───────┘                           │
│                           │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │
           ┌───────────────┼────────────────┐
           │               │                │
           ▼               ▼                ▼
    ┌────────────┐  ┌─────────────┐  ┌────────────────┐
    │ PostgreSQL │  │  pgvector  │  │  OpenAI API    │
    │ (metadata) │  │ (vectors)  │  │  (LLM calls)   │
    └────────────┘  └─────────────┘  └────────────────┘
                                                      
    DIY tier: ─────────────────────────────► Pinecone/Weaviate
                                              (customer BYO)
```

---

## 2. Tier-Based Data Flow

### Managed / Enterprise — Platform-Hosted RAG

```
Visitor message
      │
      ▼
Widget ──→ FastAPI /chat ──→ RAG Pipeline
                              │
                              ├── chunk query
                              │       │
                              │       ▼
                              │  pgvector similarity search
                              │       │
                              │       ▼
                              │  top-k chunks returned
                              │       │
                              └──→ LLM prompt (context + question)
                                      │
                                      ▼
                              OpenAI GPT-4o-mini
                                      │
                                      ▼
                              Bot response + source citations
                                      │
                                      ▼
                              Widget displays message
```

### DIY Tier — Customer BYO Vector DB

```
Visitor message
      │
      ▼
Widget ──→ FastAPI /chat ──→ Check tier
                              │
                              ├── DIY → route to Pinecone/Weaviate API
                              │              (customer credentials from DB)
                              │                    │
                              │                    ▼
                              │              Customer's vector DB
                              │                    │
                              │                    ▼
                              │              Top-k chunks
                              │
                              └──→ LLM prompt (same as managed)
                                      │
                                      ▼
                              Bot response + source citations
```

---

## 3. Database Schema

### PostgreSQL (metadata + user data)

```
users
  ├── id (UUID, PK)
  ├── email (UNIQUE, indexed)
  ├── hashed_password
  ├── company_name
  ├── tier (enum: diy / managed / enterprise)
  ├── plan_status (active / trial / cancelled)
  ├── stripe_customer_id
  ├── created_at
  └── updated_at

widget_tokens
  ├── id (UUID, PK)
  ├── token (UNIQUE, indexed)  -- cfe_xxxxxxxx prefix
  ├── user_id (FK → users)
  ├── website_name
  ├── theme_color (default #2563eb)
  ├── position (bottom-right / bottom-left)
  ├── is_active
  ├── created_at
  └── last_used_at

chat_sessions
  ├── id (UUID, PK)
  ├── widget_token_id (FK → widget_tokens)
  ├── external_session_id (client UUID)
  ├── started_at
  ├── ended_at
  └── metadata (JSONB)

chat_messages
  ├── id (UUID, PK)
  ├── session_id (FK → chat_sessions)
  ├── role (user / assistant)
  ├── content (TEXT)
  ├── tokens_used (INT)
  ├── sources (JSONB)  -- RAG citations
  ├── latency_ms (INT)
  └── created_at

documents
  ├── id (UUID, PK)
  ├── user_id (FK → users)
  ├── widget_token_id (FK → widget_tokens, nullable)
  ├── filename
  ├── file_type (pdf / txt / md / url)
  ├── file_size_bytes (INT)
  ├── chunk_count (INT)
  ├── status (pending / processing / done / failed)
  ├── error_message (TEXT, nullable)
  ├── storage_path (S3 key or local)
  └── created_at / processed_at

vector_db_configs  -- for DIY tier
  ├── id (UUID, PK)
  ├── user_id (FK → users, UNIQUE)
  ├── provider (pinecone / weaviate)
  ├── api_key (encrypted)
  ├── index_name
  └── last_tested_at
```

### pgvector (vector storage — Managed/Enterprise)

```
documents_chunks
  ├── id (UUID, PK)
  ├── document_id (FK → documents)
  ├── chunk_text (TEXT)
  ├── embedding (vector[384])  -- all-MiniLM-L6-v2
  ├── chunk_index (INT)
  └── metadata (JSONB)

-- HNSW index for fast ANN search
CREATE INDEX ON documents_chunks USING hnsw (embedding vector_cosine_ops);
```

---

## 4. API Design

### Authentication Flow

```
User registers/login → receives JWT (24h expiry)
  → JWT stored in localStorage / httpOnly cookie
  → All API calls include: Authorization: Bearer <jwt>

Widget auth:
  → Script tag carries data-token="cfe_xxx"
  → Widget sends X-Widget-Token: cfe_xxx header
  → Backend maps token → user → tier
  → No JWT required for public chat (rate-limited per token)
```

### Endpoints

#### Auth
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | None | Create account |
| POST | `/auth/login` | None | Login → JWT |
| GET | `/auth/me` | JWT | Current user info |
| POST | `/auth/logout` | JWT | Invalidate session |

#### Widgets
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/widgets` | JWT | Create widget token |
| GET | `/widgets` | JWT | List user's widgets |
| GET | `/widgets/{id}` | JWT | Widget details |
| PATCH | `/widgets/{id}` | JWT | Update settings |
| DELETE | `/widgets/{id}` | JWT | Revoke token |
| POST | `/widgets/{id}/regenerate` | JWT | New token |

#### Chat
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/chat` | Widget token | Send message (REST) |
| WS | `/ws/{token}` | Widget token | Streaming chat (WS) |

#### RAG
| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/rag/documents` | JWT | Upload document |
| GET | `/rag/documents` | JWT | List documents |
| GET | `/rag/documents/{id}` | JWT | Document details |
| DELETE | `/rag/documents/{id}` | JWT | Delete + re-index |
| GET | `/rag/search` | JWT | Test search |
| POST | `/rag/ingest/text` | JWT | Ingest raw text |

#### Analytics
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/analytics/overview` | JWT | Dashboard stats |
| GET | `/analytics/popular` | JWT | Popular questions |
| GET | `/analytics/conversations` | JWT | Recent sessions |

#### Settings
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/settings/vector-db` | JWT | Get DIY vector DB config |
| PUT | `/settings/vector-db` | JWT | Save/update config |
| POST | `/settings/vector-db/test` | JWT | Test connection |

---

## 5. Chat Processing Flow (Detailed)

```
1. Widget sends: { message: "...", session_id: "uuid" }
   ↳ Via REST POST /chat OR WebSocket /ws/{token}

2. Backend validates widget_token
   ↳ Rate limit check (per tier: 5000/20000/100000 msgs/mo)
   ↳ Quota check → 429 if exceeded

3. RAG Retrieval (Managed/Enterprise):
   a. Embed user query → 384-dim vector (all-MiniLM-L6-v2)
   b. pgvector ANN search → top 4 chunks
   c. Pack chunks as context window

4. RAG Retrieval (DIY):
   a. Embed query
   b. Call Pinecone/Weaviate API with customer credentials
   c. Receive top-k chunks
   d. Pack as context

5. LLM Call:
   a. Build prompt:
      - System: "You are a helpful chatbot. Use the context to answer."
      - Context: [retrieved chunks with source labels]
      - Conversation: [last 3 messages for context]
      - User: [current message]
   b. Call OpenAI: gpt-4o-mini, temperature=0.7, max_tokens=800
   c. Track tokens_used for billing

6. Save to DB:
   a. ChatMessage (user + assistant)
   b. Update session (last_activity)
   c. Increment analytics counters

7. Return: { response: "...", sources: [...], session_id: "..." }
   ↳ WebSocket: stream token-by-token for real-time feel
```

---

## 6. Document Processing Flow

```
1. User uploads file (PDF/TXT/MD/URL)
   ↳ Max size: 10MB
   ↳ Virus scan (ClamAV — future)

2. POST /rag/documents → returns { upload_url, document_id }
   ↳ File uploaded directly to S3 (presigned URL)
   ↳ DB record created with status=pending

3. Background job triggered (Celery + Redis):
   a. Download file from S3
   b. Extract text:
      - PDF: pdfminer / PyPDF2
      - TXT/MD: raw text
      - URL: fetch + BeautifulSoup
   c. Chunk: 500 chars, 50-char overlap, recursive split
   d. Embed chunks: all-MiniLM-L6-v2 → 384-dim vectors
   e. Upsert to pgvector: document_id + chunk_index + embedding
   f. Update DB: status=done, chunk_count=N

4. On failure:
   a. Mark status=failed
   b. Store error_message
   c. Send webhook to user email (Managed/Enterprise)

5. Delete flow:
   a. DELETE /rag/documents/{id}
   b. Remove from S3
   c. Delete from pgvector (by document_id filter)
   d. Re-index affected chunks
```

---

## 7. Multi-Tenancy

**Isolation strategy:** Soft isolation with row-level security (PostgreSQL RLS)

- Each widget_token belongs to exactly one user (owner_id FK)
- RAG queries scoped to `widget_token.user_id`
- pgvector chunk deletion scoped by `document.user_id`
- Rate limits enforced per `widget_token` (Redis sorted set)
- No cross-tenant data access possible

---

## 8. Security Model

| Threat | Mitigation |
|---|---|
| Token guessing | 32-byte random hex, `cfe_` prefix, 256-bit entropy |
| Widget theft (copy embed code) | Token is public — but rate-limited + no write access |
| LLM prompt injection | Input sanitization, strict system prompt |
| Data exfiltration | All PII encrypted at rest (AES-256), TLS in transit |
| BYO vector DB credential exposure | Stored encrypted (Fernet), never logged |
| CSRF | SameSite cookies + CSRF token on mutations |
| Rate limit bypass | Redis sliding window per IP + per token |

---

## 9. Deployment Architecture

```
GitHub (main branch)
       │
       ▼ (CI/CD)
┌────────────────────────────────────────────────────┐
│  GitHub Actions CI                                   │
│  ├── Lint (flake8, eslint)                          │
│  ├── Type check (mypy, tsc --noEmit)                │
│  ├── Unit tests (pytest, vitest)                   │
│  └── Build (docker, frontend bundle)               │
└────────────────────────────────────────────────────┘
       │ on merge to main
       ▼
┌────────────────────────────────────────────────────┐
│  Railway (Backend)                                  │
│  ├── FastAPI on uvicorn (2× redundancy)             │
│  ├── PostgreSQL (Railway managed)                  │
│  ├── Redis (upstash) — rate limiting + cache        │
│  ├── Celery workers — document processing          │
│  └── S3 (Backblaze B2) — document storage          │
└────────────────────────────────────────────────────┘
       │
       ▼ (on successful deploy)
┌────────────────────────────────────────────────────┐
│  Vercel (Frontend)                                  │
│  ├── Landing page (ISR, edge cached)                │
│  ├── Dashboard app (React, SPA)                   │
│  └── /bot.js → CDN-cached widget bundle            │
└────────────────────────────────────────────────────┘
```

---

## 10. Observability

| Concern | Tool |
|---|---|
| Error tracking | Sentry (backend + frontend) |
| Uptime monitoring | Better Uptime (99.5%/99.9% SLA) |
| Performance traces | Langfuse (LLM call quality) |
| Log aggregation | Railway logs + Datadog |
| Alerting | PagerDuty (on-call for Enterprise) |

---

## 11. Third-Party Integrations

| Service | Use |
|---|---|
| OpenAI | LLM (GPT-4o-mini) |
| Pinecone / Weaviate | DIY tier vector DB |
| Stripe | Subscription billing |
| SendGrid | Transactional emails |
| Sentry | Error tracking |
| Vercel | Frontend hosting |
| Railway | Backend hosting |
| Backblaze B2 | Document storage |

---

*Status: Pending Kaien approval*