export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }
  return (
    <div
      role="alert"
      aria-live="polite"
      className="border border-danger bg-bench px-4 py-3 text-sm text-danger"
    >
      {message}
    </div>
  );
}
