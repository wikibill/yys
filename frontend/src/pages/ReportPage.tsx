import { useEffect, useRef, useState } from "react";
import { ArrowUp, Boxes, ChartNoAxesCombined, Coins, ExternalLink, Globe, Images, ScrollText, Sparkles, UserRound } from "lucide-react";
import { fetchPveData, fetchQuickReport, fetchRenderedSummary, fetchReport } from "../api/client";
import { AssetList } from "../components/assets/AssetList";
import { SectionCard } from "../components/common/SectionCard";
import { SummaryCardGrid } from "../components/common/SummaryCardGrid";
import { HeroGallerySummary } from "../components/heroes/HeroGallerySummary";
import { ParseForm } from "../components/layout/ParseForm";
import { ListingOverview } from "../components/overview/ListingOverview";
import { OtherCollection } from "../components/overview/OtherCollection";
import { RenderedOfficialSummary } from "../components/rendered/RenderedOfficialSummary";
import { SkinGapSummary } from "../components/skins/SkinGapSummary";
import { FullSpeedByPosition } from "../components/yuhun/FullSpeedByPosition";
import { PveDataPanel } from "../components/yuhun/PveDataPanel";
import { SpeedTierPanel } from "../components/yuhun/SpeedTierPanel";
import type { RenderedSummary, ReportResponse } from "../types/report";

const navItems = [
  ["overview", "总览", UserRound],
  ["highlights", "亮点", Globe],
  ["assets", "资产", Coins],
  ["speed", "速度梯队", ChartNoAxesCombined],
  ["heroes", "式神", Sparkles],
  ["skins", "皮肤", Images],
  ["yuhun", "御魂", Boxes],
  ["pve", "PVE", ChartNoAxesCombined],
  ["other", "养成", ScrollText],
] as const;

type LoadStage = "idle" | "quick" | "detail" | "pve" | "done";

const loadStageMeta: Record<Exclude<LoadStage, "idle">, { label: string; detail: string; percent: number }> = {
  quick: { label: "正在读取商品基础信息", detail: "先拿价格、角色概览和公开摘要，让页面尽快出现。", percent: 28 },
  detail: { label: "正在分析账号详情", detail: "继续解析资产、式神、皮肤、御魂和养成数据。", percent: 68 },
  pve: { label: "正在计算 PVE 与御魂模型", detail: "详情已展示，输出面板和速度模型在后台补齐。", percent: 88 },
  done: { label: "分析完成", detail: "所有可公开读取的数据已更新到页面。", percent: 100 },
};

export function ReportPage() {
  const [url, setUrl] = useState("");
  const [report, setReport] = useState<ReportResponse>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [pveLoading, setPveLoading] = useState(false);
  const [renderedLoading, setRenderedLoading] = useState(false);
  const [renderedError, setRenderedError] = useState("");
  const [renderedSummary, setRenderedSummary] = useState<RenderedSummary>();
  const [loadStage, setLoadStage] = useState<LoadStage>("idle");
  const [pveNoticeVisible, setPveNoticeVisible] = useState(false);
  const [pveNoticePinned, setPveNoticePinned] = useState(false);
  const requestId = useRef(0);

  useEffect(() => {
    if (!pveNoticeVisible) {
      setPveNoticePinned(false);
      return;
    }
    const timer = window.setTimeout(() => setPveNoticePinned(true), 8000);
    return () => window.clearTimeout(timer);
  }, [pveNoticeVisible]);

  useEffect(() => {
    if (!pveNoticeVisible) return;
    const panel = document.getElementById("pve");
    if (!panel) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting) {
          setPveNoticeVisible(false);
        }
      },
      { rootMargin: "0px 0px -30% 0px", threshold: 0.2 },
    );
    observer.observe(panel);
    return () => observer.disconnect();
  }, [pveNoticeVisible]);

  async function parse(nextUrl: string) {
    if (!nextUrl) return;
    const currentRequestId = requestId.current + 1;
    requestId.current = currentRequestId;
    setLoading(true);
    setDetailLoading(false);
    setPveLoading(false);
    setError("");
    setUrl(nextUrl);
    setReport(undefined);
    setRenderedSummary(undefined);
    setRenderedError("");
    setRenderedLoading(true);
    setPveNoticeVisible(false);
    setPveNoticePinned(false);
    setLoadStage("quick");
    try {
      const quickReport = await fetchQuickReport(nextUrl);
      if (requestId.current !== currentRequestId) return;
      setReport(quickReport);
      setLoading(false);
      setDetailLoading(true);
      loadRenderedSummary(nextUrl, currentRequestId);
      setLoadStage("detail");

      try {
        const fullReport = await fetchReport(nextUrl);
        if (requestId.current !== currentRequestId) return;
        setReport(fullReport);
        setLoadStage("pve");
        setPveLoading(true);
        try {
          const pve = await fetchPveData(nextUrl);
          if (requestId.current !== currentRequestId) return;
          setReport((current) => {
            if (!current) return current;
            return {
              ...current,
              report_view: {
                ...current.report_view,
                pve,
              },
            };
          });
          setPveNoticeVisible(true);
        } catch {
          // PVE 是补充指标，失败时保留已经可用的主报告。
        } finally {
          if (requestId.current === currentRequestId) setPveLoading(false);
        }
        if (requestId.current === currentRequestId) setLoadStage("done");
      } catch (reason) {
        if (requestId.current !== currentRequestId) return;
        setError(`基础信息已显示，详细数据读取失败：${reason instanceof Error ? reason.message : "读取失败"}`);
        setLoadStage("done");
      } finally {
        if (requestId.current === currentRequestId) setDetailLoading(false);
      }
    } catch (reason) {
      if (requestId.current !== currentRequestId) return;
      setError(reason instanceof Error ? reason.message : "读取失败");
      setLoadStage("idle");
    } finally {
      if (requestId.current === currentRequestId) setLoading(false);
    }
  }

  async function loadRenderedSummary(nextUrl: string, currentRequestId: number) {
    setRenderedLoading(true);
    setRenderedError("");
    try {
      const summary = await fetchRenderedSummary(nextUrl);
      if (requestId.current !== currentRequestId) return;
      setRenderedSummary(summary);
    } catch (reason) {
      if (requestId.current !== currentRequestId) return;
      setRenderedError(`账号亮点读取失败：${reason instanceof Error ? reason.message : "读取失败"}`);
    } finally {
      if (requestId.current === currentRequestId) setRenderedLoading(false);
    }
  }

  const view = report?.report_view;
  const hasReport = Boolean(view);
  const detailsReady = Boolean(view && !report?.partial);
  const highlightsReady = Boolean(renderedSummary || renderedError);
  const canShowReport = hasReport && highlightsReady;
  const true17Landmarks = view ? countTrue17Landmarks(view.yuhun.full_speed_summary) : { head: 0, tail: 0, foot: 0 };

  return (
    <>
      <main className="page-shell">
        <header className="site-header">
          <p className="eyebrow">YYS CBG REPORT</p>
          <h1>藏宝阁账号数据看板</h1>
          <p>
            先看这个号有什么、缺什么、值不值得继续看；再进入御魂、式神、皮肤、资产、PVE 和养成卡片核对细节。
          </p>
        </header>

        <ParseForm loading={loading} onSubmit={parse} />
        <LoadProgress active={loading || detailLoading} stage={loadStage} />
        {error && <p className="error-box">{error}</p>}

        {view && !canShowReport && (
          <div className="data-note">
            <strong>正在准备报告</strong>
            <span>账号基础信息已读取，正在抓取账号亮点；完成后再展示页面内容。</span>
          </div>
        )}

        {view && canShowReport && (
          <>
            <div id="overview">
              <SectionCard title={`${view.overview.name ?? "角色"} · 账号概览`} eyebrow="OVERVIEW">
                <ListingOverview overview={view.overview} />
              </SectionCard>
            </div>

          <nav className="report-nav">
            {navItems
              .filter(([id]) => detailsReady || id === "overview" || id === "highlights")
              .map(([id, label, Icon]) => (
                <a href={`#${id}`} key={id}>
                  <Icon className="mr-1.5 inline h-4 w-4" />
                  {label}
                </a>
              ))}
          </nav>

          {detailsReady && pveNoticeVisible && (
            <PveReadyBanner
              pinned={pveNoticePinned}
              onJump={() => {
                scrollToPvePanel();
                setPveNoticeVisible(false);
              }}
            />
          )}

          <div id="highlights">
            <SectionCard title="账号亮点看板" eyebrow="ACCOUNT HIGHLIGHTS">
              <RenderedOfficialSummary
                data={renderedSummary}
                error={renderedError}
                fullSpeedGroups={view.yuhun.full_speed_summary}
                landmarks={view.yuhun.landmark_counts}
                loading={renderedLoading}
              />
            </SectionCard>
          </div>

          {detailLoading && (
            <div className="data-note">
              <strong>基础信息已加载</strong>
              <span>账号概览和账号亮点已可看；资产、式神、皮肤、御魂和 PVE 详情正在后台继续读取。</span>
            </div>
          )}

          {detailsReady && (
            <>
              <div id="assets">
                <SectionCard title="资产" eyebrow="ASSETS">
                  <AssetList
                    categories={view.assets.categories}
                    items={view.assets.items}
                    drawPower={view.assets.draw_power}
                    specialSkinCards={view.skins.special_skin_cards}
                  />
                </SectionCard>
              </div>

              <div id="speed">
                <SectionCard title="速度梯队" eyebrow="SPEED TIERS">
                  <p className="quiet">
                    默认展示散件前三梯队。你可以切换到效果命中、效果抵抗或指定套装，重新查看速度梯队。
                  </p>
                  <SpeedTierPanel initial={view.yuhun.default_speed_tiers} model={view.speed_model} url={url} />
                </SectionCard>
              </div>

              <div id="heroes">
                <SectionCard title="式神与图鉴" eyebrow="SHIKIGAMI">
                  <HeroGallerySummary heroes={view.heroes} />
                </SectionCard>
              </div>

              <div id="skins">
                <SectionCard title="皮肤总结" eyebrow="SKINS">
                  <SkinGapSummary frames={view.frames} skins={view.skins} />
                </SectionCard>
              </div>

              <div id="yuhun">
                <SectionCard title="满速御魂看板" eyebrow="FULL SPEED">
                  <SummaryCardGrid
                    className="summary-grid-fill-3"
                    items={[
                      { label: "满速御魂", value: view.yuhun.full_speed_count },
                      {
                        label: "真17头 / 尾 / 脚",
                        value: `${true17Landmarks.head} / ${true17Landmarks.tail} / ${true17Landmarks.foot}`,
                      },
                      { label: "+15 御魂", value: view.yuhun.summary.level_15_count },
                    ]}
                  />
                  <FullSpeedByPosition groups={view.yuhun.full_speed_summary} />
                </SectionCard>

                <div id="pve">
                  <SectionCard title="PVE 数据" eyebrow="PVE DATA">
                    <PveDataPanel data={view.pve} loading={pveLoading} />
                  </SectionCard>
                </div>
              </div>

              <div id="other">
                <SectionCard title="契灵与阴阳术养成" eyebrow="GROWTH">
                  <OtherCollection view={view} />
                </SectionCard>
              </div>
            </>
          )}
          </>
        )}
      </main>
      <button aria-label="返回顶部" className="back-to-top-floating-button" onClick={scrollToTop} title="返回顶部" type="button">
        <ArrowUp className="h-5 w-5" />
      </button>
      {view && canShowReport && url ? (
        <button className="official-floating-button" onClick={() => openOfficialListing(url)} type="button">
          <ExternalLink className="h-4 w-4" />
          打开官方页面
        </button>
      ) : null}
    </>
  );
}

function openOfficialListing(url: string | undefined) {
  if (!url) return;
  window.open(url, "_blank", "noopener,noreferrer");
}

function scrollToTop() {
  window.scrollTo({ behavior: "smooth", top: 0 });
}

function PveReadyBanner({ onJump, pinned }: { onJump: () => void; pinned: boolean }) {
  return (
    <div className={`pve-ready-banner ${pinned ? "pve-ready-banner-pinned" : ""}`} role="status" aria-live="polite">
      <span>PVE 御魂数据已计算完毕</span>
      <button onClick={onJump} type="button">立即跳转</button>
    </div>
  );
}

function scrollToPvePanel() {
  document.getElementById("pve")?.scrollIntoView({ behavior: "smooth", block: "start" });
}

function countTrue17Landmarks(groups: ReportResponse["report_view"]["yuhun"]["full_speed_summary"]) {
  const result = { head: 0, tail: 0, foot: 0 };
  const keyByLabel: Record<string, keyof typeof result> = { 头: "head", 尾: "tail", 脚: "foot" };
  for (const group of groups) {
    for (const item of group.items) {
      const key = item.landmark_label ? keyByLabel[item.landmark_label] : undefined;
      if (key && item.speed > 17) result[key] += 1;
    }
  }
  return result;
}

function LoadProgress({ active, stage }: { active: boolean; stage: LoadStage }) {
  if (!active || stage === "idle") return null;
  const meta = loadStageMeta[stage];
  return (
    <div className="load-progress" role="status" aria-live="polite">
      <div>
        <strong>{meta.label}</strong>
        <span>{meta.detail}</span>
      </div>
      <i>
        <b style={{ width: `${meta.percent}%` }} />
      </i>
    </div>
  );
}
