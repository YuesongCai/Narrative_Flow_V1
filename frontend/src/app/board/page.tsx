import { api, DEFAULT_USER_ID } from "@/lib/client";
import { NarrativeCard } from "@/components/NarrativeCard";

export const dynamic = "force-dynamic";

export default async function BoardPage() {
  const followed = await api.userBoard(DEFAULT_USER_ID).catch(() => []);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Your Narrative Board</h1>
      <p className="text-sm text-textMuted">
        Followed narratives only — pulled, not pushed. State-change notifications, not a daily digest.
      </p>
      {followed.length ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {followed.map((n) => (
            <NarrativeCard key={n.id} n={n} />
          ))}
        </div>
      ) : (
        <div className="rounded-md p-6 bg-surface border border-border text-sm text-textMuted">
          You aren&apos;t following any narratives yet. Open one and tap Follow to start tracking.
        </div>
      )}
    </div>
  );
}
