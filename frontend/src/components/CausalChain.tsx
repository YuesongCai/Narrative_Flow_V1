export function CausalChain({ steps }: { steps: string[] }) {
  if (!steps?.length) return null;
  return (
    <ol className="space-y-2">
      {steps.map((s, i) => (
        <li key={i} className="flex gap-3 items-start">
          <span className="flex-none w-6 h-6 rounded-full bg-surfaceAlt border border-border text-xs flex items-center justify-center text-textMuted">
            {i + 1}
          </span>
          <span className="text-sm leading-relaxed">{s}</span>
        </li>
      ))}
    </ol>
  );
}
