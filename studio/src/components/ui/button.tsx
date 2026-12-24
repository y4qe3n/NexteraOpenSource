import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-full border px-4 py-2 text-sm font-medium backdrop-blur-md transition-[transform,background-color,border-color,color] duration-150 ease-[cubic-bezier(0.23,1,0.32,1)] active:scale-[0.97] disabled:pointer-events-none disabled:opacity-45",
  {
    variants: {
      variant: {
        default:
          "border-white/80 bg-white/55 text-platinum shadow-[inset_0_1px_0_rgba(255,255,255,0.95)] hover:bg-white/80",
        primary:
          "border-[#3d97ff] bg-[#0a7aff] text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.35),0_8px_18px_rgba(10,122,255,0.28)] hover:bg-[#2b8cff]",
        danger:
          "border-[#f0b4af] bg-white/50 text-danger hover:bg-[#d1433a] hover:text-white",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

function Button({
  className,
  variant,
  asChild = false,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & {
    asChild?: boolean;
  }) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      data-slot="button"
      className={cn(buttonVariants({ variant, className }))}
      {...props}
    />
  );
}

export { Button, buttonVariants };
