import { api } from "@/lib/client";
import { LifecycleBadge } from "@/components/LifecycleBadge";
import { HeatBar } from "@/components/HeatBar";
import { CausalChain } from "@/components/CausalChain";
import { TickerMap } from "@/components/TickerMap";
import { FollowButton } from "@/components/FollowButton";
import { relativeTime } from "@core/format";
import { notFound } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function NarrativePage({ params }: { params: { id: string } }) {
  let narrative: Awaited<ReturnType<typeof api.getNarrative>>;
  try {
    narrative = await api.getNarrative(params.id);
  } catch {
    notFound();
  }
  const [items, events] = await Promise.all([
    api.itemsForNarrative(narrative.id, 25).catch(() => []),
    api.eventsForNarrative(narrative.id, 20).catch(() => []),
  ]);

  return (
    <article className="space-y-8">
      <header className="space-y-3">
        <div className="flex items-center gap-2 text-xs">
          <LifecycleBadge stage={narrative.lifecycle_stage} />
          <span className="text-textMuted">· {relativeTime(narrative.last_synthesized_at ?? narrative.updated_at)}</span>
        </div>
        <div className="flex items-start justify-between gap-3">
          <h1 className="text-3xl font-semibold leading-tight">{narrative.title}</h1>
          <FollowButton narrativeId={narrative.id} />
        </div>
        {narrative.one_liner ? (
          <p className="text-base text-textMuted leading-relaxed">{narrative.one_liner}</p>
        ) : null}
        <div className="flex items-center gap-3">
          <span className="text-xs text-textMuted">Heat</span>
          <HeatBar score={narrative.heat_score} />
          <span className="text-xs text-textMuted font-mono">{narrative.heat_score.toFixed(2)}</span>
        </div>
      </header>

      {narrative.causal_chain?.length ? (
        <section>
          <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">Causal Chain</h2>
          <CausalChain steps={narrative.causal_chain} />
        </section>
      ) : null}

      <section>
        <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">Ticker Map</h2>
        <TickerMap map={narrative.ticker_map} />
      </section>

      {narrative.catalysts?.length ? (
        <section>
          <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">Catalysts</h2>
          <ul className="space-y-2">
            {narrative.catalysts.map((c, i) => (
              <li key={i} className="p-3 rounded-md bg-surface border border-border">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-medium">{c.title}</span>
                  {c.date ? <span className="text-xs text-textMuted">{c.date}</span> : null}
                </div>
                {c.description ? <p className="text-sm text-textMuted mt-1">{c.description}</p> : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {narrative.counter_narrative ? (
        <section>
          <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">Counter-narrative</h2>
          <div className="p-3 rounded-md bg-surface border border-border text-sm">{narrative.counter_narrative}</div>
        </section>
      ) : null}

      {items.length ? (
        <section>
          <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">Recent Source Items</h2>
          <ul className="space-y-2">
            {items.map((it) => (
              <li key={it.id} className="p-3 rounded-md bg-surface border border-border">
                <a href={it.url} target="_blank" rel="noreferrer" className="text-sm font-medium hover:text-accent">
                  {it.title}
                </a>
                <div className="text-xs text-textMuted mt-1">
                  {it.source} · {relativeTime(it.published_at ?? it.fetched_at)}
                </div>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {events.length ? (
        <section>
          <h2 className="text-sm uppercase tracking-wider text-textMuted mb-3">State-Change Log</h2>
          <ul className="space-y-1.5">
            {events.map((ev) => (
              <li key={ev.id} className="text-sm text-textMuted">
                <span className="font-mono text-xs text-text mr-2">{ev.event_type}</span>
                {relativeTime(ev.created_at)}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </article>
  );
}
