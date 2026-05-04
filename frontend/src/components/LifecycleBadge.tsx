import type { LifecycleStage } from "@core/types";
import { stageEmoji, stageLabel } from "@core/format";
import { tokens } from "@core/design-tokens";

export function LifecycleBadge({ stage }: { stage: LifecycleStage }) {
  const color = tokens.colors.stage[stage];
  return (
    <span
      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs"
      style={{ background: `${color}22`, color }}
    >
      <span>{stageEmoji[stage]}</span>
      <span>{stageLabel[stage]}</span>
    </span>
  );
}
