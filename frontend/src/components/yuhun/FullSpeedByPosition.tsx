import type { FullSpeedGroup } from "../../types/report";
import { cn } from "../../lib/cn";
import { Badge } from "../ui/Badge";

export function FullSpeedByPosition({ groups }: { groups: FullSpeedGroup[] }) {
  return (
    <div className="full-speed-grid">
      {groups.map((group) => (
        <article className="inner-card full-speed-card" key={group.position}>
          <h3 className="mb-3 text-lg font-black text-ink">
            {group.position}
            <strong className="count-badge">{group.count}</strong>
          </h3>
          <div className="full-speed-scroll">
            {group.items.length > 0
              ? group.items.map((item, index) => {
                const isHighSpeed = item.speed > 17;
                return (
                  <div className={cn("progress-row", isHighSpeed && "progress-row-fast")} key={`${item.name}-${item.speed}-${index}`}>
                    <span className="min-w-0 truncate">
                      {item.landmark_label ? <span className="landmark-tag">{item.landmark_label}</span> : null}
                      {item.name}
                    </span>
                    <Badge tone={isHighSpeed ? "danger" : "warm"}>+{item.speed.toFixed(2)}</Badge>
                  </div>
                );
              })
              : <p className="quiet">暂无</p>}
          </div>
        </article>
      ))}
    </div>
  );
}
