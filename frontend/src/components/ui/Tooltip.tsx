import type { PropsWithChildren, ReactNode } from "react";
import { cn } from "../../lib/cn";

type TooltipProps = PropsWithChildren<{
  content: ReactNode;
  className?: string;
}>;

export function Tooltip({ children, className, content }: TooltipProps) {
  return (
    <span className={cn("group relative inline-flex items-center", className)}>
      {children}
      <span
        className="pointer-events-none absolute bottom-full left-1/2 z-30 mb-2 w-64 -translate-x-1/2 rounded-2xl border border-line bg-stone-950 px-3 py-2 text-xs leading-5 text-white opacity-0 shadow-card transition group-hover:opacity-100 group-focus-within:opacity-100"
        role="tooltip"
      >
        {content}
      </span>
    </span>
  );
}
