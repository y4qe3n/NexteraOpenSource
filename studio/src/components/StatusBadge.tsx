const TONE: Record<string, string> = {
  draft: "border-line text-muted",
  queued: "border-line text-platinum",
  running: "border-electric text-electric",
  awaiting_approval: "border-warn text-warn",
  verifying: "border-warn text-warn",
  completed: "border-ok text-ok",
  failed: "border-danger text-danger",
  cancelled: "border-line text-muted",
  pending: "border-warn text-warn",
  approved: "border-ok text-ok",
  rejected: "border-danger text-danger",
  mismatched: "border-danger text-danger",
};

export function StatusBadge({ value }: { value: string }) {
  const tone = TONE[value] ?? "border-line text-platinum";
  return (
    <span
      className={`inline-flex items-center border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${tone}`}
    >
      {value.replaceAll("_", " ")}
    </span>
  );
}
