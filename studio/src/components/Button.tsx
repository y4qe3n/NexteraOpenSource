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
      "border-white/80 bg-white/55 text-platinum shadow-[inset_0_1px_0_rgba(255,255,255,0.95)] hover:bg-white/80",
    primary:
      "border-[#3d97ff] bg-[#0a7aff] text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.35),0_8px_18px_rgba(10,122,255,0.28)] hover:bg-[#2b8cff]",
    danger:
      "border-[#f0b4af] bg-white/50 text-danger hover:bg-[#d1433a] hover:text-white",
  }[tone];
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`min-h-11 cursor-pointer rounded-full border px-4 py-2 text-sm font-medium backdrop-blur-md transition-[transform,background-color,border-color,color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] active:scale-[0.97] ${styles}`}
    >
      {children}
    </button>
  );
}
