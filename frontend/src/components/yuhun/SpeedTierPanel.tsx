import { useEffect, useMemo, useRef, useState } from "react";
import { fetchSpeedModel } from "../../api/client";
import type { SpeedModel, SpeedTierGroup } from "../../types/report";
import { Button } from "../ui/Button";

const SPEED_CLIENT_MODEL_VERSION = "speed-client-model:v2";
const speedModelCache = new Map<string, SpeedModel>();

type WorkerResult = {
  id: number;
  result?: SpeedTierGroup;
  error?: string;
  cancelled?: boolean;
  progress?: { current: number; total: number };
};

export function SpeedTierPanel({
  initial,
  model: initialModel,
  url,
}: {
  initial: SpeedTierGroup;
  model?: SpeedModel;
  url: string;
}) {
  const [category, setCategory] = useState("scattered");
  const [tierCount, setTierCount] = useState(3);
  const [suit, setSuit] = useState("");
  const [model, setModel] = useState<SpeedModel | undefined>(initialModel);
  const [tiers, setTiers] = useState(initial);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState<{ current: number; total: number }>();
  const activeJobId = useRef<number | null>(null);
  const worker = useMemo(() => new Worker(new URL("../../workers/speed.worker.ts", import.meta.url), { type: "module" }), []);

  async function loadModel() {
    if (model) return model;
    const cached = speedModelCache.get(url);
    if (cached?.model_version === SPEED_CLIENT_MODEL_VERSION) {
      setModel(cached);
      return cached;
    }
    const response = await fetchSpeedModel(url);
    if (response.model_version !== SPEED_CLIENT_MODEL_VERSION) {
      throw new Error(`速度模型版本不匹配：${response.model_version || "unknown"}`);
    }
    speedModelCache.set(url, response);
    setModel(response);
    return response;
  }

  useEffect(() => {
    setModel(initialModel);
    setSuit("");
    setTiers(initial);
    setError("");
    setProgress(undefined);
    activeJobId.current = null;
  }, [initial, initialModel, url]);

  useEffect(() => {
    if (category === "suit" && !model) {
      void loadModel().catch((reason) => {
        setError(reason instanceof Error ? reason.message : "速度模型加载失败");
      });
    }
  }, [category, model]);

  useEffect(() => () => worker.terminate(), [worker]);

  async function calculate() {
    cancelActiveJob();
    setLoading(true);
    setError("");
    setProgress({ current: 0, total: tierCount });
    const id = Date.now();
    activeJobId.current = id;
    try {
      const currentModel = await loadModel();
      if (activeJobId.current !== id) return;
      worker.onmessage = (event: MessageEvent<WorkerResult>) => {
        if (event.data.id !== id) return;
        if (event.data.progress) {
          setProgress(event.data.progress);
          return;
        }
        if (event.data.cancelled) {
          setLoading(false);
          setProgress(undefined);
          activeJobId.current = null;
          return;
        }
        if (event.data.error || !event.data.result) {
          setError(event.data.error || "速度梯队计算失败");
        } else {
          setTiers(event.data.result);
        }
        setLoading(false);
        setProgress(undefined);
        activeJobId.current = null;
      };
      worker.postMessage({
        type: "calculate",
        id,
        modelVersion: currentModel.model_version,
        items: currentModel.items,
        category,
        suit,
        tierCount,
      });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "速度模型加载失败");
      setLoading(false);
      setProgress(undefined);
      activeJobId.current = null;
    }
  }

  function cancelActiveJob() {
    if (activeJobId.current === null) return;
    worker.postMessage({ type: "cancel", id: activeJobId.current });
    activeJobId.current = null;
  }

  function cancelCalculation() {
    cancelActiveJob();
    setLoading(false);
    setProgress(undefined);
  }

  const columnCount = Math.max(1, tiers.tiers.length);
  return (
    <>
      <div className="selector-row">
        <select value={category} onChange={(event) => setCategory(event.target.value)}>
          <option value="scattered">散件</option>
          <option value="effect_hit">效果命中</option>
          <option value="effect_resist">效果抵抗</option>
          <option value="suit">指定套装</option>
        </select>
        {category === "suit" && (
          <select value={suit} onChange={(event) => setSuit(event.target.value)}>
            <option value="">选择套装</option>
            {(model?.suits ?? []).map((name) => <option key={name}>{name}</option>)}
          </select>
        )}
        <select value={tierCount} onChange={(event) => setTierCount(Number(event.target.value))}>
          {[1, 2, 3, 4, 5, 6].map((value) => <option key={value} value={value}>{value} 梯队</option>)}
        </select>
        <Button disabled={loading || (category === "suit" && !suit)} loading={loading} onClick={calculate}>
          本地计算
        </Button>
        {loading && (
          <Button onClick={cancelCalculation} tone="ghost">
            取消
          </Button>
        )}
      </div>
      {progress && (
        <div className="speed-progress">
          <span>本地计算进度：{progress.current} / {progress.total} 梯队</span>
          <div><i style={{ width: `${Math.min(100, (progress.current / Math.max(1, progress.total)) * 100)}%` }} /></div>
        </div>
      )}
      {error && <p className="error-box">{error}</p>}
      <div className="tier-grid" style={{ gridTemplateColumns: `repeat(${columnCount}, minmax(0, 1fr))` }}>
        {tiers.tiers.map((tier) => (
          <article className="inner-card" key={tier.rank}>
            <h3>{tier.rank} 速 <em>{tier.total_speed}</em></h3>
            {tier.items.map((item) => (
              <div className="progress-row" key={item.uuid}>
                <b>{item.position_name}</b>
                <span>{item.name}</span>
                <em>{item.speed.toFixed(2)}</em>
              </div>
            ))}
          </article>
        ))}
      </div>
    </>
  );
}
