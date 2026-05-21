import { ButtonHTMLAttributes } from "react";
import clsx from "clsx";

type Variant = "primary" | "ghost" | "outline" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

export function Button({ className, variant = "primary", ...props }: ButtonProps) {
  return (
    <button
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-xl text-sm font-medium transition-all duration-200 disabled:cursor-not-allowed disabled:opacity-40 select-none",
        variant === "primary" && "btn-gradient h-10 px-5 text-white",
        variant === "ghost"   && "h-9 px-3 text-zinc-400 hover:text-white hover:bg-white/[0.06] rounded-lg",
        variant === "outline" && "h-10 px-5 border border-white/10 text-zinc-300 hover:border-white/20 hover:bg-white/[0.04] rounded-xl",
        variant === "danger"  && "h-9 px-3 text-red-400 hover:bg-red-500/10 rounded-lg",
        className
      )}
      {...props}
    />
  );
}
