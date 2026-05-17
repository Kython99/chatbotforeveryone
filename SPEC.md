# ChatbotForEveryone — Master SPEC

**Version:** 1.0
**Project:** ChatbotForEveryone SaaS Platform
**GitHub:** github.com/kython99/chatbotforeveryone
**Repo:** `git@github.com:kython99/chatbotforeveryone.git`

---

## 1. Overview

**What it is:** A B2B SaaS platform enabling any business to add an AI chatbot to their website via a single script tag embed. The chatbot is powered by the customer's own documents (RAG pipeline).

**Who it's for:** Small businesses, marketing teams, SaaS startups, support teams who want a chatbot without engineering overhead.

---

## 2. Pricing Tiers

| Feature | DIY ($49/mo) | Managed ($149/mo) | Enterprise ($399/mo) |
|---|---|---|---|
| Chat widget | ✅ | ✅ | ✅ |
| Monthly messages | 5,000 | 20,000 | 100,000 |
| Document storage | 0 (BYO vector DB) | 100MB | 1GB |
| Widget embeds | 1 | 5 | 20 |
| Custom branding | ❌ | ✅ | ✅ |
| Analytics dashboard | Basic | Full | Full + exports |
| API access | ❌ | ❌ | ✅ |
| Team seats | — | — | 10 |
| Priority support | ❌ | ✅ | ✅ |
| SLA | — | 99.5% | 99.9% |

---

## 3. Tech Stack

- **Frontend:** React 18 + TypeScript + Vite
- **Backend:** FastAPI (Python 3.11+) + Uvicorn
- **Database:** PostgreSQL + pgvector (for managed/enterprise)
- **Vector DB options:**
  - Managed/Enterprise: pgvector (hosted)
  - DIY: customer provides Pinecone or Weaviate API credentials
- **Auth:** JWT (HS256)
- **Chat:** REST + WebSocket
- **RAG:** sentence-transformers (all-MiniLM-L6-v2) → FAISS / pgvector
- **LLM:** OpenAI GPT-4o-mini (configurable API key)
- **Deploy target:** Vercel (frontend) + Railway/Render (backend)

---

## 4. Architecture

```
[Website] → <script embed> → [React Widget] → [FastAPI] → [PostgreSQL + pgvector]
                                       ↓
                                  [OpenAI API]
                                       ↓
                               [RAG Pipeline]
```

### Widget Token Flow
1. User registers → gets widget_token (UUID prefixed `cfe_`)
2. Token is embedded via `data-token="cfe_xxx"` in script tag
3. Widget authenticates to FastAPI using widget_token as bearer

---

## 5. Project Structure

```
/data/projects/chatbotforeveryone/
├── SPEC.md                    # This file
├── README.md
├── docs/
│   ├── BA.md                  # Business Analysis requirements
│   ├── UX.md                  # UX wireframes & flows
│   ├── SOLUTION_ARCH.md       # Solution architecture
│   └── TECH_ARCH.md           # Technical architecture
└── src/
    ├── backend/
    │   ├── main.py
    │   ├── requirements.txt
    │   ├── api/
    │   │   ├── auth.py
    │   │   ├── chat.py
    │   │   ├── embed.py
    │   │   └── rag.py
    │   ├── core/
    │   │   ├── config.py
    │   │   └── models.py
    │   └── rag/
    │       └── pipeline.py
    └── frontend/
        ├── landing/           # Marketing page
        ├── widget/            # Embeddable widget (React)
        └── dashboard/          # User dashboard (React)
```

---

## 6. API Endpoints

### Auth
- `POST /auth/register` → `{ email, password, company_name, tier }` → `{ access_token, tier }`
- `POST /auth/login` → `{ email, password }` → `{ access_token, tier }`
- `GET /auth/me` → current user info

### Widget
- `POST /embed` → `{ website_name }` → `{ widget_token, embed_code }`
- `GET /embed` → list user's widget tokens

### Chat
- `POST /chat` → `{ message, session_id? }` → `{ response, session_id, sources }`
- `WS /ws/{widget_token}` → WebSocket streaming chat

### RAG
- `POST /rag/ingest` → `{ content, filename, metadata? }` → `{ chunks_created, document_id }`
- `GET /rag/search` → `?query=&top_k=` → `{ results[] }`
- `GET /rag/documents` → list ingested documents
- `DELETE /rag/documents/{id}` → delete document + re-index

### Analytics
- `GET /analytics/overview` → `{ total_chats, total_messages, avg_response_time }`
- `GET /analytics/popular` → `{ questions[] }`

---

## 7. Widget Embed Code

```html
<script
  src="https://chatbotforeveryone.com/bot.js"
  data-token="cfe_xxxxxxxxxxxxxxxx"
  data-api-url="https://api.chatbotforeveryone.com"
  data-theme-color="#3b82f6"
  data-position="bottom-right">
</script>
```

---

## 8. Design System

**Colors:**
- Primary: `#2563eb` (trust blue)
- Primary Dark: `#1d4ed8`
- Accent: `#0ea5e9` (sky blue)
- Background: `#f8fafc` (light gray)
- Surface: `#ffffff`
- Text Primary: `#0f172a`
- Text Secondary: `#64748b`
- Border: `#e2e8f0`
- Success: `#10b981`
- Warning: `#f59e0b`
- Error: `#ef4444`

**Typography:** Inter (system fallback: -apple-system, sans-serif)

**Spacing:** 4px base unit (4, 8, 12, 16, 24, 32, 48, 64)

**Border radius:** 8px (cards), 6px (buttons), 4px (inputs)

**Shadows:**
- card: `0 1px 3px rgba(0,0,0,0.1), 0 1px 2px rgba(0,0,0,0.06)`
- elevated: `0 4px 12px rgba(0,0,0,0.1)`
- modal: `0 20px 40px rgba(0,0,0,0.15)`

---

## 9. Non-Functional Requirements

- **Latency:** Chat response < 2s (p95) for non-RAG; < 4s with RAG
- **Uptime:** 99.5% Managed, 99.9% Enterprise
- **Security:** JWT expiry 24h, widget tokens non-guessable, CORS restricted
- **Scalability:** Stateless FastAPI backend (horizontal scale); FAISS index per customer
- **GDPR:** No data sharing, conversation logs encrypted, export/delete capability

---

## 10. Todo / Implementation Tracker

- [x] SPEC.md created
- [ ] BA.md — business requirements
- [ ] UX.md — wireframes and user flows
- [ ] SOLUTION_ARCH.md — solution design
- [ ] TECH_ARCH.md — technical deep-dive
- [ ] Backend — FastAPI implementation
- [ ] Frontend — Landing page
- [ ] Frontend — Dashboard
- [ ] Frontend — Chat widget
- [ ] QA — Testing & review
- [ ] Deploy — Vercel + Railway