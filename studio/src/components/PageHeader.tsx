export function PageHeader({
  kicker,
  title,
  detail,
  actions,
}: {
  kicker: string;
  title: string;
  detail?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-4">
      <div>
        <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-electric">
          {kicker}
        </p>
        <h2 className="mt-1 text-2xl font-medium">{title}</h2>
        {detail ? <p className="mt-2 max-w-3xl text-sm text-muted">{detail}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </div>
  );
}
