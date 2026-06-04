import { FileJson, Sparkles, Zap } from "lucide-react";
import type { RenderedSummary, ReportView } from "../../types/report";

export function RenderedOfficialSummary({
  data,
  loading,
  error,
  landmarks,
}: {
  data?: RenderedSummary;
  loading?: boolean;
  error?: string;
  landmarks?: ReportView["yuhun"]["landmark_counts"];
}) {
  const landmarkText = `${landmarks?.head ?? 0} / ${landmarks?.tail ?? 0} / ${landmarks?.foot ?? 0}`;
  const landmarkCard = (
    <article className="inner-card rendered-save-card">
      <div className="rendered-card-title">
        <Zap className="h-4 w-4" />
        <span>头 / 尾 / 脚</span>
      </div>
      <strong>{landmarkText}</strong>
      <p>只保留头、尾、脚这组关键速度纸标，并入账号亮点看板展示。</p>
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
    </article>
  );

  if (loading && !data) {
    return (
      <div className="rendered-dashboard">
        {landmarkCard}
        <div className="rendered-loading">
          <strong>正在读取账号亮点</strong>
          <span>页面会自动切到资产页签，抓取曜之阁和账号亮点指标。</span>
        </div>
      </div>
    );
  }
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
        <p className="quiet">等待输入商品链接后抓取账号亮点。</p>
      </div>
    );
  }

  const yzg = data.yzg;
  const kvItems = data.kv_lists.items ?? [];

  return (
    <div className="rendered-dashboard">
      {landmarkCard}

      <article className="inner-card rendered-hero-card">
        <div className="rendered-card-title">
          <Sparkles className="h-4 w-4" />
          <span>曜之阁</span>
        </div>
        <strong>{yzg.enabled ? "已开启" : yzg.found ? "未开启" : "未找到"}</strong>
        <p>{yzg.statusText || "官网渲染页未返回曜之阁状态。"}</p>
        {yzg.enabled && (
          <div className="rendered-chip-grid rendered-yzg-all">
            {(yzg.contents ?? []).map((name) => (
              <span key={name}>{name}</span>
            ))}
          </div>
        )}
      </article>

      <article className="inner-card rendered-save-card">
        <div className="rendered-card-title">
          <FileJson className="h-4 w-4" />
          <span>亮点统计</span>
        </div>
        <strong>{data.kv_lists.item_count}</strong>
        <p>{data.saved?.file ? `JSON 已保存：${data.saved.file}` : "后端已返回账号亮点数据。"}</p>
        <div className="rendered-stat-grid">
          <span>
            kv 列表 <b>{data.kv_lists.count}</b>
          </span>
          <span>
            kv 条目 <b>{data.kv_lists.item_count}</b>
          </span>
          <span>
            曜之阁 <b>{yzg.contents?.length ?? 0}</b>
          </span>
        </div>
      </article>

      <article className="inner-card rendered-kv-card">
        <div className="rendered-card-title">
          <FileJson className="h-4 w-4" />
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
