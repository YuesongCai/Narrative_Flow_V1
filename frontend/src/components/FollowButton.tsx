"use client";

import { useState } from "react";
import { api, DEFAULT_USER_ID } from "@/lib/client";

export function FollowButton({ narrativeId, initial = false }: { narrativeId: string; initial?: boolean }) {
  const [following, setFollowing] = useState(initial);
  const [busy, setBusy] = useState(false);

  async function toggle() {
    setBusy(true);
    try {
      if (following) {
        await api.unfollow(narrativeId, DEFAULT_USER_ID);
        setFollowing(false);
      } else {
        await api.follow(narrativeId, DEFAULT_USER_ID);
        setFollowing(true);
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      onClick={toggle}
      disabled={busy}
      className={`px-3 py-1.5 rounded-md text-sm border ${
        following
          ? "bg-surfaceAlt border-border text-textMuted"
          : "bg-accent border-accent text-bg font-medium"
      } disabled:opacity-50`}
    >
      {following ? "Following" : "Follow"}
    </button>
  );
}
