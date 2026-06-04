export function displayValue(value: string | number | null | undefined) {
  if (value === undefined || value === null || value === "") return "-";
  return value;
}

export function formatBool(value: boolean | null | undefined, yes: string, no: string) {
  if (value === undefined || value === null) return "-";
  return value ? yes : no;
}

export function formatNumber(value?: number | null) {
  if (value === undefined || value === null || Number.isNaN(value)) return "-";
  return value.toLocaleString("zh-CN", { maximumFractionDigits: 2 });
}

export function formatDurationMs(value?: number | null) {
  if (value === undefined || value === null || Number.isNaN(value)) return "-";
  if (value < 1000) return `${value.toLocaleString("zh-CN", { maximumFractionDigits: 2 })} ms`;
  return `${(value / 1000).toLocaleString("zh-CN", { maximumFractionDigits: 2 })} s`;
}

export function formatYuan(value?: number | null) {
  if (value === undefined || value === null || Number.isNaN(value)) return "-";
  return `¥${value.toLocaleString("zh-CN", { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
}
