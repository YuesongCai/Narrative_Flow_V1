import { api } from "@/lib/client";
import { relativeTime } from "@core/format";

export const dynamic = "force-dynamic";

export default async function FeedPage() {
  const items = await api.feed(80).catch(() => []);
  const sources = Array.from(new Set(items.map((i) => i.source)));

  return (
    <div className="space-y-4">
      <div className="flex items-baseline justify-between">
        <h1 className="text-2xl font-semibold">Public Source Feed</h1>
        <span className="text-xs text-textMuted">{sources.join(" · ")}</span>
      </div>
      <p className="text-sm text-textMuted">
        Raw ingested items from public sources before AI synthesis. This is the bottom of the
        pipeline — the narrative trackers above are built on top.
      </p>
      {items.length ? (
        <ul className="space-y-2">
          {items.map((it) => (
            <li key={it.id} className="p-3 rounded-md bg-surface border border-border">
              <a href={it.url} target="_blank" rel="noreferrer" className="text-sm font-medium hover:text-accent">
                {it.title}
              </a>
              {it.summary ? <p className="text-xs text-textMuted mt-1 line-clamp-2">{it.summary}</p> : null}
              <div className="text-xs text-textMuted mt-1">
                <span className="font-mono">{it.source}</span> · {relativeTime(it.published_at ?? it.fetched_at)}
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <div className="rounded-md p-6 bg-surface border border-border text-sm text-textMuted">
          Feed is empty. Trigger an ingest with{" "}
          <code className="font-mono">curl -X POST $API/feed/ingest</code> or wait for the scheduler.
        </div>
      )}
    </div>
  );
}
