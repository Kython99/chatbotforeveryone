# ChatbotForEveryone

AI chatbot SaaS platform — add a RAG-powered embeddable chat widget to any website via a single `<script>` tag.

**3 pricing tiers:**
- 🛠️ **DIY** — $49/mo · Bring your own Pinecone/Weaviate
- 🚀 **Managed** — $149/mo · 100MB hosted storage, full branding
- 🏢 **Enterprise** — $399/mo · 1GB storage, API access, team seats

---

## Project Structure

```
chatbotforeveryone/
├── .github/workflows/ci.yml    # CI pipeline
├── backend/
│   ├── requirements.txt        # Python dependencies
│   └── app/
│       ├── main.py             # FastAPI entry point
│       ├── config.py           # Settings from env
│       ├── dependencies.py     # Auth dependencies
│       ├── schemas/schemas.py  # Pydantic request/response
│       ├── models/database.py   # SQLAlchemy models
│       ├── routers/
│       │   ├── auth.py         # Register, login, /me
│       │   ├── widgets.py      # Widget token CRUD
│       │   ├── chat.py         # REST + WebSocket chat
│       │   ├── rag.py          # Document upload, ingest, search
│       │   └── analytics.py    # Stats, popular questions
│       ├── services/
│       │   ├── rag_service.py       # Chunk → embed → retrieve
│       │   └── vector_db_service.py # Pinecone/Weaviate BYO support
│       └── core/
│           ├── config.py       # Environment variables
│           ├── database.py      # Async SQLAlchemy + Redis
│           ├── security.py      # JWT, bcrypt, widget tokens
│           └── exceptions.py    # Custom HTTP exceptions
└── frontend/
    ├── landing/
    │   ├── index.html          # Marketing page
    │   └── register.html        # Sign-up page
    ├── dashboard/
    │   └── dashboard.html       # User dashboard (stats, KB, widgets, analytics, settings)
    └── widget/
        ├── package.json
        ├── tsconfig.json
        ├── vite.config.ts
        └── src/index.tsx        # React widget (IIFE + ESM)
```

---

## Quick Start

### Backend

```bash
cd backend
cp .env.example .env   # Fill in DATABASE_URL, OPENAI_API_KEY, JWT_SECRET, ENCRYPTION_KEY
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend (static, no build needed)

```bash
# Just open these files in a browser or serve with:
cd frontend/landing && python -m http.server 5173
# Dashboard at http://localhost:5173/dashboard/dashboard.html
```

### Widget (dev)

```bash
cd frontend/widget
npm install
npm run dev       # Vite dev server
npm run build     # IIFE + ESM bundles to dist/
```

---

## Embed the Widget

```html
<!-- Option 1: data attributes (simplest) -->
<script src="https://chatbotforeveryone.com/bot.js"
  data-token="cfe_xxxxxxxxxxxxxxxx"
  data-theme-color="#2563eb"
  data-position="bottom-right">
</script>

<!-- Option 2: JavaScript API -->
<script>
  ChatbotForEveryone.init({
    token: 'cfe_xxxxxxxxxxxxxxxx',
    apiUrl: 'https://api.chatbotforeveryone.com',
    themeColor: '#2563eb',
    position: 'bottom-right',
    welcomeMessage: 'Hi! How can I help you today?'
  });
</script>
```

---

## API Reference

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | None | Create account |
| POST | `/auth/login` | None | Login → JWT |
| GET | `/auth/me` | JWT | Current user |
| POST | `/widgets` | JWT | Create widget token |
| GET | `/widgets` | JWT | List widgets |
| POST | `/chat` | X-Widget-Token | Send message (REST) |
| WS | `/ws/{token}` | Token (path) | Streaming chat (WS) |
| POST | `/rag/documents` | JWT | Upload file |
| POST | `/rag/ingest/text` | JWT | Ingest raw text |
| GET | `/rag/documents` | JWT | List documents |
| GET | `/rag/search` | JWT | Test RAG search |
| DELETE | `/rag/documents/{id}` | JWT | Delete document |
| GET | `/analytics/overview` | JWT | Dashboard stats |
| GET | `/analytics/popular` | JWT | Top questions |
| GET | `/analytics/conversations` | JWT | Recent sessions |

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes (prod) | `sqlite:///cfe.db` | PostgreSQL connection string |
| `REDIS_URL` | Yes (prod) | `redis://localhost:6379/0` | Redis for rate limiting + Celery |
| `JWT_SECRET` | Yes (prod) | — | 256-bit hex string for JWT signing |
| `ENCRYPTION_KEY` | Yes (prod) | — | Fernet key for BYO vector DB credentials |
| `OPENAI_API_KEY` | Yes | — | OpenAI API key (GPT-4o-mini) |
| `OPENAI_CHAT_MODEL` | No | `gpt-4o-mini` | LLM model name |
| `OPENAI_EMBEDDING_MODEL` | No | `all-MiniLM-L6-v2` | Sentence-transformers model |
| `ALLOWED_ORIGINS` | No | localhost | CORS origins (comma-separated) |

---

## Database

PostgreSQL with pgvector extension. Schema includes:

- **users** — accounts, tier, plan status
- **widget_tokens** — per-website embed tokens
- **chat_sessions** — visitor conversation sessions
- **chat_messages** — messages with RAG sources
- **documents** — uploaded file metadata
- **document_chunks** — embedded text chunks (pgvector)
- **vector_db_configs** — encrypted BYO credentials

---

## Todo

- [ ] Add `.env.example` file
- [ ] Add Alembic migrations
- [ ] Add pytest unit tests
- [ ] Configure Stripe billing
- [ ] Add Celery task for document processing
- [ ] Add S3 upload for documents
- [ ] Deploy to Railway + Vercel
- [ ] Set up Sentry monitoring
- [ ] Add Better Uptime SLA monitoring
- [ ] Configure custom domain