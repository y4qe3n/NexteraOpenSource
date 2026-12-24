import { EmptyState } from "@/components/EmptyState";
import { PageHeader } from "@/components/PageHeader";

export function LaterPage({
  title,
  detail,
}: {
  title: string;
  detail: string;
}) {
  return (
    <div>
      <PageHeader kicker="Not in this runtime" title={title} />
      <EmptyState title={`${title} is not available`} detail={detail} />
    </div>
  );
}
