import { Sparkles } from "lucide-react";
import type { HunlingItem, ReportView, YinyangshuProgressItem } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { EmptyState } from "../ui/EmptyState";
import { Panel, PanelHeader } from "../ui/Panel";

export function OtherCollection({ view }: { view: ReportView }) {
  const yinyangshuItems = view.yinyangshu.items?.length ? view.yinyangshu.items : view.yinyangshu.display_items;
  return (
    <>
      <SummaryCardGrid
        items={[
          { label: "契灵", value: view.hunlings.count, accent: "warm" },
          { label: "六星契灵", value: view.hunlings.six_star_count, accent: "success" },
          { label: "满级契灵", value: view.hunlings.level_20_count, accent: "pve" },
          { label: "闪光契灵", value: view.hunlings.shiny_count, accent: "speed" },
          {
            label: "阴阳师数量",
            value: view.yinyangshu.detailed_progression_available
              ? view.yinyangshu.onmyoji_count ?? view.yinyangshu.owned_count
              : "未公开",
            accent: "price",
          },
          { label: "平均技能等级", value: view.yinyangshu.average_skill_level ?? "-", accent: "success" },
        ]}
      />

      <div className="other-collection-grid">
        <Panel>
          <PanelHeader
            title="契灵概览"
            subtitle={`六星 ${view.hunlings.six_star_count} · 满级 ${view.hunlings.level_20_count} · 闪光 ${view.hunlings.shiny_count}`}
            action={<Badge>{view.hunlings.count} 只</Badge>}
          />
          {view.hunlings.items.length ? (
            <div className="hunling-card-grid">
              {view.hunlings.items.map((item, index) => <HunlingCard item={item} key={item.uid ?? item.id ?? `${item.name}-${index}`} />)}
            </div>
          ) : (
            <EmptyState title="暂无契灵明细" description="公开 JSON 没有提供契灵明细。" />
          )}
        </Panel>

        <Panel>
          <PanelHeader
            title="阴阳术养成"
            subtitle={
              view.yinyangshu.detailed_progression_available
                ? `识别 ${view.yinyangshu.onmyoji_count ?? view.yinyangshu.owned_count} 位阴阳师，满级 ${view.yinyangshu.max_level_count ?? 0} 位，技能只展示等级，不判断满级。`
                : "公开 JSON 暂未提供阴阳师等级与技能养成明细。"
            }
            action={<Badge tone={view.yinyangshu.detailed_progression_available ? "warm" : "muted"}>{view.yinyangshu.detailed_progression_available ? "等级明细" : "未公开"}</Badge>}
          />
          {yinyangshuItems.length ? (
            <>
              <p className="quiet mb-2">这里展示的是阴阳师等级与阴阳术技能等级，不是阴阳术主题皮肤。</p>
              <div className="yinyangshu-card-grid">
                {yinyangshuItems.map((item) => <YinyangshuCard item={item} key={item.uid ?? item.id ?? item.name} />)}
              </div>
            </>
          ) : (
            <EmptyState title="暂无阴阳术养成数据" description="藏宝阁公开 JSON 可能没有暴露该账号的阴阳术养成明细。" />
          )}
        </Panel>
      </div>
    </>
  );
}

function HunlingCard({ item }: { item: HunlingItem }) {
  return (
    <article className="hunling-card">
      <header>
        <strong>{item.name ?? item.id ?? "未知契灵"}</strong>
        <Badge tone={item.shiny ? "success" : "muted"}>{item.shiny ? "闪光" : `${item.star ?? "-"} 星`}</Badge>
      </header>
      <p>{item.onmyoji ?? "未知阴阳师"} · {item.lv ?? "-"} 级</p>
      {item.description ? <small>{item.description}</small> : null}
      {item.marks_detail?.length ? (
        <div className="skill-chip-grid">
          {item.marks_detail.map((mark) => (
            <span className="skill-chip" title={mark.description ?? mark.name ?? String(mark.id)} key={mark.id}>
              {mark.name ?? `术印 ${mark.id}`}
            </span>
          ))}
        </div>
      ) : (
        <small>暂无术印明细</small>
      )}
    </article>
  );
}

function YinyangshuCard({ item }: { item: YinyangshuProgressItem }) {
  return (
    <article className="yinyangshu-card">
      <header>
        <div>
          <strong>{item.name ?? item.id ?? "未知阴阳师"}</strong>
          <p>{item.level ?? "-"} / {item.max_level ?? 60} 级 · {item.skill_summary ?? "暂无技能摘要"}</p>
        </div>
        <Badge tone="warm">{item.skill_count ?? item.skills?.length ?? 0} 个技能</Badge>
      </header>
      {item.skills?.length ? (
        <div className="skill-chip-grid">
          {item.skills.map((skill) => (
            <span className="skill-chip" key={skill.skill_id}>
              <Sparkles className="h-4 w-4" />
              {skill.passive ? "被动 · " : ""}{skill.name ?? skill.skill_id}: {skill.level}级
            </span>
          ))}
        </div>
      ) : (
        <small>暂无技能等级</small>
      )}
    </article>
  );
}
