import { cn } from "../../lib/cn";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-2xl bg-amber-100/70", className)} />;
}

export function SkeletonCard() {
  return (
    <div className="rounded-3xl border border-line bg-white/70 p-5 shadow-card">
      <Skeleton className="h-5 w-32" />
      <Skeleton className="mt-4 h-10 w-48" />
      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        <Skeleton className="h-20" />
        <Skeleton className="h-20" />
        <Skeleton className="h-20" />
      </div>
    </div>
  );
}
