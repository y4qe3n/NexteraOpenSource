import { Button as ShadcnButton } from "@/components/ui/button";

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
  return (
    <ShadcnButton type={type} onClick={onClick} disabled={disabled} variant={tone}>
      {children}
    </ShadcnButton>
  );
}
