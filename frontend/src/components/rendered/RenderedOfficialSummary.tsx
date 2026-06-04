import { Sparkles, Zap } from "lucide-react";
import type { RenderedSummary, ReportView } from "../../types/report";

export function RenderedOfficialSummary({
  data,
  loading,
  error,
  landmarks,
  fullSpeedGroups,
}: {
  data?: RenderedSummary;
  loading?: boolean;
  error?: string;
  landmarks?: ReportView["yuhun"]["landmark_counts"];
  fullSpeedGroups?: ReportView["yuhun"]["full_speed_summary"];
}) {
  const landmarkText = `${landmarks?.head ?? 0} / ${landmarks?.tail ?? 0} / ${landmarks?.foot ?? 0}`;
  const fastLandmarks = (fullSpeedGroups ?? [])
    .flatMap((group) =>
      group.items
        .filter((item) => item.landmark_label && item.speed > 17)
        .map((item) => ({ ...item, position: group.position })),
    )
    .sort((left, right) => right.speed - left.speed);
  const landmarkCard = (
    <article className="inner-card rendered-save-card">
      <div className="highlight-card-heading rendered-card-heading-action">
        <span>
          <Zap className="h-4 w-4" />
          头 / 尾 / 脚
        </span>
        <a href="#yuhun">满速御魂详情</a>
      </div>
      <strong>{landmarkText}</strong>
      <p>标红展示大于 17.00 速度的头、尾、脚。</p>
      <div className="rendered-stat-grid">
        <span>
          头 <b>{landmarks?.head ?? 0}</b>
        </span>
        <span>
          尾 <b>{landmarks?.tail ?? 0}</b>
        </span>
        <span>
          脚 <b>{landmarks?.foot ?? 0}</b>
        </span>
      </div>
      <div className="rendered-fast-landmarks">
        {fastLandmarks.length ? (
          fastLandmarks.map((item, index) => (
            <span key={`${item.position}-${item.name}-${item.speed}-${index}`}>
              <b>{item.landmark_label}</b>
              {item.position} · {item.name}
              <em>+{item.speed.toFixed(2)}</em>
            </span>
          ))
        ) : (
          <small>暂无大于 17.00 的头 / 尾 / 脚。</small>
        )}
      </div>
    </article>
  );

  if (error && !data) {
    return (
      <div className="rendered-dashboard">
        {landmarkCard}
        <p className="error-box">{error}</p>
      </div>
    );
  }
  if (!data) {
    return (
      <div className="rendered-dashboard">
        {landmarkCard}
      </div>
    );
  }

  const yzg = data.yzg;
  const showYzgCard = Boolean(yzg.enabled);
  const kvItems = data.kv_lists.items ?? [];

  return (
    <div className="rendered-dashboard">
      {landmarkCard}

      {showYzgCard ? (
        <article className="inner-card rendered-hero-card">
          <div className="highlight-card-heading">
            <Sparkles className="h-4 w-4" />
            <span>曜之阁</span>
          </div>
          <strong>已开启</strong>
          <p>{yzg.statusText || "曜之阁已开启。"}</p>
          <div className="rendered-chip-grid rendered-yzg-all">
            {(yzg.contents ?? []).map((name) => (
              <span key={name}>{name}</span>
            ))}
          </div>
        </article>
      ) : null}

      <article className="inner-card rendered-kv-card">
        <div className="highlight-card-heading">
          <Sparkles className="h-4 w-4" />
          <span>账号亮点</span>
        </div>
        {kvItems.length ? (
          <div className="rendered-kv-grid">
            {kvItems.map((item, index) => (
              <div key={`${item.title ?? "kv"}-${item.label}-${index}`}>
                <span>{item.title || "官网指标"}</span>
                <strong>{item.label}</strong>
                {item.value && item.value !== item.label && <b>{item.value}</b>}
              </div>
            ))}
          </div>
        ) : (
          <p className="quiet">没有抓到账号亮点内容。</p>
        )}
      </article>
    </div>
  );
}
