const TONE: Record<string, string> = {
  draft: "text-muted",
  queued: "text-platinum",
  running: "text-electric",
  awaiting_approval: "text-warn",
  verifying: "text-warn",
  completed: "text-ok",
  failed: "text-danger",
  cancelled: "text-muted",
  pending: "text-warn",
  approved: "text-ok",
  rejected: "text-danger",
  mismatched: "text-danger",
};

const PIP: Record<string, string> = {
  draft: "bg-muted",
  queued: "bg-platinum",
  running: "bg-electric",
  awaiting_approval: "bg-warn",
  verifying: "bg-warn",
  completed: "bg-ok",
  failed: "bg-danger",
  cancelled: "bg-muted",
  pending: "bg-warn",
  approved: "bg-ok",
  rejected: "bg-danger",
  mismatched: "bg-danger",
};

export function StatusBadge({ value }: { value: string }) {
  const tone = TONE[value] ?? "text-platinum";
  const pip = PIP[value] ?? "bg-platinum";
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border border-white/70 bg-white/55 px-2.5 py-1 text-sm shadow-[inset_0_1px_0_rgba(255,255,255,0.9)] ${tone}`}
    >
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${pip}`} aria-hidden="true" />
      {value.replaceAll("_", " ")}
    </span>
  );
}
