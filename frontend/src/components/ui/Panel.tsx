import type { PropsWithChildren, ReactNode } from "react";
import { cn } from "../../lib/cn";

export function Panel({ children, className }: PropsWithChildren<{ className?: string }>) {
  return (
    <article className={cn("rounded-2xl border border-line bg-card-glow p-4 shadow-card backdrop-blur", className)}>
      {children}
    </article>
  );
}

export function PanelHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <header className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h3 className="text-lg font-black text-ink">{title}</h3>
        {subtitle ? <p className="mt-1 text-sm text-muted">{subtitle}</p> : null}
      </div>
      {action}
    </header>
  );
}
