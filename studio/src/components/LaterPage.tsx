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
      <PageHeader
        title={title}
        detail="This area is listed so the console stays honest about what the runtime can do."
      />
      <EmptyState title={`${title} is not available`} detail={detail} />
    </div>
  );
}
