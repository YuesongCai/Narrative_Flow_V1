// Pure formatting helpers. No platform deps.
import type { LifecycleStage } from "./types";

export const stageLabel: Record<LifecycleStage, string> = {
  emerging: "Emerging",
  accelerating: "Accelerating",
  consensus: "Consensus",
  crowded: "Crowded",
  fading: "Fading",
};

export const stageEmoji: Record<LifecycleStage, string> = {
  emerging: "·",
  accelerating: "▲",
  consensus: "■",
  crowded: "●",
  fading: "▽",
};

export function heatBucket(score: number): "low" | "mid" | "high" {
  if (score >= 0.7) return "high";
  if (score >= 0.35) return "mid";
  return "low";
}

export function relativeTime(iso: string | null | undefined): string {
  if (!iso) return "";
  const ms = Date.now() - new Date(iso).getTime();
  if (ms < 60_000) return "just now";
  const m = Math.floor(ms / 60_000);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.floor(h / 24);
  return `${d}d ago`;
}
