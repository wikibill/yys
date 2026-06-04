import type { YuhunScoreSummary } from "../../types/report";
import { EmptyState } from "../ui/EmptyState";

export function YuhunScorePanel({ score }: { score?: YuhunScoreSummary }) {
  if (!score?.categories?.length) {
    return <EmptyState title="暂无御魂跑分" description="需要公开的 +15 六星御魂明细才能计算分类跑分。" />;
  }

  return (
    <div className="yuhun-score-grid">
      {score.categories.map((category) => (
        <article className="yuhun-score-card" key={category.key}>
          <header>
            <div>
              <span>{category.label}</span>
              <strong>{category.best_score.toFixed(2)}</strong>
            </div>
            <p>均分 {category.average_score.toFixed(2)} · {category.item_count} 件</p>
          </header>
          <p className="quiet">{category.description}</p>
          <div className="yuhun-score-list">
            {category.display_items.length ? category.display_items.map((item, index) => (
              <div className="yuhun-score-item" key={item.uuid ?? `${category.key}-${index}`}>
                <div>
                  <strong>{index + 1}. {item.name ?? "未知御魂"}</strong>
                  <span>
                    {item.position_name ?? "-"} · 主属性 {item.main_attribute_name ?? "-"} · +{item.level ?? "-"}
                  </span>
                </div>
                <b>{item.score.toFixed(2)}</b>
                {item.highlights?.length ? (
                  <small>{item.highlights.map((attr) => `${attr.name} ${attr.value}`).join(" / ")}</small>
                ) : null}
              </div>
            )) : <p className="quiet">暂无可评分御魂</p>}
          </div>
        </article>
      ))}
    </div>
  );
}
