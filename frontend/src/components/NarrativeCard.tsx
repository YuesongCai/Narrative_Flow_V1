import Link from "next/link";
import type { NarrativeSummary } from "@core/types";
import { LifecycleBadge } from "./LifecycleBadge";
import { HeatBar } from "./HeatBar";
import { relativeTime } from "@core/format";

const sourceLabel: Record<string, string> = {
  user_created: "You",
  editor_pick: "Editor",
  market_derived: "Trending",
  community_surfaced: "Community",
};

export function NarrativeCard({ n }: { n: NarrativeSummary }) {
  return (
    <Link
      href={`/narrative/${n.slug}`}
      className="block p-4 rounded-md bg-surface hover:bg-surfaceAlt border border-border transition-colors"
    >
      <div className="flex items-center justify-between gap-3 mb-1">
        <div className="flex items-center gap-2 text-xs text-textMuted">
          <LifecycleBadge stage={n.lifecycle_stage} />
          <span>· {sourceLabel[n.source_type] ?? n.source_type}</span>
          <span>· {relativeTime(n.updated_at)}</span>
        </div>
        <HeatBar score={n.heat_score} />
      </div>
      <h3 className="text-base font-medium leading-tight">{n.title}</h3>
      {n.one_liner ? <p className="text-sm text-textMuted mt-1 line-clamp-2">{n.one_liner}</p> : null}
      {n.follower_count > 0 ? (
        <div className="text-xs text-textMuted mt-2">{n.follower_count} following</div>
      ) : null}
    </Link>
  );
}
