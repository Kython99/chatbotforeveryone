# Business Analysis — ChatbotForEveryone

**Author:** Build Manager Agent
**Version:** 1.0
**Status:** Approved

---

## 1. Product Vision

ChatbotForEveryone is a B2B SaaS platform enabling any business to add a RAG-powered AI chatbot to their website via a single `<script>` tag. No engineering required. The chatbot answers questions using the business's own documents — pricing pages, FAQs, documentation, knowledge bases.

**Core value proposition:** "Your website, your knowledge, instant AI support — in 5 minutes."

---

## 2. Target Customers

| Segment | Profile | Biggest Pain |
|---|---|---|
| Small business | 1–50 employees, no dev team | Can't afford custom chatbot dev |
| Marketing team | Needs fast deployment, measurable ROI | Slow time-to-live for AI tools |
| SaaS startup | Product docs, community support | High support ticket volume |
| Enterprise | Compliance, custom branding, team access | Existing solutions are expensive + slow |

---

## 3. Pricing — Revenue Model

**3 tiers, monthly billing:**

| | DIY | Managed | Enterprise |
|---|---|---|---|
| Price | $49/mo | $149/mo | $399/mo |
| Messages | 5,000/mo | 20,000/mo | 100,000/mo |
| Widget embeds | 1 | 5 | 20 |
| Document storage | 0MB (BYO vector DB) | 100MB | 1GB |
| Custom branding | ❌ | ✅ | ✅ |
| Analytics | Basic | Full | Full + CSV export |
| API access | ❌ | ❌ | ✅ |
| Team seats | — | — | 10 |
| Support | Email | Priority | Dedicated |
| SLA | — | 99.5% | 99.9% |

**BYO Vector DB (DIY):** Customer provides their own Pinecone/Weaviate credentials via dashboard. No documents stored for DIY tier.

---

## 4. User Stories

### Visitor (end user)
- As a **visitor**, I want to chat with the widget and get accurate answers from the business's own content, so I don't have to hunt through pages.

### Customer (widget owner)
- As a **DIY customer**, I want to connect my own Pinecone/Weaviate so my data stays in my infrastructure.
- As a **Managed customer**, I want to upload PDFs and documents so the chatbot learns from my content.
- As a **Managed customer**, I want to see analytics so I know what customers are asking.
- As an **Enterprise customer**, I want team seats so multiple people can manage the bot.
- As an **Enterprise customer**, I want API access so I can integrate chatbot into my own tools.

### Admin (platform owner)
- As an **admin**, I want to provision customer accounts so I can manage the platform.
- As an **admin**, I want to see platform-wide metrics so I can monitor health.

---

## 5. Core User Flows

**Flow 1 — Sign Up & First Embed**
1. User lands on page → clicks "Start Free Trial"
2. Registers with email + password + company name
3. Chooses plan (DIY / Managed / Enterprise)
4. Gets directed to dashboard
5. Creates first widget token (names their website)
6. Copies embed code → pastes into website `<head>`
7. Chatbot is live immediately

**Flow 2 — Uploading Knowledge (Managed/Enterprise)**
1. User logs in → Dashboard → Knowledge Base tab
2. Uploads documents (PDF, TXT, Markdown) OR pastes text
3. System shows processing status → chunks + embeds
4. User tests with "Preview Chat" in dashboard
5. Widget is now RAG-powered

**Flow 3 — Chat Interaction**
1. Website visitor sees chat bubble (bottom-right by default)
2. Clicks → chat window opens
3. Types question → widget sends to API (REST or WS)
4. RAG retrieves relevant chunks → LLM generates answer
5. Answer displayed in < 3s

**Flow 4 — DIY Vector DB Setup**
1. User sets up Pinecone/Weaviate account
2. In dashboard → Settings → Vector DB tab
3. Pastes API key + index name
4. System tests connection → saves
5. All RAG queries route to customer's vector DB

---

## 6. Competitive Landscape

| Competitor | Price | Weakness | Our Advantage |
|---|---|---|---|
| Intercom Fin | $0.99/message | Expensive at scale, generic AI | BYO vector DB (DIY), much cheaper |
| Zendesk AI | $55/agent/mo | Complex setup, agent-focused | Visitor-facing widget, 5-min embed |
| Botpress | $49/mo (pro) | Requires technical setup | No-code, single tag embed |
| Chatbase | $39/mo | Limited RAG, basic analytics | Full RAG pipeline, Enterprise tier |

---

## 7. Success Metrics

| Metric | Target |
|---|---|
| Trial → Paid conversion | > 20% |
| Time from sign-up to first chat | < 10 minutes |
| Chat response latency (p95) | < 3 seconds |
| Uptime | > 99.5% |
| Monthly churn | < 3% |

---

## 8. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| LLM cost overruns (high message volume) | Medium | High | Tier-based rate limiting; cache frequent queries |
| RAG quality issues (wrong answers) | Medium | High | Source citation display; human-in-loop feedback |
| Competitor price war | Medium | Medium | Focus on BYO vector DB differentiator |
| Vector DB API rate limits (DIY tier) | Low | Low | Fallback to managed pgvector with customer opt-in |

---

*Approved: 2026-05-16*