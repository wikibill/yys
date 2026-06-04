import { Boxes, Coins, Sparkles, Zap } from "lucide-react";
import { formatNumber } from "../../lib/format";
import type { ReportView } from "../../types/report";
import { MetricCard } from "../ui/MetricCard";

export function KeyMetricsStrip({ view }: { view: ReportView }) {
  const listing = view.overview.listing;
  const topSpeed = view.yuhun.default_speed_tiers?.tiers?.[0]?.total_speed;
  const landmark = view.yuhun.landmark_counts;
  const pveAverage = averagePanel(view);

  return (
    <section className="key-metrics-strip" aria-label="账号关键指标">
      <MetricCard
        accent="price"
        className="key-metric-card"
        hint="当前藏宝阁公开展示价格"
        label="当前价格"
        value={listing?.current_price_text ?? listing?.current_price ?? listing?.price}
      />
      <MetricCard
        accent="success"
        className="key-metric-card"
        hint="勾玉取整折算 + 神秘符咒 + 现世符咒"
        label="抽卡能力"
        value={view.assets.draw_power?.total}
      />
      <MetricCard
        accent="speed"
        className="key-metric-card"
        hint="默认散件一速"
        label="散件一速"
        value={topSpeed}
      />
      <MetricCard
        accent="speed"
        className="key-metric-card"
        hint="满速看板中会标注具体御魂"
        label="头 / 尾 / 脚"
        value={`${landmark?.head ?? 0} / ${landmark?.tail ?? 0} / ${landmark?.foot ?? 0}`}
      />
      <MetricCard
        accent="pve"
        className="key-metric-card"
        hint="只统计常规 PVE（须佐之男）方案，不混入魂王天照指标"
        label="常规 PVE 平均面板"
        value={formatNumber(pveAverage)}
      />
      <MetricCard
        accent="muted"
        className="key-metric-card"
        hint="只展示关键收藏摘要"
        label="皮肤数量"
        value={`${view.skins.owned_count ?? 0} 个`}
      />
      <div className="key-metric-ribbon">
        <span>
          <Coins className="h-4 w-4" />
          重点资产已整理
        </span>
        <span>
          <Zap className="h-4 w-4" />
          满速 {view.yuhun.full_speed_count} 件
        </span>
        <span>
          <Sparkles className="h-4 w-4" />
          未收录券 {view.heroes.uncollected_ticket_count ?? 0} 张
        </span>
        <span>
          <Boxes className="h-4 w-4" />
          速度梯队本地计算
        </span>
      </div>
    </section>
  );
}

function averagePanel(view: ReportView) {
  const profile = (view.pve?.profiles ?? []).find((item) => item.key === "susanoo")
    ?? (view.pve?.profiles ?? []).find((item) => item.label.includes("常规 PVE"));
  return typeof profile?.average_panel === "number" ? profile.average_panel : undefined;
}
