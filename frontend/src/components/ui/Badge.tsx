import type { PropsWithChildren } from "react";
import { cn } from "../../lib/cn";

export function Badge({ children, tone = "warm" }: PropsWithChildren<{ tone?: "warm" | "danger" | "success" | "muted" | "speed" }>) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-xl border px-2.5 py-1 text-xs font-bold",
        tone === "warm" && "border-blue-100 bg-blue-50 text-blue-700",
        tone === "danger" && "border-red-200 bg-red-50 text-red-700",
        tone === "success" && "border-emerald-200 bg-emerald-50 text-emerald-700",
        tone === "muted" && "border-slate-200 bg-slate-50 text-muted",
        tone === "speed" && "border-sky-200 bg-sky-50 text-sky-700",
      )}
    >
      {children}
    </span>
  );
}
