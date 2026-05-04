# NarrativeFlow

Narrative-driven investment intelligence — V0/V1 reference implementation.

NarrativeFlow turns scattered public market information into **structured,
self-updating narrative trackers**: thesis, causal chain, ticker map,
lifecycle stage, catalysts, exit signals. The user types `核电` /
`AI infra` / `GLP-1 supply chain` and gets back a persistent, continuously
synthesised intelligence object — not a search result.

This repo implements the core pipeline + a web UI so the founder can run
the V0 personal-tool phase end-to-end (PRD §9.1) and grow it into V2/V3
without rewrites.

```
   public sources  ──►  ingest  ──►  dedup  ──►  tag  ──►  synthesise (AI)
                                                              │
                                                              ▼
                                                   narrative trackers
                                                   + lifecycle events
                                                   + state-change feed
```

---

## Table of Contents

1. [Quick start](#quick-start)
2. [The single AI-key swap point](#the-single-ai-key-swap-point)
3. [Architecture](#architecture)
4. [Public info-feed integration](#public-info-feed-integration)
5. [Backend layout](#backend-layout)
6. [API surface](#api-surface)
7. [Frontend & cross-platform plan](#frontend--cross-platform-plan-web--app--微信小程序)
8. [Scaling path](#scaling-path)
9. [Roadmap mapping (PRD)](#roadmap-mapping-prd)

---

## Quick start

Requires Python 3.11+ and Node 20+.

```bash
# 1. environment
cp .env.example .env
# (Optional now, required for real AI synthesis) — edit .env and set:
#   ANTHROPIC_API_KEY=sk-ant-...

# 2. backend
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000

# 3. frontend (new shell)
cd frontend
cp .env.example .env.local
npm install
npm run dev   # http://localhost:3000
```

The backend boots without an API key — it falls back to a deterministic
stub so you can drive the full UI/pipeline before wiring credentials.
Set `ANTHROPIC_API_KEY` in `.env` for real synthesis.

### Drive the pipeline manually

```bash
# pull all configured public sources once
curl -X POST http://localhost:8000/feed/ingest

# ingest → tag → resynth in one shot
curl -X POST http://localhost:8000/feed/cycle

# create a narrative from a natural-language theme
curl -X POST http://localhost:8000/narratives \
  -H 'Content-Type: application/json' \
  -d '{"query":"AI infrastructure capex"}'
```

Or run via Docker Compose:

```bash
docker compose up --build
# api  → http://localhost:8000
# web  → http://localhost:3000
```

---

## The single AI-key swap point

> "所有需要 AI API 的地方要一键可以 replace 替换 API key"

There is **exactly one** place to set/swap the key:

```
.env  →  ANTHROPIC_API_KEY=sk-ant-...
```

Every AI call in the backend goes through `backend/app/ai/client.py::AIClient`.
That class:

- reads `ANTHROPIC_API_KEY` from settings (`backend/app/config.py`),
- exposes three model tiers (`tagging` / `synthesis` / `premium`) so the
  pipeline picks a cost-appropriate model without hard-coded strings,
- handles retry, JSON-parsing, and an offline stub fallback,
- is the single seam to swap providers (point it at OpenAI/Gemini/etc. by
  re-implementing the same `complete_json` interface).

The three model IDs are also env-configurable:

```
NF_MODEL_SYNTHESIS=claude-sonnet-4-6
NF_MODEL_TAGGING=claude-haiku-4-5-20251001
NF_MODEL_PREMIUM=claude-opus-4-7
```

So either `replace the key` or `replace the model name` — both are
zero-code edits.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                          NarrativeFlow                             │
│                                                                    │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────────┐    │
│  │  sources/    │──►│  pipeline/   │──►│ services/narratives  │    │
│  │  RSS, Finn-  │   │  ingest →    │   │  find_or_create,     │    │
│  │  hub, etc.   │   │  dedup →     │   │  resynthesize        │    │
│  │  pluggable   │   │  tag →       │   │  + lifecycle scoring │    │
│  └──────────────┘   │  synthesise  │   └──────────┬───────────┘    │
│                     └──────┬───────┘              │                │
│                            ▼                      ▼                │
│                     ┌────────────┐        ┌────────────────┐       │
│                     │  ai/client │        │ models.py / db │       │
│                     │  (1 key)   │        │ Postgres-ready │       │
│                     └────────────┘        └────────────────┘       │
│                                                  ▲                 │
│  ┌──────────────────────────────────────────────┘                  │
│  │ FastAPI routes + APScheduler workers                            │
│  └──────────────────────────────────────────────────────┐          │
│                                                         ▼          │
│                                            ┌────────────────────┐  │
│                                            │  Next.js web app   │  │
│                                            │  + lib/core (TS)   │  │
│                                            │  pure, portable    │  │
│                                            └─────────┬──────────┘  │
└──────────────────────────────────────────────────────┼─────────────┘
                                                       │
                                       reusable for ──┴──► RN app + 微信小程序
```

**Key design choices**

| Concern | Choice | Why |
|---|---|---|
| AI provider | Anthropic SDK behind `AIClient` facade | One env var swap; future provider swap = one class |
| DB | SQLAlchemy + SQLite (dev) / Postgres-ready URL | Zero-friction local; one env-var to point at prod Postgres |
| Source ingestion | Pluggable `Source` adapters in `backend/app/sources/` | Adding Xingqiu / Twitter / XHS = subclass + register |
| Narrative match | Token-overlap V0; embedding seam pre-built | Fast, no API, drop-in upgrade to embeddings later |
| Lifecycle | Heuristic in `services/lifecycle.py` | Easy to swap for a learned classifier when data exists |
| Background work | APScheduler in-process | Trivial to migrate to Celery/k8s CronJob — pipeline funcs are pure |
| Notifications | `NarrativeEvent` table + `detect_state_change` | State-driven, not news-driven (PRD §6) |
| Cross-platform | `frontend/src/lib/core/*` is pure TS | Same code ships to Web / RN / 微信小程序 (Taro) |

---

## Public info-feed integration

> "最基本的一个 public info feed api 接入进去，能跑起来"

The bootstrap source is **Yahoo Finance public RSS** + **Hacker News
front page RSS** — both zero-key, no signup, no rate-limit complications:

```python
# backend/app/sources/rss.py
yahoo_finance_source()  # https://finance.yahoo.com/news/rssindex
hacker_news_source()    # https://hnrss.org/frontpage
```

A second, optional source — **Finnhub** (free tier, single env var
`FINNHUB_API_KEY`) — is registered automatically if a key is present.

Adding a new source = one file:

```python
# backend/app/sources/twitter.py
class TwitterSource(Source):
    name = "twitter"
    def fetch(self) -> Iterable[FetchedItem]:
        ...

# backend/app/sources/registry.py
def build_default_registry():
    sources.append(TwitterSource(...))
```

Everything downstream (dedup, tagging, synthesis, narrative attachment)
works for any new source automatically.

---

## Backend layout

```
backend/
├── app/
│   ├── main.py            FastAPI app + lifespan + scheduler
│   ├── config.py          Settings (env-driven, single source of truth)
│   ├── db.py              SQLAlchemy engine/session — DB-agnostic URL
│   ├── models.py          RawItem · Narrative · NarrativeItem
│   │                       · NarrativeEvent · Follow
│   ├── schemas.py         Pydantic schemas (mirrors PRD §4.2)
│   ├── ai/
│   │   ├── client.py      🔑 single API-key seam (AIClient)
│   │   └── prompts.py     Synthesizer + tagger prompts (the moat)
│   ├── sources/
│   │   ├── base.py        Source ABC + FetchedItem dataclass
│   │   ├── rss.py         Yahoo Finance + Hacker News (no key)
│   │   ├── finnhub.py     Optional: Finnhub general news (free tier)
│   │   └── registry.py    Active sources list — extend here
│   ├── services/
│   │   ├── dedup.py
│   │   ├── matching.py    Token-overlap candidate matching
│   │   ├── lifecycle.py   Heat score + stage + state-change detect
│   │   ├── narratives.py  find_or_create + synthesize + resynthesize
│   │   ├── feed.py        Read-side queries
│   │   ├── follows.py
│   │   └── pipeline.py    run_ingest / run_tagging / run_resynthesis
│   ├── api/
│   │   ├── health.py
│   │   ├── feed.py        GET /feed, POST /feed/ingest, POST /feed/cycle
│   │   ├── narratives.py  CRUD + search + resynth + follow
│   │   └── users.py       /users/{id}/board
│   └── workers/scheduler.py
├── scripts/run_pipeline.py  one-shot CLI
└── Dockerfile
```

---

## API surface

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Status + AI configured? + active sources |
| GET | `/feed` | Raw ingested items (latest first) |
| POST | `/feed/ingest` | Pull all sources now |
| POST | `/feed/cycle` | Full pipeline (ingest → tag → resynth) |
| GET | `/narratives` | List trackers (filter by stage / source_type) |
| POST | `/narratives` | NL query → match-or-synthesise (PRD §4.3) |
| GET | `/narratives/search?q=...` | Substring search |
| GET | `/narratives/{id\|slug}` | Full tracker |
| GET | `/narratives/{id}/items` | Source items linked to this narrative |
| GET | `/narratives/{id}/events` | State-change log (drives notifications) |
| POST | `/narratives/{id}/resynthesize` | Re-run AI synthesis |
| POST | `/narratives/{id}/follow` | Follow (V0 user_id is a string stub) |
| DELETE | `/narratives/{id}/follow?user_id=...` | Unfollow |
| GET | `/users/{user_id}/board` | Followed narratives |

OpenAPI docs live at `http://localhost:8000/docs`.

---

## Frontend & cross-platform plan (Web → App → 微信小程序)

The product is C-end and must port. The frontend is structured so the
**business layer is pure TypeScript** and reusable. Only the View layer
gets re-implemented per platform.

```
frontend/src/
├── lib/core/                 ◄── PORTABLE. zero React, zero Next.js
│   ├── types.ts              Domain types
│   ├── http.ts               HttpAdapter interface + FetchHttpAdapter
│   ├── api.ts                NarrativeFlowClient — all calls go here
│   ├── format.ts             stage labels, relative time, heat bucket
│   └── design-tokens.ts      Colors / radius / font — single source
│
├── lib/client.ts             Web binding: FetchHttpAdapter + env base URL
│
├── components/               Web (React) presentational components
│   ├── NarrativeCard.tsx
│   ├── SearchBar.tsx
│   ├── LifecycleBadge.tsx
│   ├── HeatBar.tsx
│   ├── TickerMap.tsx
│   ├── CausalChain.tsx
│   └── FollowButton.tsx
│
└── app/                      Next.js routes
    ├── page.tsx              Home — Discover (Editor / Trending / Community / Yours)
    ├── narrative/[id]/page.tsx   Narrative tracker page
    ├── board/page.tsx        My Board
    └── feed/page.tsx         Raw public feed
```

**How this ports:**

- **React Native (iOS/Android app)** — `lib/core/*` is imported as-is.
  The `FetchHttpAdapter` works on RN. Re-implement components using
  React Native primitives; `design-tokens.ts` feeds `StyleSheet`.
- **微信小程序** — implement `WxRequestHttpAdapter implements HttpAdapter`
  that calls `wx.request`, then use `NarrativeFlowClient` unchanged.
  Use **Taro** or **uni-app** so the components can be reused with
  minor adaptations. Design tokens become `app.wxss` variables.
- **PWA** — already there. Next.js + `cache: "no-store"` for fresh data.

This means: business logic, types, API contracts, and design tokens are
authored **once**. Only the rendering primitives change per platform.

### UI architecture (scalable for C-end)

| Surface | Goal | Component |
|---|---|---|
| **Discover** (Home) | Mix of 4 narrative origin channels (PRD §4.4) | `app/page.tsx` |
| **Search bar** | NL input → tracker (zero-friction, §4.3) | `SearchBar.tsx` |
| **Narrative card** | Atomic preview unit, identical across surfaces | `NarrativeCard.tsx` |
| **Tracker page** | The product. Thesis · chain · tickers · catalysts · counter | `narrative/[id]/page.tsx` |
| **My Board** | Personal followed-narratives surface | `board/page.tsx` |
| **Public feed** | Transparency — "this is the raw input" | `feed/page.tsx` |

The home groups narratives by `source_type`, so the four channels
(Editor / Trending / Community / Your Tracked) are first-class without
having a separate route per channel — it's the same primitive.

---

## Scaling path

| When | Move | Why |
|---|---|---|
| 50→500 users | SQLite → managed Postgres (`DATABASE_URL=postgres://...`) | Concurrent writers, durability |
| Source latency matters | APScheduler → Celery + Redis OR k8s CronJobs | Independent worker scaling, per-source retries |
| Cost ceiling | Embedding-based candidate matching to reduce AI tagger calls | Replace `services/matching.py` impl, signature unchanged |
| Real users + auth | Drop in JWT or WeChat OpenID at `api/users.py` | `user_id` is already passed through the stack |
| Notifications | Event consumer reads `narrative_events` → fan out to Telegram/WeChat OA | Already state-driven (PRD §6) |
| Multi-region | Separate ingest workers per region; shared Postgres | Pipeline is stateless except for DB |

The synthesis pipeline is **pure functions of (db, settings)** — no
hidden global state — so horizontally sharding by narrative is trivial
when the time comes.

---

## Roadmap mapping (PRD)

| PRD section | Implementation |
|---|---|
| §4.2 Narrative data model | `backend/app/models.py::Narrative` + `schemas.py::NarrativeRead` |
| §4.3 NL → tracker | `services/narratives.py::find_or_create` + `POST /narratives` |
| §4.4 Four origin channels | `Narrative.source_type` enum + grouped Home page |
| §5.2 Four-stage pipeline | `services/pipeline.py::run_full_cycle` |
| §6 State-change notifications | `NarrativeEvent` + `services/lifecycle.detect_state_change` |
| §10.1 V1 stack | FastAPI + SQLAlchemy + Anthropic + Next.js |
| §10.2 AI pipeline | `ai/client.py` + `ai/prompts.py` + structured JSON outputs |

### Not yet implemented (intentionally — V2+)

- Auth (WeChat OpenID / JWT) — placeholder string user_id today
- Embedding-based narrative matching (matcher signature is ready)
- Push delivery channel (events are logged; consumer isn't wired)
- Xingqiu / Twitter / XHS / WeChat group adapters (framework is ready)
- Pro-tier paywall

---

## License

Internal / concept-stage. No license declared yet.
