import { useState } from "react";
import { Images, WandSparkles } from "lucide-react";
import type { ReportView } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { EmptyState } from "../ui/EmptyState";
import { Panel, PanelHeader } from "../ui/Panel";

type SkinCategory = ReportView["skins"]["categories"][number];

export function SkinGapSummary({
  frames,
  skins,
}: {
  skins: ReportView["skins"];
  frames: ReportView["frames"];
}) {
  const [expandedKey, setExpandedKey] = useState<string | null>(null);

  return (
    <div className="skin-dashboard">
      <SummaryCardGrid
        items={[
          { label: "式神皮肤", value: skins.owned_count, accent: "warm" },
          { label: "式神皮肤图鉴", value: `${skins.comparable_owned_count} / ${skins.catalog_count}`, accent: skins.complete ? "success" : "risk" },
          { label: "典藏与臻藏", value: skins.collection_skin_count, accent: "price" },
          { label: "风姿度", value: skins.fengzidu, accent: "pve" },
          { label: "高价值头像框", value: frames.valuable.length, accent: "speed" },
        ]}
      />

      <Panel className="skin-hero-panel">
        <PanelHeader
          title="皮肤收集总览"
          subtitle="缺口少时展示缺少项，拥有少时展示拥有项。这里只展示摘要，不把完整目录铺满页面。"
          action={<Badge tone={skins.complete ? "success" : "warm"}>{skins.complete ? "式神皮肤已齐" : `缺少 ${skins.missing_count} 个`}</Badge>}
        />
        <div className="skin-hero-content">
          <div>
            <Images className="h-7 w-7 text-cinnabar" />
            <strong>{skins.comparable_owned_count} / {skins.catalog_count}</strong>
            <span>式神皮肤图鉴</span>
          </div>
          <p>
            已拥有式神皮肤 {skins.owned_count} 个，典藏与臻藏 {skins.collection_skin_count} 个，风姿度 {skins.fengzidu}。
            高价值头像框 {frames.valuable.length} 个，普通头像框暂不展示。
          </p>
        </div>
      </Panel>

      <div className="skin-category-grid">
        {skins.categories.map((category) => (
          <div className="skin-category-slot" key={category.key}>
            <SkinCategoryCard
              category={category}
              expanded={expandedKey === category.key}
              onToggle={() => setExpandedKey((current) => (current === category.key ? null : category.key))}
            />
          </div>
        ))}
      </div>

      <Panel className="skin-special-panel skin-frame-panel">
        <PanelHeader
          title="高价值头像框"
          subtitle="仅保留高价值头像框的小卡片摘要。"
          action={<Badge tone={frames.valuable.length ? "success" : "muted"}>{frames.valuable.length} 个</Badge>}
        />
        {frames.valuable.length ? (
          <div className="skin-special-grid skin-frame-grid">
            {frames.valuable.map((item) => (
              <article className="skin-special-card skin-frame-card" key={item.id}>
                <Images className="h-4 w-4" />
                <strong>{item.name}</strong>
                <span>× {item.count}</span>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState title="暂无高价值头像框" description="公开数据中没有识别到高价值头像框。" />
        )}
      </Panel>
    </div>
  );
}

function SkinCategoryCard({
  category,
  expanded,
  onToggle,
}: {
  category: SkinCategory;
  expanded: boolean;
  onToggle: () => void;
}) {
  const items = expanded ? fullSkinItems(category) : category.display_items;
  return (
    <article className={`skin-category-card ${expanded ? "skin-category-card-expanded" : ""}`}>
      <header>
        <div>
          <span className="skin-category-icon"><WandSparkles className="h-4 w-4" />{category.display_mode === "missing" ? "缺口摘要" : "拥有摘要"}</span>
          <h3>{category.label}</h3>
        </div>
        <Badge tone={category.complete ? "success" : "warm"}>{category.owned_count} / {category.catalog_count}</Badge>
      </header>
      <p>{category.complete ? "已经全部拥有" : `缺少 ${category.missing_count} 个`}</p>
      {items.length > 0 ? (
        <>
          <small>{category.display_mode === "missing" ? "尚未拥有" : "已经拥有"}</small>
          <div className="skin-chip-grid">
            {items.map((skin) => <span key={skin.id}>{skin.name ?? skin.id}</span>)}
          </div>
          {category.remaining_count > 0 && (
            <button className="skin-expand-button" onClick={onToggle} type="button">
              {expanded ? "收起完整列表" : `另有 ${category.remaining_count} 项未展示，点击展开。`}
            </button>
          )}
        </>
      ) : (
        <small>{category.complete ? "这一类已经齐全" : "暂无可展示摘要"}</small>
      )}
    </article>
  );
}

function fullSkinItems(category: SkinCategory) {
  if (category.display_mode === "missing") {
    return category.missing?.length ? category.missing : category.display_items;
  }
  return category.owned?.length ? category.owned : category.display_items;
}
