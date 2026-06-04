import { MetricCard } from "../ui/MetricCard";
import { cn } from "../../lib/cn";

type SummaryItem = {
  label: string;
  value: string | number | null | undefined;
  hint?: string;
  accent?: "warm" | "success" | "danger" | "muted" | "price" | "speed" | "pve" | "risk";
};

export function SummaryCardGrid({ className, items }: { className?: string; items: SummaryItem[] }) {
  return (
    <div className={cn("summary-grid", className)}>
      {items.map((item) => (
        <MetricCard accent={item.accent} hint={item.hint} key={item.label} label={item.label} value={item.value} />
      ))}
    </div>
  );
}
