import { X } from "lucide-react";
import type { PropsWithChildren, ReactNode } from "react";
import { useEffect } from "react";
import { cn } from "../../lib/cn";
import { Button } from "./Button";

type DialogProps = PropsWithChildren<{
  open: boolean;
  title: string;
  description?: string;
  footer?: ReactNode;
  className?: string;
  onOpenChange: (open: boolean) => void;
}>;

export function Dialog({
  children,
  className,
  description,
  footer,
  onOpenChange,
  open,
  title,
}: DialogProps) {
  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onOpenChange(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onOpenChange, open]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-stone-950/45 p-4 backdrop-blur-sm" role="presentation">
      <button
        aria-label="关闭弹窗"
        className="absolute inset-0 cursor-default"
        onClick={() => onOpenChange(false)}
        type="button"
      />
      <section
        aria-modal="true"
        className={cn(
          "relative z-10 max-h-[min(86vh,760px)] w-[min(680px,100%)] overflow-hidden rounded-[1.8rem] border border-white/70 bg-paper shadow-soft",
          className,
        )}
        role="dialog"
      >
        <header className="flex items-start justify-between gap-4 border-b border-line bg-white/70 px-5 py-4">
          <div>
            <h3 className="text-xl font-black text-ink">{title}</h3>
            {description ? <p className="mt-1 text-sm leading-6 text-muted">{description}</p> : null}
          </div>
          <Button aria-label="关闭弹窗" onClick={() => onOpenChange(false)} size="sm" tone="ghost">
            <X className="h-4 w-4" />
          </Button>
        </header>
        <div className="max-h-[calc(min(86vh,760px)-132px)] overflow-y-auto px-5 py-4">{children}</div>
        {footer ? <footer className="border-t border-line bg-white/65 px-5 py-3">{footer}</footer> : null}
      </section>
    </div>
  );
}
