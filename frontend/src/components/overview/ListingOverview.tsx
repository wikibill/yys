import { type ReactNode } from "react";
import { Clock3, ExternalLink, HandCoins, TrendingDown } from "lucide-react";
import { SummaryCardGrid } from "../common/SummaryCardGrid";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Panel, PanelHeader } from "../ui/Panel";
import { formatBool } from "../../lib/format";
import type { ReportView } from "../../types/report";

type Overview = ReportView["overview"];

export function ListingOverview({ overview, listingUrl }: { overview: Overview; listingUrl?: string }) {
  const listing = overview.listing;
  const priceValue = listing?.current_price_text ?? listing?.current_price ?? listing?.price;
  const bargainRangeText =
    listing?.bargain_range_text ??
    (listing?.has_bargain ? "当前价格 80% 至 当前价格 - 1" : formatListValue(listing?.bargain_range));
  const priceDropText = listing?.price_drop_amount_text
    ? `降 ${listing.price_drop_amount_text}`
    : formatBool(listing?.has_price_drop, "有降价", "未降价");

  return (
    <div className="overview-dashboard">
      <Panel className="overview-price-panel">
        <PanelHeader
          title="交易状态"
          subtitle="展示公开商品价格、还价范围、降价、公示期与上架信息。"
          action={
            <Badge tone={listing?.is_publicity ? "danger" : "success"}>
              {listing?.publicity_status ?? formatBool(listing?.is_publicity, "公示期", "非公示期")}
            </Badge>
          }
        />
        <div className="price-hero">
          <span>当前价格</span>
          <strong>{priceValue ?? "-"}</strong>
          <p>
            {listing?.status ?? "暂无商品状态"} · {listing?.selling_time_ago_desc ?? listing?.listing_time ?? "暂无上架时间"}
          </p>
        </div>
        <div className="listing-status-grid">
          <StatusPill
            icon={<HandCoins className="h-4 w-4" />}
            label="还价"
            value={formatBool(listing?.has_bargain, "已开启", "未开启")}
            tone={listing?.has_bargain ? "success" : "muted"}
          />
          <StatusPill
            icon={<TrendingDown className="h-4 w-4" />}
            label="降价"
            value={priceDropText}
            tone={listing?.has_price_drop ? "danger" : "muted"}
          />
          <StatusPill
            icon={<Clock3 className="h-4 w-4" />}
            label="公示结束"
            value={listing?.fair_show_end_time ?? "-"}
            tone="muted"
          />
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button onClick={() => openOfficialListing(listingUrl)} tone="secondary">
            <ExternalLink className="h-4 w-4" />
            打开官方页面
          </Button>
        </div>
      </Panel>

      <Panel>
        <PanelHeader title="账号资料" subtitle="用于快速确认角色基础信息。" />
        <SummaryCardGrid
          items={[
            { label: "等级", value: overview.level, accent: "muted" },
            { label: "服务器", value: overview.origin_server_name, accent: "muted" },
            { label: "签到天数", value: overview.sign_days, accent: "warm" },
            { label: "商品状态", value: listing?.status, accent: "muted" },
            { label: "还价人数", value: listing?.bargain_count, accent: "success" },
            { label: "还价范围", value: bargainRangeText, accent: "price" },
            { label: "降价金额", value: listing?.price_drop_amount_text ?? "-", accent: "risk" },
          ]}
        />
      </Panel>
    </div>
  );
}

function StatusPill({
  icon,
  label,
  tone,
  value,
}: {
  icon: ReactNode;
  label: string;
  tone: "success" | "danger" | "muted";
  value: string | number | undefined | null;
}) {
  return (
    <div className={`status-pill status-pill-${tone}`}>
      {icon}
      <span>{label}</span>
      <b>{value ?? "-"}</b>
    </div>
  );
}

function formatListValue(value: unknown) {
  if (value === undefined || value === null || value === "") return "-";
  if (Array.isArray(value)) return value.length ? value.join(" - ") : "-";
  return value as string | number;
}

function openOfficialListing(url: string | undefined) {
  if (!url) return;
  window.open(url, "_blank", "noopener,noreferrer");
}
