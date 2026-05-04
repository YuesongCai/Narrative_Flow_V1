import type { TickerMap as TickerMapT } from "@core/types";

const tiers: { key: keyof TickerMapT; label: string }[] = [
  { key: "main_trade", label: "Main trade" },
  { key: "second_derivative", label: "Second derivative" },
  { key: "etf_proxy", label: "ETF proxy" },
  { key: "hk_mirror", label: "HK mirror" },
];

export function TickerMap({ map }: { map: Partial<TickerMapT> }) {
  const empty = tiers.every((t) => !(map[t.key] && map[t.key]!.length));
  if (empty) {
    return <div className="text-sm text-textMuted">No tickers mapped yet.</div>;
  }
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {tiers.map((t) => {
        const tickers = map[t.key] ?? [];
        return (
          <div key={t.key} className="p-3 rounded-md bg-surfaceAlt border border-border">
            <div className="text-xs text-textMuted mb-2">{t.label}</div>
            {tickers.length ? (
              <div className="flex flex-wrap gap-1.5">
                {tickers.map((tk) => (
                  <span key={tk} className="px-2 py-0.5 rounded-md bg-surface border border-border text-sm font-mono">
                    {tk}
                  </span>
                ))}
              </div>
            ) : (
              <div className="text-xs text-textMuted">—</div>
            )}
          </div>
        );
      })}
    </div>
  );
}
