import type { SpeedModelItem, SpeedTier, SpeedTierGroup } from "../types/report";

export const SPEED_CLIENT_MODEL_VERSION = "speed-client-model:v2";

type CalculateRequest = {
  type: "calculate";
  id: number;
  modelVersion: string;
  items: SpeedModelItem[];
  category: string;
  suit?: string;
  tierCount: number;
};
type CancelRequest = { type: "cancel"; id: number };
type Request = CalculateRequest | CancelRequest;
const positions = [1, 2, 3, 4, 5, 6];
let activeJobId: number | null = null;

self.onmessage = (event: MessageEvent<Request>) => {
  if (event.data.type === "cancel") {
    if (activeJobId === event.data.id) {
      activeJobId = null;
      self.postMessage({ id: event.data.id, cancelled: true });
    }
    return;
  }
  void calculate(event.data);
};

async function calculate(request: CalculateRequest) {
  const { id, modelVersion, items, category, suit, tierCount } = request;
  activeJobId = id;
  if (modelVersion !== SPEED_CLIENT_MODEL_VERSION) {
    self.postMessage({ id, error: `速度模型版本不匹配：${modelVersion || "unknown"}` });
    activeJobId = null;
    return;
  }
  let remaining = [...items];
  const tiers: SpeedTier[] = [];
  for (let rank = 1; rank <= tierCount; rank++) {
    if (activeJobId !== id) return;
    self.postMessage({ id, progress: { current: rank - 1, total: tierCount } });
    const tier = bestLineup(remaining, category, suit);
    if (!tier) break;
    tiers.push({ ...tier, rank });
    const removed = new Set(tier.items.map((item) => item.uuid));
    remaining = remaining.filter((item) => !removed.has(item.uuid));
    self.postMessage({ id, progress: { current: rank, total: tierCount } });
    await nextTask();
  }
  if (activeJobId !== id) return;
  activeJobId = null;
  self.postMessage({ id, result: { tiers } satisfies SpeedTierGroup });
}

function bestLineup(items: SpeedModelItem[], category: string, suit?: string): Omit<SpeedTier, "rank"> | undefined {
  const { bestByPosition, suitByPosition } = bestPositions(items, category, suit);
  let candidates: SpeedModelItem[][] = [];
  if (category === "suit" && suit) {
    candidates = combinations(positions, 4).map((required) => positions.map((position) => required.includes(position) ? suitByPosition.get(position)! : bestByPosition.get(position)!));
  } else {
    candidates = [positions.map((position) => bestByPosition.get(position)!)];
  }
  const complete = candidates.filter((items) => items.every(Boolean));
  return complete.map((items) => ({ total_speed: round(items.reduce((sum, item) => sum + item.speed, 0)), items }))
    .sort((left, right) => right.total_speed - left.total_speed)[0];
}

function bestPositions(items: SpeedModelItem[], category: string, suit?: string) {
  const bestByPosition = new Map<number, SpeedModelItem>();
  const suitByPosition = new Map<number, SpeedModelItem>();
  for (const item of items) {
    if (!isValidForCategory(item, category)) continue;
    if (!bestByPosition.has(item.position) || isBetterSpeedItem(item, bestByPosition.get(item.position)!)) {
      bestByPosition.set(item.position, item);
    }
    if (suit && item.name === suit && (!suitByPosition.has(item.position) || isBetterSpeedItem(item, suitByPosition.get(item.position)!))) {
      suitByPosition.set(item.position, item);
    }
  }
  return { bestByPosition, suitByPosition };
}

function isValidForCategory(item: SpeedModelItem, category: string) {
  return (category !== "effect_hit" || item.position !== 4 || item.main_attribute_name === "效果命中")
    && (category !== "effect_resist" || item.position !== 4 || item.main_attribute_name === "效果抵抗");
}

function isBetterSpeedItem(left: SpeedModelItem, right: SpeedModelItem) {
  return speedSortKey(left).localeCompare(speedSortKey(right)) > 0;
}

function speedSortKey(item: SpeedModelItem) {
  return [
    item.speed.toFixed(6).padStart(16, "0"),
    String(item.stars).padStart(2, "0"),
    String(item.level).padStart(2, "0"),
    item.uuid,
  ].join("|");
}
function combinations(values: number[], size: number): number[][] {
  if (!size) return [[]];
  return values.flatMap((value, index) => combinations(values.slice(index + 1), size - 1).map((rest) => [value, ...rest]));
}
const round = (value: number) => Math.round((value + Number.EPSILON) * 100) / 100;
const nextTask = () => new Promise((resolve) => setTimeout(resolve, 0));
