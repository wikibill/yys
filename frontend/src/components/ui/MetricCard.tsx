import type { ReactNode } from "react";
import { displayValue } from "../../lib/format";
import { cn } from "../../lib/cn";

type MetricCardProps = {
  label: string;
  value: string | number | null | undefined;
  hint?: ReactNode;
  accent?: "warm" | "success" | "danger" | "muted" | "price" | "speed" | "pve" | "risk";
  className?: string;
};

export function MetricCard({ label, value, hint, accent = "warm", className }: MetricCardProps) {
  return (
    <article
      className={cn(
        "rounded-2xl border border-line bg-white/85 p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-card",
        accent === "success" && "border-emerald-100 bg-emerald-50/70",
        accent === "danger" && "border-red-100 bg-red-50/70",
        accent === "muted" && "bg-stone-50/75",
        accent === "price" && "border-amber-200 bg-amber-50/80",
        accent === "speed" && "border-red-100 bg-red-50/70",
        accent === "pve" && "border-blue-100 bg-blue-50/70",
        accent === "risk" && "border-red-200 bg-red-50/80",
        className,
      )}
    >
      <span className="text-xs font-bold text-muted">{label}</span>
      <strong
        className={cn(
          "mt-2 block break-words text-2xl font-black",
          accent === "warm" && "text-cinnabar",
          accent === "success" && "text-emerald-700",
          accent === "danger" && "text-red-700",
          accent === "muted" && "text-ink",
          accent === "price" && "text-price",
          accent === "speed" && "text-speed",
          accent === "pve" && "text-pve",
          accent === "risk" && "text-risk",
        )}
      >
        {displayValue(value)}
      </strong>
      {hint ? <p className="mt-2 text-xs leading-5 text-muted">{hint}</p> : null}
    </article>
  );
}
