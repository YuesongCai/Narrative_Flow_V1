// Pure-TS API client. Depends only on the HttpAdapter interface, so it
// works identically in browser, React Native, and 微信小程序 once each
// platform supplies its own adapter.

import type { HttpAdapter } from "./http";
import type {
  FeedItem,
  Narrative,
  NarrativeEvent,
  NarrativeSummary,
} from "./types";

export class NarrativeFlowClient {
  constructor(private http: HttpAdapter) {}

  health() {
    return this.http.request<{ status: string; ai_configured: boolean; sources: { name: string; enabled: boolean }[] }>({
      path: "/health",
    });
  }

  listNarratives(params?: { limit?: number; sourceType?: string; stage?: string }) {
    return this.http.request<NarrativeSummary[]>({
      path: "/narratives",
      query: { limit: params?.limit, source_type: params?.sourceType, stage: params?.stage },
    });
  }

  searchNarratives(q: string, limit = 20) {
    return this.http.request<NarrativeSummary[]>({
      path: "/narratives/search",
      query: { q, limit },
    });
  }

  getNarrative(idOrSlug: string) {
    return this.http.request<Narrative>({ path: `/narratives/${encodeURIComponent(idOrSlug)}` });
  }

  createNarrative(query: string, userId?: string) {
    return this.http.request<Narrative>({
      method: "POST",
      path: "/narratives",
      body: { query, user_id: userId ?? null },
    });
  }

  resynthesizeNarrative(id: string) {
    return this.http.request<Narrative>({
      method: "POST",
      path: `/narratives/${encodeURIComponent(id)}/resynthesize`,
    });
  }

  follow(narrativeId: string, userId: string) {
    return this.http.request<{ ok: boolean }>({
      method: "POST",
      path: `/narratives/${encodeURIComponent(narrativeId)}/follow`,
      body: { user_id: userId, narrative_id: narrativeId },
    });
  }

  unfollow(narrativeId: string, userId: string) {
    return this.http.request<{ ok: boolean }>({
      method: "DELETE",
      path: `/narratives/${encodeURIComponent(narrativeId)}/follow`,
      query: { user_id: userId },
    });
  }

  itemsForNarrative(id: string, limit = 50) {
    return this.http.request<FeedItem[]>({
      path: `/narratives/${encodeURIComponent(id)}/items`,
      query: { limit },
    });
  }

  eventsForNarrative(id: string, limit = 50) {
    return this.http.request<NarrativeEvent[]>({
      path: `/narratives/${encodeURIComponent(id)}/events`,
      query: { limit },
    });
  }

  feed(limit = 50, source?: string) {
    return this.http.request<FeedItem[]>({ path: "/feed", query: { limit, source } });
  }

  triggerIngest() {
    return this.http.request<{ new_items: number }>({ method: "POST", path: "/feed/ingest" });
  }

  triggerCycle() {
    return this.http.request<{ new_items: number; tagged: number; resynced: number }>({
      method: "POST",
      path: "/feed/cycle",
    });
  }

  userBoard(userId: string) {
    return this.http.request<NarrativeSummary[]>({ path: `/users/${encodeURIComponent(userId)}/board` });
  }
}
