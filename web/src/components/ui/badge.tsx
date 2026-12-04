import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2 py-1 text-[10px] font-bold leading-none",
  {
    variants: {
      variant: {
        default: "border-[#d9e5ff] bg-[#eff4ff] text-[#2258be]",
        secondary: "border-slate-200 bg-slate-100 text-slate-600",
        success: "border-[#d6eee2] bg-[#eef8f3] text-[#176b50]",
        warning: "border-[#f4e4c8] bg-[#fff7e9] text-[#905b13]",
        destructive: "border-[#f5d7db] bg-[#fff0f1] text-[#a52b39]"
      }
    },
    defaultVariants: { variant: "default" }
  }
);

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
