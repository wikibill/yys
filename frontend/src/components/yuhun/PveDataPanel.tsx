import { useMemo, useState } from "react";
import { formatNumber } from "../../lib/format";
import type { PveBuild, PveData, PveItem, PveProfile } from "../../types/report";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { Dialog } from "../ui/Dialog";
import { EmptyState } from "../ui/EmptyState";
import { Tooltip } from "../ui/Tooltip";

type PveSortMode = "suit" | "panel";

export function PveDataPanel({ data, loading = false }: { data?: PveData; loading?: boolean }) {
  const [availableOnly, setAvailableOnly] = useState(false);
  const [sortMode, setSortMode] = useState<PveSortMode>("suit");
  const [selectedSuit, setSelectedSuit] = useState("all");
  const [selectedBossSuit, setSelectedBossSuit] = useState("all");
  const [keyword, setKeyword] = useState("");

  if (loading && !data) {
    return <PveLoadingState />;
  }

  if (!data) {
    return <EmptyState title="暂无 PVE 数据" description="当前报告没有可计算的六星 +15 御魂数据。" />;
  }
  const suitOptions = [...new Set(data.profiles.flatMap((profile) => profile.output_suits))];
  const bossSuitOptions = [...new Set(data.profiles.flatMap((profile) => profile.boss_suits))];
  return (
    <>
      <p className="quiet">
        只比较满暴条件下的 <strong>总攻击 × 暴击伤害</strong> 面板，不叠加御魂战斗内增伤效果。
        平均面板取当前指标下全部可用套装方案的算术平均值。
      </p>
      <Tooltip content="PVE 面板只计算总攻击 × 暴击伤害。御魂套装在战斗内触发的额外增伤不计入这里，方便不同账号做稳定横向比较。">
        <button className="mt-2 rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-bold text-cinnabar" type="button">
          查看 PVE 面板公式说明
        </button>
      </Tooltip>
      {data.indexed_item_count !== undefined && (
        <div className="data-note">
          <strong>参与计算御魂</strong>
          <span>公开六星 +15 御魂 {formatNumber(data.indexed_item_count)} 件</span>
        </div>
      )}
      <div className="pve-toolbar">
        <label>
          <input checked={availableOnly} type="checkbox" onChange={(event) => setAvailableOnly(event.target.checked)} />
          只看可用方案
        </label>
        <label>
          展示方式
          <select value={sortMode} onChange={(event) => setSortMode(event.target.value as PveSortMode)}>
            <option value="suit">按套装分组</option>
            <option value="panel">按面板排序</option>
          </select>
        </label>
        <label>
          套装筛选
          <select value={selectedSuit} onChange={(event) => setSelectedSuit(event.target.value)}>
            <option value="all">全部套装</option>
            {suitOptions.map((suit) => <option value={suit} key={suit}>{suit}</option>)}
          </select>
        </label>
        <label>
          首领筛选
          <select value={selectedBossSuit} onChange={(event) => setSelectedBossSuit(event.target.value)}>
            <option value="all">全部首领</option>
            {bossSuitOptions.map((suit) => <option value={suit} key={suit}>{suit}</option>)}
          </select>
        </label>
        <label className="pve-search-label">
          方案搜索
          <input
            className="pve-search-input"
            placeholder="套装、首领、号位或属性"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
          />
        </label>
      </div>
      {data.profiles.map((profile) => (
        <PveProfileCard
          availableOnly={availableOnly}
          keyword={keyword}
          profile={profile}
          selectedBossSuit={selectedBossSuit}
          selectedSuit={selectedSuit}
          sortMode={sortMode}
          key={profile.key}
        />
      ))}
    </>
  );
}

function PveLoadingState() {
  return (
    <div className="pve-loading-card" role="status" aria-live="polite">
      <div>
        <strong>正在计算 PVE 数据</strong>
        <span>御魂有点多，正在努力计算中。</span>
      </div>
      <i>
        <b />
      </i>
    </div>
  );
}

function PveProfileCard({
  availableOnly,
  keyword,
  profile,
  selectedBossSuit,
  selectedSuit,
  sortMode,
}: {
  availableOnly: boolean;
  keyword: string;
  profile: PveProfile;
  selectedBossSuit: string;
  selectedSuit: string;
  sortMode: PveSortMode;
}) {
  const best = profile.best_build;
  const visibleBuilds = useMemo(
    () => sortedBuilds(profile.builds, { availableOnly, keyword, selectedBossSuit, selectedSuit, sortMode }),
    [availableOnly, keyword, profile.builds, selectedBossSuit, selectedSuit, sortMode],
  );
  const visibleSuits = useMemo(
    () => selectedSuit === "all" ? profile.output_suits : profile.output_suits.filter((suit) => suit === selectedSuit),
    [profile.output_suits, selectedSuit],
  );
  return (
    <article className="pve-profile-card">
      <header>
        <h3>{profile.label}</h3>
        <p>
          {profile.hero.stars} 星满级 {profile.hero.name}
          {profile.speed_requirement ? ` · 速度 ≥ ${profile.speed_requirement}` : ""}
        </p>
      </header>
      <SummaryCardGrid items={[
        { label: "平均面板", value: formatNumber(profile.average_panel) },
        { label: "最高面板", value: formatNumber(best?.panel) },
        { label: "最优组合", value: best ? `${best.suit} + ${best.boss_suit}` : "-" },
        { label: "可用方案", value: `${profile.available_build_count} / ${profile.build_count}` },
        { label: "候选御魂", value: profile.candidate_item_count ?? "-" },
      ]} />
      {sortMode === "panel"
        ? <PveRankedBuilds builds={visibleBuilds} />
        : <PveSuitGroups builds={visibleBuilds} outputSuits={visibleSuits} />}
    </article>
  );
}

function PveSuitGroups({ builds, outputSuits }: { builds: PveBuild[]; outputSuits: string[] }) {
  if (!builds.length) {
    return <EmptyState className="mt-4" title="暂无符合筛选条件的 PVE 方案" description="可以放宽首领套装、输出套装、关键词或取消只看可用方案。" />;
  }
  return (
    <div className="damage-suit-grid">
      {outputSuits.map((suit) => {
        const suitBuilds = builds.filter((build) => build.suit === suit);
        if (!suitBuilds.length) return null;
        return (
          <article className="damage-suit-card" key={suit}>
            <h3>{suit}</h3>
            {suitBuilds.map((build) => <PveBuildRow build={build} key={build.boss_suit} />)}
          </article>
        );
      })}
    </div>
  );
}

function PveRankedBuilds({ builds }: { builds: PveBuild[] }) {
  if (!builds.length) {
    return <EmptyState className="mt-4" title="暂无符合筛选条件的 PVE 方案" description="可以放宽首领套装、输出套装、关键词或取消只看可用方案。" />;
  }
  return (
    <div className="damage-suit-grid">
      <article className="damage-suit-card damage-ranked-card">
        <h3>方案排行</h3>
        {builds.map((build) => <PveBuildRow build={build} key={`${build.suit}-${build.boss_suit}`} />)}
      </article>
    </div>
  );
}

function PveBuildRow({ build }: { build: PveBuild }) {
  const [selectedItem, setSelectedItem] = useState<PveItem | null>(null);
  if (!build.available) {
    return (
      <div className="damage-build-row">
        <strong>{build.suit} + {build.boss_suit}</strong>
        <span className="quiet ml-2">暂无满足条件的组合</span>
      </div>
    );
  }
  return (
    <details className="damage-build-row">
      <summary>
        <strong>{build.suit} + {build.boss_suit}</strong>
        <Badge>{formatNumber(build.panel)}</Badge>
      </summary>
      <p>
        {formatNumber(build.base_attack)} + {formatNumber(build.bonus_attack)} = {formatNumber(build.total_attack)} 攻击，
        {formatNumber(build.crit_rate)}% 暴击，{formatNumber(build.crit_damage)}% 暴伤，{formatNumber(build.speed)} 速度
      </p>
      <div className="damage-item-list">
        {build.items?.map((item) => (
          <PveYuhunDetails item={item} onSelect={() => setSelectedItem(item)} key={item.uuid} />
        ))}
      </div>
      <Dialog
        description="展示该御魂的固有属性、主属性、副属性和完整属性，方便核对 PVE 面板来源。"
        onOpenChange={(open) => { if (!open) setSelectedItem(null); }}
        open={selectedItem !== null}
        title={selectedItem ? `${selectedItem.position_name} · ${selectedItem.name}` : "御魂详情"}
      >
        {selectedItem ? <PveYuhunDetailContent item={selectedItem} /> : null}
      </Dialog>
    </details>
  );
}

function PveYuhunDetails({ item, onSelect }: { item: PveItem; onSelect: () => void }) {
  return (
    <button className="pve-yuhun-details text-left transition hover:border-cinnabar hover:bg-white" onClick={onSelect} type="button">
      <span className="text-xs font-black text-[#713a2b]">{item.position_name} · {item.name}</span>
      <span className="mt-1 block text-xs text-muted">
        {item.main_attribute?.name ?? "主属性"} {item.main_attribute?.value ?? ""}
      </span>
    </button>
  );
}

function PveYuhunDetailContent({ item }: { item: PveItem }) {
  return (
    <div className="grid gap-3">
      <AttributeBlock title="固有属性" attributes={item.inherent_attribute ? [item.inherent_attribute] : []} />
      <AttributeBlock title="主属性" attributes={item.main_attribute ? [item.main_attribute] : []} />
      <AttributeBlock title="副属性" attributes={item.sub_attributes ?? []} />
      <AttributeBlock title="全部属性" attributes={item.attributes ?? []} />
    </div>
  );
}

function AttributeBlock({ title, attributes }: { title: string; attributes: { name: string; value: string; number: number }[] }) {
  if (!attributes.length) return null;
  return (
    <div className="pve-attribute-block">
      <b>{title}</b>
      {attributes.map((attribute, index) => <span key={`${title}-${attribute.name}-${index}`}>{attribute.name}: {attribute.value ?? attribute.number}</span>)}
    </div>
  );
}

function sortedBuilds(
  builds: PveBuild[],
  {
    availableOnly,
    keyword,
    selectedBossSuit,
    selectedSuit,
    sortMode,
  }: {
    availableOnly: boolean;
    keyword: string;
    selectedBossSuit: string;
    selectedSuit: string;
    sortMode: PveSortMode;
  },
) {
  const normalizedKeyword = keyword.trim().toLowerCase();
  const filtered = builds.filter((build) => (
    (!availableOnly || build.available)
    && (selectedSuit === "all" || build.suit === selectedSuit)
    && (selectedBossSuit === "all" || build.boss_suit === selectedBossSuit)
    && (!normalizedKeyword || buildMatchesKeyword(build, normalizedKeyword))
  ));
  if (sortMode === "suit") return filtered;
  return [...filtered].sort((left, right) => (
    (right.panel ?? 0) - (left.panel ?? 0)
    || (right.crit_damage ?? 0) - (left.crit_damage ?? 0)
    || (right.total_attack ?? 0) - (left.total_attack ?? 0)
    || left.suit.localeCompare(right.suit, "zh-CN")
  ));
}

function buildMatchesKeyword(build: PveBuild, keyword: string) {
  const parts = [
    build.suit,
    build.boss_suit,
    build.panel,
    build.total_attack,
    build.crit_rate,
    build.crit_damage,
    build.speed,
    ...(build.items ?? []).flatMap((item) => [
      item.name,
      item.position_name,
      item.main_attribute?.name,
      item.main_attribute?.value,
      item.inherent_attribute?.name,
      item.inherent_attribute?.value,
      ...item.sub_attributes.flatMap((attribute) => [attribute.name, attribute.value, attribute.number]),
    ]),
  ];
  return parts.some((part) => String(part ?? "").toLowerCase().includes(keyword));
}
