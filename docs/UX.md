# UX Design — ChatbotForEveryone

**Author:** Build Manager Agent
**Version:** 1.0
**Status:** Pending approval

---

## 1. Design Language

**Brand name:** ChatbotForEveryone
**Tagline:** "AI chatbot for every website"
**Personality:** Professional, trustworthy, approachable — B2B but not cold.

### Color Palette

| Token | Hex | Use |
|---|---|---|
| `primary` | `#2563eb` | CTAs, links, active states |
| `primary-dark` | `#1d4ed8` | Hover states |
| `accent` | `#0ea5e9` | Highlights, badges |
| `background` | `#f8fafc` | Page backgrounds |
| `surface` | `#ffffff` | Cards, modals |
| `text-primary` | `#0f172a` | Headings, body |
| `text-secondary` | `#64748b` | Captions, helper text |
| `border` | `#e2e8f0` | Dividers, input borders |
| `success` | `#10b981` | Positive states |
| `warning` | `#f59e0b` | Caution states |
| `error` | `#ef4444` | Error states |

**Neutral palette:** Grays `#f1f5f9`, `#e2e8f0`, `#cbd5e1`, `#94a3b8`, `#64748b`, `#475569`, `#1e293b`, `#0f172a`

### Typography

- **Font:** Inter (Google Fonts)
- **Fallback:** `-apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif`
- **Scale:** 12px (caption) → 14px (body) → 16px (lead) → 20px (h4) → 24px (h3) → 32px (h2) → 48px (h1)

### Spacing System

Base unit: 4px. Scale: 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80

### Shadows

```css
shadow-sm: 0 1px 2px rgba(0,0,0,0.05)
shadow-md: 0 4px 12px rgba(0,0,0,0.08)
shadow-lg: 0 8px 24px rgba(0,0,0,0.12)
shadow-xl: 0 20px 40px rgba(0,0,0,0.15)
```

### Border Radius

- `sm`: 4px (inputs, badges)
- `md`: 8px (cards, buttons)
- `lg`: 12px (modals, large panels)
- `xl`: 16px (feature cards)
- `full`: 9999px (pills, avatars)

---

## 2. Page Inventory

| Page | Route | Purpose |
|---|---|---|
| Landing | `/` | Marketing page — convert visitors to sign-ups |
| Register | `/register` | New account creation |
| Login | `/login` | Existing user authentication |
| Dashboard | `/dashboard` | Overview + quick actions |
| Knowledge Base | `/dashboard/knowledge` | Document upload + management |
| Widgets | `/dashboard/widgets` | Manage embed tokens |
| Analytics | `/dashboard/analytics` | Chat stats + popular questions |
| Settings | `/dashboard/settings` | Profile, plan, vector DB (DIY) |
| Pricing | `/pricing` | Plan comparison |

---

## 3. Wireframes

### Landing Page (`/`)

```
┌─────────────────────────────────────────────────────┐
│  LOGO                    Features  Pricing  Login    │
│                                          [Get Started]│
├─────────────────────────────────────────────────────┤
│                                                     │
│           AI chatbot for every website               │
│     Add an intelligent chatbot to any site in        │
│              just 5 minutes                          │
│                                                     │
│      [Start Free Trial — No card required]           │
│         [See how it works ↓]                        │
│                                                     │
│   ┌─────────────────────────────────────────────┐   │
│   │  [Browser Window]                            │   │
│   │  ● ● ●                    chatforeveryone   │   │
│   │  ┌─────────────────────────────────────────┐│   │
│   │  │                                    [^_x] ││   │
│   │  │  🤖 Hi! How can I help you today?      ││   │
│   │  │        ─────────────────────────       ││   │
│   │  │         What are your pricing plans?   ││   │
│   │  │                            [user bubble]││   │
│   │  │  💬  We offer 3 tiers: DIY at $49/mo  ││   │
│   │  │      Managed at $149/mo and Enterprise ││   │
│   │  │      at $399/mo...                    ││   │
│   │  └─────────────────────────────────────────┘│   │
│   └─────────────────────────────────────────────┘   │
│                                                     │
├─────────────────────────────────────────────────────┤
│  HOW IT WORKS                                       │
│  ┌──────┐  ┌──────┐  ┌──────┐                      │
│  │  1   │  │  2   │  │  3   │                      │
│  │Sign  │  │Upload│  │Paste │                      │
│  │ Up   │  │Docs  │  │ Code │                      │
│  │      │  │      │  │      │                      │
│  └──────┘  └──────┘  └──────┘                      │
├─────────────────────────────────────────────────────┤
│  PRICING                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐          │
│  │   DIY    │  │ Managed  │  │Enterprise│          │
│  │  $49/mo  │  │ $149/mo  │  │ $399/mo  │          │
│  │  [Badge] │  │[POPULAR] │  │          │          │
│  │ ✓1 embed │  │✓5 embeds │  │✓20 embeds│          │
│  │ ✓5k msg  │  │✓20k msgs │  │✓100k msg │          │
│  │✓BYO VecDB│  │✓100MB    │  │✓1GB      │          │
│  │          │  │✓Analytics│  │✓API access│          │
│  │[Start]   │  │[Start]   │  │[Contact] │          │
│  └──────────┘  └──────────┘  └──────────┘          │
├─────────────────────────────────────────────────────┤
│  FOOTER                                             │
│  ChatbotForEveryone © 2026 | Privacy | Terms       │
└─────────────────────────────────────────────────────┘
```

### Dashboard (`/dashboard`)

```
┌──────────────────────────────────────────────────────────────┐
│  CFE Logo          [🔔]  [Avatar ▾]                         │
├─────────────┬────────────────────────────────────────────────┤
│             │                                                │
│  Dashboard  │  Welcome back, Acme Inc                         │
│  Knowledge  │                                                │
│  Widgets    │  [Stats Row]                                   │
│  Analytics  │  ┌────────┐┌────────┐┌────────┐┌────────┐    │
│  Settings   │  │Chats   ││Msgs    ││Avg time││Storage │    │
│             │  │1,284   ││18,430  ││0.9s    ││42MB    │    │
│             │  └────────┘└────────┘└────────┘└────────┘    │
│             │                                                │
│             │  [Recent Conversations]                         │
│             │  ┌──────────────────────────────────────────┐ │
│             │  │ Today, 2:34pm  "How do I upgrade?" → ✓   │ │
│             │  │ Today, 1:12pm  "Cancel subscription?" → ✓│ │
│             │  │ Yesterday      "Pricing for team?" → ✓   │ │
│             │  └──────────────────────────────────────────┘ │
│             │                                                │
│             │  [Your Embed Code]  ←── big call-to-action    │
│             │  ┌──────────────────────────────────────────┐ │
│             │  │ <script src="..." data-token="cfe_xxx"> │ │
│             │  │                              [Copy Code] │ │
│             │  └──────────────────────────────────────────┘ │
└─────────────┴────────────────────────────────────────────────┘
```

### Knowledge Base (`/dashboard/knowledge`)

```
┌──────────────────────────────────────────────────────────────┐
│  ← Back  Knowledge Base         [Upload Document] [+ Add]  │
├─────────────┬────────────────────────────────────────────────┤
│             │                                                │
│  Dashboard  │  Your Documents                   [🔍 Search]   │
│  Knowledge  │  ┌──────────────────────────────────────────┐ │
│  Widgets    │  │ ✓ Pricing FAQ.pdf      2,400 chunks  ✅  │ │
│  Analytics  │  │ ✓ Product Docs.md      890 chunks   ✅  │ │
│  Settings   │  │ ⟳ Support Guide.docx   340 chunks   ⏳  │ │
│             │  │ ✗ Legacy FAQ.txt       Error       ❌   │ │
│             │  └──────────────────────────────────────────┘ │
│             │                                                │
│             │  [Add Text Manually]                           │
│             │  ┌──────────────────────────────────────────┐ │
│             │  │ Title: _______________________           │ │
│             │  │ Content:                                │ │
│             │  │ ________________________________________│ │
│             │  │ ________________________________________│ │
│             │  │                              [Ingest →]  │ │
│             │  └──────────────────────────────────────────┘ │
└─────────────┴────────────────────────────────────────────────┘
```

### Widget Settings (`/dashboard/widgets`)

```
┌──────────────────────────────────────────────────────────────┐
│  Widgets         [+ Create Widget]                           │
├─────────────┬────────────────────────────────────────────────┤
│             │                                                │
│  Dashboard  │  ┌────────────────────────────────────────┐   │
│  Knowledge  │  │ Widget: acme.com                       │   │
│  Widgets  ← │  │ Token: cfe_a1b2c3d4e5f...    [Copy]    │   │
│  Analytics  │  │                                        │   │
│  Settings   │  │ Embed code:                            │   │
│             │  │ <script src="https://..." data-token=  │   │
│             │  │  "cfe_a1b2..."></script>              │   │
│             │  │                              [Copy Code]│   │
│             │  │                                        │   │
│             │  │ Theme color: [■ #2563eb]  Position: ▾ │   │
│             │  │ [Save Changes]                         │   │
│             │  └────────────────────────────────────────┘   │
│             │                                                │
│             │  ┌─ Preview ──────────────────────────────┐   │
│             │  │  💬 Your chatbot is live!             │   │
│             │  └────────────────────────────────────────┘   │
└─────────────┴────────────────────────────────────────────────┘
```

---

## 4. Chat Widget UI

### FAB Button (collapsed)
```
Position: fixed bottom-right (default)
Size: 56×56px
Color: #2563eb
Border-radius: 50%
Shadow: 0 4px 16px rgba(37,99,235,0.35)
Icon: 💬 (SVG chat bubble)
Hover: scale(1.05), deeper shadow
```

### Chat Window (open)
```
Width: 380px (desktop), 100vw - 32px (mobile)
Height: 520px (desktop), 80vh (mobile)
Position: anchored above FAB, 16px gap
Border-radius: 16px 16px 16px 4px (bot) / 16px 16px 4px 16px (user)
Shadow: 0 20px 40px rgba(0,0,0,0.15)

Header:
  Background: #2563eb
  Height: 60px
  Bot name left, minimize button right
  Subtle pattern overlay (optional)

Message bubbles:
  Bot: background #f1f5f9, color #1e293b, border-radius 16px 16px 16px 4px
  User: background #2563eb, color white, border-radius 16px 16px 4px 16px
  Max width: 80%
  Padding: 10px 14px
  Font: 14px, line-height 1.5

Input area:
  Background: white
  Border-top: 1px solid #e2e8f0
  Input: borderless, padding 12px 16px
  Send button: 40×40px, circular, primary blue, right side
  Placeholder: "Ask me anything..."

Typing indicator:
  Three dots animation, gray
  Shown when waiting for response

Source citations:
  Shown below bot message as small chips
  "Source: Pricing FAQ.pdf (0.92 match)"
  Click to expand original chunk
```

---

## 5. User Flows

### Flow A — First-Time Sign Up
```
Landing → "Start Free Trial" → Register form
  ↳ Name, email, password, company
  ↳ Plan selection: DIY / Managed / Enterprise
  ↳ Email verification (auto-sent)
  → Dashboard (empty state)
    → Prompted to create first widget
    → Prompted to add knowledge
    → Copied embed code → live
```

### Flow B — Return User Login
```
Landing → Login → Email + password
  → Dashboard (overview)
    ↳ Quick stats, recent chats, embed code
```

### Flow C — Document Upload (Managed/Enterprise)
```
Dashboard → Knowledge Base → Upload
  ↳ Drag & drop or browse
  ↳ File type validated (PDF, TXT, MD, URL)
  ↳ Upload progress bar
  ↳ Processing: "Chunking & embedding..."
  ↳ Complete: "Ready! 342 chunks added"
  ↳ Error state: "File too large" / "Unsupported format"
```

### Flow D — Widget Customization
```
Dashboard → Widgets → Select widget
  ↳ Edit name, theme color, position
  ↳ Live preview pane
  ↳ Regenerate token (with confirmation modal)
  ↳ Copy updated embed code
```

### Flow E — DIY Vector DB Setup
```
Dashboard → Settings → Vector DB tab
  ↳ Select provider: Pinecone / Weaviate
  ↳ Enter API key + Index name
  ↳ "Test Connection" → success/failure
  ↳ Save → all RAG queries now route to BYO DB
```

---

## 6. Component States

### Button
- **Default:** bg primary, white text
- **Hover:** bg primary-dark, slight lift
- **Active:** bg primary-dark, pressed
- **Disabled:** bg #e2e8f0, text #94a3b8, cursor not-allowed
- **Loading:** spinner replaces text, disabled

### Input Field
- **Default:** border #e2e8f0, bg white
- **Focus:** border #2563eb, ring 2px rgba(37,99,235,0.2)
- **Error:** border #ef4444, helper text below in red
- **Disabled:** bg #f8fafc, text #94a3b8

### Document Card
- **Processing:** yellow left border, spinner icon, "Processing..."
- **Ready:** green left border, check icon, chunk count
- **Error:** red left border, error icon, error message, retry button

### Pricing Card
- **Default:** white bg, border #e2e8f0
- **Hover:** shadow-md, slight lift
- **Popular:** purple border, "Most Popular" badge at top

---

## 7. Responsive Strategy

| Breakpoint | Layout changes |
|---|---|
| ≥1024px (desktop) | Sidebar fixed, content area full |
| 768–1023px (tablet) | Sidebar collapses to icons, content stacks |
| <768px (mobile) | Sidebar hidden (hamburger menu), single column, chat window full-width |

---

*Status: Pending Kaien approval*