import { cn } from "../../lib/cn";

export type TabItem<T extends string> = {
  value: T;
  label: string;
  count?: number;
};

export function Tabs<T extends string>({
  items,
  value,
  onChange,
  className,
}: {
  items: TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-wrap gap-2 rounded-2xl border border-white/70 bg-white/65 p-1.5 shadow-sm", className)}>
      {items.map((item) => {
        const active = item.value === value;
        return (
          <button
            className={cn(
              "rounded-xl border px-3 py-1.5 text-sm font-bold shadow-none transition",
              active
                ? "border-blue-600 bg-blue-600 text-white"
                : "border-transparent bg-transparent text-muted hover:bg-blue-50 hover:text-blue-700",
            )}
            key={item.value}
            onClick={() => onChange(item.value)}
            type="button"
          >
            {item.label}
            {item.count !== undefined ? <span className="ml-1 opacity-80">({item.count})</span> : null}
          </button>
        );
      })}
    </div>
  );
}
