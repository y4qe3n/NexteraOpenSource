export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }
  return (
    <div className="border border-danger bg-panel px-4 py-3 text-sm text-danger">
      {message}
    </div>
  );
}
