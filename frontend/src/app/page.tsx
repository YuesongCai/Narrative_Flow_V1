import { api } from "@/lib/client";
import { NarrativeCard } from "@/components/NarrativeCard";
import { SearchBar } from "@/components/SearchBar";

export const dynamic = "force-dynamic";

export default async function Home() {
  let narratives: Awaited<ReturnType<typeof api.listNarratives>> = [];
  let health: Awaited<ReturnType<typeof api.health>> | null = null;
  let error: string | null = null;
  try {
    [narratives, health] = await Promise.all([api.listNarratives({ limit: 30 }), api.health()]);
  } catch (e) {
    error = e instanceof Error ? e.message : String(e);
  }

  const groups = {
    "Editor Picks": narratives.filter((n) => n.source_type === "editor_pick"),
    "Trending (Market-Derived)": narratives.filter((n) => n.source_type === "market_derived"),
    "Community Hot": narratives.filter((n) => n.source_type === "community_surfaced"),
    "Your Tracked": narratives.filter((n) => n.source_type === "user_created"),
  } as const;

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h1 className="text-2xl font-semibold">What narrative are you tracking?</h1>
        <p className="text-sm text-textMuted">
          Type a theme and NarrativeFlow synthesises a structured tracker — thesis, causal chain,
          ticker map, lifecycle stage, and exit signals. Updated continuously from public sources.
        </p>
        <SearchBar />
        {health ? (
          <div className="text-xs text-textMuted">
            Sources: {health.sources.map((s) => s.name).join(", ")} ·{" "}
            AI: {health.ai_configured ? "configured" : <span className="text-warn">offline (set ANTHROPIC_API_KEY)</span>}
          </div>
        ) : null}
      </section>

      {error ? (
        <div className="rounded-md p-4 bg-surface border border-danger text-sm text-danger">
          Backend unreachable: {error}
        </div>
      ) : null}

      {Object.entries(groups).map(([label, list]) =>
        list.length ? (
          <section key={label}>
            <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">{label}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {list.map((n) => (
                <NarrativeCard key={n.id} n={n} />
              ))}
            </div>
          </section>
        ) : null
      )}

      {!narratives.length && !error ? (
        <div className="rounded-md p-6 bg-surface border border-border text-sm text-textMuted">
          No narratives yet. Type a theme above to create your first tracker.
        </div>
      ) : null}
    </div>
  );
}
