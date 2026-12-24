export function Button({
  children,
  onClick,
  disabled,
  tone = "default",
  type = "button",
}: {
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  tone?: "default" | "primary" | "danger";
  type?: "button" | "submit";
}) {
  const styles = {
    default:
      "border-line bg-midnight text-platinum hover:border-platinum hover:bg-bench",
    primary:
      "border-electric bg-electric text-obsidian hover:bg-[#4b90ff] hover:border-[#4b90ff]",
    danger:
      "border-danger bg-transparent text-danger hover:bg-danger hover:text-obsidian",
  }[tone];
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`min-h-11 cursor-pointer border px-3.5 py-2 text-sm font-medium transition-[transform,background-color,border-color,color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] active:scale-[0.97] ${styles}`}
    >
      {children}
    </button>
  );
}
