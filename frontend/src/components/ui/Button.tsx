import type { ButtonHTMLAttributes, PropsWithChildren } from "react";
import { cn } from "../../lib/cn";

type ButtonTone = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "lg";

type ButtonProps = PropsWithChildren<
  ButtonHTMLAttributes<HTMLButtonElement> & {
    tone?: ButtonTone;
    size?: ButtonSize;
    loading?: boolean;
  }
>;

export function Button({
  children,
  className,
  disabled,
  loading = false,
  size = "md",
  tone = "primary",
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-2xl border font-bold shadow-sm transition focus-visible:outline-none focus-visible:ring-4 disabled:cursor-wait disabled:opacity-60",
        size === "sm" && "px-3 py-1.5 text-xs",
        size === "md" && "px-4 py-2.5 text-sm",
        size === "lg" && "px-5 py-3 text-base",
        tone === "primary" && "border-blue-600 bg-blue-600 text-white hover:bg-blue-700 focus-visible:ring-blue-100",
        tone === "secondary" && "border-blue-100 bg-blue-50 text-blue-700 hover:bg-blue-100 focus-visible:ring-blue-100",
        tone === "ghost" && "border-transparent bg-transparent text-blue-700 shadow-none hover:bg-blue-50 focus-visible:ring-blue-100",
        tone === "danger" && "border-red-200 bg-red-600 text-white hover:bg-red-700 focus-visible:ring-red-100",
        className,
      )}
      disabled={disabled || loading}
      type={type}
      {...props}
    >
      {loading ? "处理中..." : children}
    </button>
  );
}
