import type { ReactNode } from "react";
import { cn } from "../../lib/cn";

export function EmptyState({
  title,
  description,
  action,
  className,
}: {
  title: string;
  description?: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("rounded-2xl border border-dashed border-amber-200 bg-amber-50/50 p-5 text-center", className)}>
      <h3 className="text-base font-black text-ink">{title}</h3>
      {description ? <p className="mx-auto mt-2 max-w-2xl text-sm leading-6 text-muted">{description}</p> : null}
      {action ? <div className="mt-4 flex justify-center">{action}</div> : null}
    </div>
  );
}
