import type { PropsWithChildren, ReactNode } from "react";
import { cn } from "../../lib/cn";

export function ScrollPanel({
  children,
  className,
  maxHeight = "max-h-72",
  title,
}: PropsWithChildren<{ className?: string; maxHeight?: string; title?: ReactNode }>) {
  return (
    <section className={cn("rounded-2xl border border-line bg-white/75 p-3", className)}>
      {title ? <header className="mb-2 text-sm font-black text-ink">{title}</header> : null}
      <div className={cn("overflow-y-auto pr-1", maxHeight)}>{children}</div>
    </section>
  );
}
