# Architecture deep-dive

This is the long-form complement to the README. It documents the
boundaries, contracts, and seams that let the V0 implementation grow
into V2/V3 without rewrites.

## 1. Layers

```
┌──────────────────────────────────────────────────────────────┐
│  Presentation                                                │
│   • Next.js (web)         ← today                            │
│   • React Native (app)    ← future, reuses lib/core          │
│   • 微信小程序 (Taro)     ← future, swap HttpAdapter         │
└──────────────────────────────────────────────────────────────┘
                          │  HTTP / JSON
┌──────────────────────────────────────────────────────────────┐
│  API (FastAPI)                                               │
│   • thin: validate, dispatch to services, commit             │
│   • OpenAPI schema is the platform contract                  │
└──────────────────────────────────────────────────────────────┘
                          │
┌──────────────────────────────────────────────────────────────┐
│  Services (pure-ish: take a Session, return models)          │
│   • narratives  • feed  • follows  • pipeline  • lifecycle   │
│   • dedup       • matching                                   │
└──────────────────────────────────────────────────────────────┘
                          │
┌──────────────────────────────────────────────────────────────┐
│  Infrastructure                                              │
│   • sources/    pluggable adapters (RSS, Finnhub, ...)       │
│   • ai/client   single seam to Anthropic                     │
│   • db          SQLAlchemy → SQLite/Postgres                 │
│   • workers/    APScheduler → Celery future                  │
└──────────────────────────────────────────────────────────────┘
```

## 2. Pipeline contract

```python
# Each phase is a pure function of (db, settings).
# Phases compose; each is independently retryable.
run_ingest(db)         -> int      # new RawItems persisted
run_tagging(db)        -> int      # raw items processed
run_resynthesis(db)    -> int      # narratives re-synthesised
run_full_cycle(db)     -> dict     # all three
```

Idempotency is enforced at the DB layer:
- `(source, source_item_id)` unique index on `RawItem`
- `content_hash` index lets us catch republishes
- `(narrative_id, raw_item_id)` unique on `NarrativeItem`

## 3. The AI seam

`backend/app/ai/client.py::AIClient` is the only file that imports the
Anthropic SDK. The pattern:

```python
ai = get_ai_client()
result = ai.complete_json(
    system=SYSTEM_SYNTHESIZER,
    user=build_synthesis_user_prompt(query, items),
    tier="synthesis",          # or "tagging" / "premium"
    max_tokens=2200,
)
```

To swap providers entirely: re-implement `AIClient.complete_json` with
a different SDK. No call site changes.

## 4. Source adapter contract

```python
class Source(abc.ABC):
    name: str
    requires_key: bool = False
    enabled: bool = True
    @abc.abstractmethod
    def fetch(self) -> Iterable[FetchedItem]: ...
```

`FetchedItem` is a dataclass (`source`, `source_item_id`, `title`,
`url`, `summary`, `body`, `author`, `published_at`, `language`, `extra`).

To add Twitter / Xingqiu / XHS later, write the adapter, append it in
`sources/registry.py::build_default_registry()`. No other file changes.

## 5. Lifecycle stage transitions

`services/lifecycle.py` is intentionally simple V0 logic. The function
signature is:

```python
synthesise_narrative_lifecycle(narrative, items) -> (stage, heat, change_type or None)
```

Replace the body with a learned model when we have engagement data —
callers (only `services/narratives.py::_synthesize`) don't need to know.

## 6. Notification model

We **explicitly do not** push every news item. Instead, we log a
`NarrativeEvent` row when:

- lifecycle stage changes
- heat score moves ≥0.25
- a new catalyst is identified
- main-trade ticker rotates

A future `notification-dispatcher` worker tails this table and fans
out to Telegram / WeChat OA / push. The data shape is already there.

## 7. Frontend portability

The cross-platform pivot point is `frontend/src/lib/core/`. It is
**pure TypeScript** with no React, no Next.js, no DOM.

For 微信小程序 (Taro/uni-app):

```ts
class WxRequestHttpAdapter implements HttpAdapter {
  request<T>(req: HttpRequest): Promise<T> {
    return new Promise((resolve, reject) => {
      wx.request({
        url: buildUrl(this.baseUrl, req.path, req.query),
        method: req.method ?? "GET",
        data: req.body,
        success: (res) => resolve(res.data as T),
        fail: reject,
      });
    });
  }
}

const api = new NarrativeFlowClient(new WxRequestHttpAdapter(BASE));
```

Same `NarrativeFlowClient`, same domain types, same design tokens.
