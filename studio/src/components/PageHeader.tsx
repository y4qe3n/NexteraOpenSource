export function PageHeader({
  title,
  detail,
  actions,
}: {
  title: string;
  detail?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-[1.85rem] font-medium tracking-[-0.04em] text-platinum">
          {title}
        </h1>
        {detail ? (
          <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">{detail}</p>
        ) : null}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  );
}
