import { HTMLAttributes } from "react";
import clsx from "clsx";

interface PanelProps extends HTMLAttributes<HTMLDivElement> {
  glow?: boolean;
}

export function Panel({ className, glow, ...props }: PanelProps) {
  return (
    <div
      className={clsx(
        "glass rounded-2xl",
        glow && "shadow-glow-sm",
        className
      )}
      {...props}
    />
  );
}
