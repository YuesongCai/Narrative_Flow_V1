"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/client";

export function SearchBar() {
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const query = q.trim();
    if (!query) return;
    setBusy(true);
    setError(null);
    try {
      const n = await api.createNarrative(query);
      router.push(`/narrative/${n.slug}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-2">
      <div className="flex gap-2 p-1 rounded-lg bg-surface border border-border">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Type a theme — e.g. 核电, AI infra, GLP-1 supply chain"
          className="flex-1 px-3 py-2 bg-transparent outline-none placeholder:text-textMuted"
          disabled={busy}
        />
        <button
          type="submit"
          disabled={busy || !q.trim()}
          className="px-4 py-2 rounded-md bg-accent text-bg font-medium disabled:opacity-50"
        >
          {busy ? "Synthesizing…" : "Track"}
        </button>
      </div>
      {error ? <div className="text-xs text-danger">{error}</div> : null}
      <div className="text-xs text-textMuted">
        Natural language input → matched or synthesised narrative tracker.
      </div>
    </form>
  );
}
