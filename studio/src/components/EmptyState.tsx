export function EmptyState({
  title,
  detail,
}: {
  title: string;
  detail: string;
}) {
  return (
    <div className="border border-line bg-bench px-5 py-10">
      <p className="text-base font-medium text-platinum">{title}</p>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">{detail}</p>
    </div>
  );
}
