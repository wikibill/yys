import type { PropsWithChildren, ReactNode } from "react";

export function SectionCard({ title, eyebrow, children, action }: PropsWithChildren<{ title: string; eyebrow: string; action?: ReactNode }>) {
  return (
    <section className="section-card scroll-mt-24">
      <header className="section-heading">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
        </div>
        {action}
      </header>
      {children}
    </section>
  );
}
