// Pure-TS domain types. NO React, NO Next.js, NO platform deps.
// This file is intentionally portable to React Native + Taro/uni-app.

export type LifecycleStage =
  | "emerging"
  | "accelerating"
  | "consensus"
  | "crowded"
  | "fading";

export type SourceType =
  | "user_created"
  | "editor_pick"
  | "market_derived"
  | "community_surfaced";

export interface TickerMap {
  main_trade: string[];
  second_derivative: string[];
  etf_proxy: string[];
  hk_mirror: string[];
}

export interface Catalyst {
  title: string;
  date: string | null;
  description: string;
}

export interface Citation {
  title: string;
  url: string;
  source: string;
  excerpt?: string;
  timestamp?: string | null;
}

export interface SourcesDigest {
  bucket: string;
  summary: string;
  item_count: number;
}

export interface Narrative {
  id: string;
  slug: string;
  source_type: SourceType;
  title: string;
  one_liner: string;
  causal_chain: string[];
  lifecycle_stage: LifecycleStage;
  heat_score: number;
  ticker_map: Partial<TickerMap>;
  catalysts: Catalyst[];
  key_evidence: Citation[];
  counter_narrative: string;
  related_narratives: string[];
  sources_digest: SourcesDigest[];
  keywords: string[];
  follower_count: number;
  last_synthesized_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface NarrativeSummary {
  id: string;
  slug: string;
  title: string;
  one_liner: string;
  lifecycle_stage: LifecycleStage;
  heat_score: number;
  source_type: SourceType;
  follower_count: number;
  updated_at: string;
}

export interface FeedItem {
  id: string;
  source: string;
  title: string;
  url: string;
  summary: string | null;
  published_at: string | null;
  fetched_at: string;
}

export interface NarrativeEvent {
  id: number;
  narrative_id: string;
  event_type: string;
  payload: Record<string, unknown>;
  created_at: string;
}
