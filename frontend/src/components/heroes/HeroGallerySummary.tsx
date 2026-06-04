import { BadgeCheck, Sparkles, Star } from "lucide-react";
import type { ReportView } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { Panel, PanelHeader } from "../ui/Panel";

const GALLERY_RARITIES = ["ur", "sp", "ssr"] as const;
type SummaryAccent = "warm" | "success" | "danger" | "muted" | "price" | "speed" | "pve" | "risk";

export function HeroGallerySummary({ heroes }: { heroes: ReportView["heroes"] }) {
  const missingItems = heroes.missing_items ?? [];
  const summaryItems: { label: string; value: number; accent: SummaryAccent }[] = [
    { label: "式神总数", value: heroes.unit_count, accent: "muted" },
    { label: "不重复式神", value: heroes.unique_owned_count, accent: "warm" },
    { label: "满技能", value: heroes.full_skill_unit_count, accent: "success" },
    { label: "六星式神", value: heroes.six_star_unit_count, accent: "pve" },
    { label: "御行达摩", value: heroes.yuxing_damo_count, accent: "price" },
    { label: "未收录券数量", value: heroes.uncollected_ticket_count ?? 0, accent: "speed" },
  ];
  if (heroes.missing_count) {
    summaryItems.push({ label: "图鉴缺失", value: heroes.missing_count, accent: "risk" });
  }

  return (
    <div className="hero-dashboard">
      <SummaryCardGrid items={summaryItems} />

      <Panel className="hero-gallery-panel">
        <PanelHeader
          title="UR / SP / SSR 图鉴进度"
          subtitle="只统计高稀有度图鉴缺口；有缺口时展示缺少谁，以及是否已有碎片可合成。"
          action={<Badge tone={heroes.missing_count ? "danger" : "success"}>{heroes.missing_count ? "有缺口" : "已齐全"}</Badge>}
        />
        <div className="gallery-progress-list">
          {GALLERY_RARITIES.map((rarity) => {
            const item = heroes.gallery[rarity];
            return item ? <GalleryProgress rarity={rarity.toUpperCase()} got={item.got} total={item.total} complete={item.complete} key={rarity} /> : null;
          })}
        </div>
      </Panel>

      {missingItems.length > 0 && (
        <Panel className="hero-missing-panel">
          <PanelHeader
            title="缺失式神"
            subtitle="用卡片展示 UR / SP / SSR 缺失项，碎片数量会直接标在卡片里。"
            action={<Badge tone="danger">{missingItems.length} 个缺口</Badge>}
          />
          <div className="hero-missing-grid">
            {missingItems.map((item) => (
              <article className="hero-missing-card" key={`${item.rarity}-${item.hero_id}`}>
                <span className={`hero-rarity hero-rarity-${item.rarity.toLowerCase()}`}>{item.rarity}</span>
                <strong>{item.name ?? item.hero_id}</strong>
                <p>
                  碎片 {item.fragment_count}
                  {item.synthesis_threshold ? ` / ${item.synthesis_threshold}` : ""}
                </p>
                <Badge tone={item.can_synthesize ? "success" : item.fragment_count > 0 ? "warm" : "muted"}>
                  {item.can_synthesize ? "可合成" : item.fragment_count > 0 ? "有碎片" : "无碎片"}
                </Badge>
              </article>
            ))}
          </div>
        </Panel>
      )}
    </div>
  );
}

function GalleryProgress({ complete, got, rarity, total }: { complete: boolean; got: number; rarity: string; total: number }) {
  const percent = total > 0 ? Math.min(100, (got / total) * 100) : 0;
  return (
    <article className="gallery-progress-card">
      <div>
        <span><Star className="h-4 w-4" />{rarity}</span>
        <b>{got} / {total}</b>
      </div>
      <div className="gallery-progress-track">
        <i style={{ width: `${percent}%` }} />
      </div>
      <em>{complete ? <><BadgeCheck className="h-4 w-4" />已齐全</> : <><Sparkles className="h-4 w-4" />有缺口</>}</em>
    </article>
  );
}
