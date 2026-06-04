import type { PveData, RenderedSummary, ReportResponse, SpeedModel } from "../types/report";

async function post<T>(path: string, payload: Record<string, unknown>): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "请求失败");
  return data as T;
}

export const fetchReport = (url: string) => post<ReportResponse>("/api/report", { url });
export const fetchQuickReport = (url: string) => post<ReportResponse>("/api/report/quick", { url });
export const fetchAiContext = (url: string) => post<unknown>("/api/report/ai-context", { url });
export const fetchRenderedSummary = (url: string) => post<RenderedSummary>("/api/rendered-summary", { url });
export const fetchPveData = (url: string) => post<PveData>("/api/report/pve-data", { url });
export const fetchSpeedModel = (url: string) => post<SpeedModel>("/api/report/speed-model", { url });
