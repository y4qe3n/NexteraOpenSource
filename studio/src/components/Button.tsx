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
    default: "border-line text-platinum hover:border-platinum",
    primary: "border-electric bg-electric text-obsidian hover:bg-[#4b90ff]",
    danger: "border-danger text-danger hover:bg-danger hover:text-obsidian",
  }[tone];
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`border px-3 py-1.5 text-sm ${styles}`}
    >
      {children}
    </button>
  );
}
