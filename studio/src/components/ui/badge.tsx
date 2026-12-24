import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-2 rounded-full border border-white/70 bg-white/55 px-2.5 py-1 text-sm shadow-[inset_0_1px_0_rgba(255,255,255,0.9)]",
  {
    variants: {
      variant: {
        default: "text-platinum",
        muted: "text-muted",
        ok: "text-ok",
        warn: "text-warn",
        danger: "text-danger",
        electric: "text-electric",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

function Badge({
  className,
  variant,
  ...props
}: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return (
    <span
      data-slot="badge"
      className={cn(badgeVariants({ variant }), className)}
      {...props}
    />
  );
}

export { Badge, badgeVariants };
