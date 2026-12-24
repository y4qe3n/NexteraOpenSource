import { Badge } from "@/components/ui/badge";

const VARIANT: Record<string, "default" | "muted" | "ok" | "warn" | "danger" | "electric"> = {
  draft: "muted",
  queued: "default",
  running: "electric",
  awaiting_approval: "warn",
  verifying: "warn",
  completed: "ok",
  failed: "danger",
  cancelled: "muted",
  pending: "warn",
  approved: "ok",
  rejected: "danger",
  mismatched: "danger",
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
  const variant = VARIANT[value] ?? "default";
  const pip = PIP[value] ?? "bg-platinum";
  return (
    <Badge variant={variant}>
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${pip}`} aria-hidden="true" />
      {value.replaceAll("_", " ")}
    </Badge>
  );
}
