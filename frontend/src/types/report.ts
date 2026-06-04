export type CountItem = { key?: string; label: string; count: number; value?: string | number; source?: string };
export type SpecialSkinCard = { id: string; name?: string; count: number; source: string };
export type AssetCategory = {
  key: string;
  label: string;
  item_count: number;
  non_zero_count: number;
  items: CountItem[];
};

export type SpeedTierItem = {
  uuid: string;
  name: string;
  position_name: string;
  speed: number;
};
export type SpeedTier = { rank: number; total_speed: number; items: SpeedTierItem[] };
export type SpeedTierGroup = { tiers: SpeedTier[] };

export type FullSpeedGroup = {
  position: string;
  count: number;
  items: { name: string; speed: number; landmark_label?: string }[];
};

export type YuhunScoreHighlight = {
  name: string;
  value: number;
  score: number;
};

export type YuhunScoreItem = {
  uuid?: string;
  name?: string;
  position_name?: string;
  level?: number;
  stars?: number;
  main_attribute_name?: string;
  score: number;
  highlights: YuhunScoreHighlight[];
};

export type YuhunScoreCategory = {
  key: string;
  label: string;
  description: string;
  item_count: number;
  average_score: number;
  best_score: number;
  display_items: YuhunScoreItem[];
};

export type YuhunScoreSummary = {
  model_version: string;
  candidate_count: number;
  categories: YuhunScoreCategory[];
};

export type DrawPower = {
  goyu_draws?: number;
  mystery_amulet?: number;
  ar_amulet?: number;
  total?: number;
};

export type ReportPerformance = {
  cache_hit?: boolean;
  cache_age_ms?: number;
  total_ms?: number;
  fetch_listing_ms?: number;
  fetch_detail_location_ms?: number;
  fetch_detail_json_ms?: number;
  fetch_detail_fallback_ms?: number;
  analyze_role_ms?: number;
  analyze_yuhun_ms?: number;
  summarize_listing_ms?: number;
  present_report_ms?: number;
};

export type YinyangshuSkill = {
  skill_id: number;
  name?: string | null;
  level: number;
  skill_kind?: string | null;
  passive?: boolean;
};

export type YinyangshuProgressItem = {
  uid?: string;
  id?: string;
  hero_id?: number;
  name?: string;
  level?: number;
  max_level?: number;
  skill_count?: number;
  min_skill_level?: number;
  max_skill_level?: number;
  total_skill_level?: number;
  selected_skills?: number[];
  skill_summary?: string;
  skills?: YinyangshuSkill[];
};

export type HunlingMark = {
  id: number;
  name?: string;
  description?: string;
};

export type HunlingItem = {
  uid?: string;
  id?: string | number;
  name?: string;
  onmyoji?: string;
  star?: number;
  lv?: number;
  shiny?: boolean;
  description?: string;
  marks_detail?: HunlingMark[];
};

export type ReportView = {
  schema_version: string;
  overview: {
    name?: string;
    level?: number;
    origin_server_name?: string;
    sign_days?: number;
    listing?: {
      highlights?: string[];
      basic_attrs?: string[];
      price?: number | string;
      current_price?: number | string;
      current_price_yuan?: number;
      current_price_text?: string;
      origin_price?: number | string;
      origin_price_text?: string;
      price_drop_amount?: number | string;
      price_drop_amount_text?: string;
      price_choices?: { price?: number | string; price_text?: string; type?: string; label?: string }[];
      has_bargain?: boolean | null;
      bargain_count?: number;
      bargain_range?: string[];
      bargain_range_text?: string;
      last_accept_price?: number | string;
      last_accept_price_text?: string;
      has_price_drop?: boolean | null;
      selling_time_ago_desc?: string;
      listing_time?: number | string;
      fair_show_end_time?: number | string;
      pass_fair_show?: number | boolean | null;
      publicity_status?: number | string;
      is_publicity?: boolean | null;
      status?: string;
      status_code?: number | string;
      performance?: ReportPerformance;
    };
  };
  assets: { items: CountItem[]; categories?: AssetCategory[]; draw_power?: DrawPower };
  heroes: {
    unit_count: number;
    unique_owned_count: number;
    full_skill_unit_count: number;
    six_star_unit_count: number;
    uncollected_ticket_count: number;
    by_rarity: Record<string, number>;
    gallery: Record<string, { got: number; total: number; complete: boolean }>;
    missing_count: number;
    synthesizable_missing_count: number;
    missing_items: {
      hero_id: number;
      name?: string;
      rarity: string;
      fragment_count: number;
      synthesis_threshold?: number;
      can_synthesize: boolean;
    }[];
    yuxing_damo_count: number;
  };
  skins: {
    owned_count: number;
    comparable_owned_count: number;
    catalog_count: number;
    missing_count: number;
    complete: boolean;
    collection_skin_count: number;
    fengzidu: number;
    categories: {
      key: string;
      label: string;
      owned_count: number;
      catalog_count: number;
      missing_count: number;
      complete: boolean;
      display_mode: "missing" | "owned";
      display_items: { id: string; name?: string }[];
      remaining_count: number;
      owned?: { id: string; name?: string }[];
      missing?: { id: string; name?: string }[];
    }[];
    special_skin_cards: SpecialSkinCard[];
  };
  hunlings: {
    count: number;
    six_star_count: number;
    level_20_count: number;
    shiny_count: number;
    by_onmyoji: Record<string, number>;
    items: HunlingItem[];
  };
  frames: { owned_count: number; valuable: { id: string; name: string; count: number }[] };
  honors?: {
    count: number;
    valuable_count: number;
    valuable: { id: string; name?: string; description?: string; level?: number; is_valuable?: boolean }[];
  };
  yinyangshu: {
    available?: boolean;
    owned_count: number;
    onmyoji_count?: number;
    max_level_count?: number;
    average_skill_level?: number | null;
    complete: boolean;
    catalog_available: boolean;
    detailed_progression_available: boolean;
    display_mode: "progression" | "owned";
    display_items: YinyangshuProgressItem[];
    remaining_count: number;
    items?: YinyangshuProgressItem[];
    theme_owned_count?: number;
  };
  yuhun: {
    summary: { public_detail_count?: number; level_15_count?: number };
    full_speed_count: number;
    landmark_counts?: { head?: number; tail?: number; foot?: number };
    full_speed_summary: FullSpeedGroup[];
    score_summary?: YuhunScoreSummary;
    default_speed_tiers: SpeedTierGroup;
    warnings: string[];
  };
  pve?: PveData;
  speed_model?: SpeedModel;
};

export type ReportResponse = {
  item_id: string;
  server_id?: string;
  detail_version?: string;
  partial?: boolean;
  report_view: ReportView;
};

export type RenderedYzgItem = {
  name?: string;
};

export type RenderedKvItem = {
  label?: string;
  value?: string;
  title?: string;
};

export type RenderedSummary = {
  schema_version: string;
  title?: string;
  captured_at?: string;
  saved?: { file?: string };
  yzg: {
    found: boolean;
    enabled: boolean;
    statusText?: string;
    contents: string[];
    items: RenderedYzgItem[];
  };
  kv_lists: {
    count: number;
    item_count: number;
    items: RenderedKvItem[];
    lists: {
      index: number;
      title?: string;
      items: RenderedKvItem[];
    }[];
  };
};

export type SpeedModelItem = {
  uuid: string;
  name: string;
  position: number;
  position_name: string;
  stars: number;
  level: number;
  speed: number;
  main_attribute_name?: string;
};
export type SpeedModel = { model_version: string; items: SpeedModelItem[]; suits: string[] };

export type YuhunItem = {
  uuid: string;
  name: string;
  position_name: string;
  stars: number;
  level: number;
  attributes_map: Record<string, number>;
};
export type YuhunItemsPayload = {
  page: number;
  page_size: number;
  total: number;
  items: YuhunItem[];
};

export type PveItem = {
  uuid: string;
  name: string;
  position: number;
  position_name: string;
  attributes?: { name: string; value: string; number: number }[];
  main_attribute?: { name: string; value: string; number: number };
  sub_attributes: { name: string; value: string; number: number }[];
  inherent_attribute?: { name: string; value: string; number: number };
};
export type PveBuild = {
  suit: string;
  boss_suit: string;
  available: boolean;
  panel?: number;
  base_attack?: number;
  bonus_attack?: number;
  total_attack?: number;
  speed?: number;
  crit_rate?: number;
  crit_damage?: number;
  items?: PveItem[];
};
export type PveProfile = {
  key: string;
  label: string;
  hero: {
    name: string;
    level: number;
    stars: number;
    base_attack: number;
    base_speed: number;
    base_crit_rate: number;
    base_crit_damage: number;
  };
  speed_requirement?: number;
  output_suits: string[];
  boss_suits: string[];
  build_count: number;
  candidate_item_count?: number;
  available_build_count: number;
  average_panel?: number;
  best_build?: PveBuild;
  builds: PveBuild[];
};
export type PveData = {
  metric: string;
  scope: string;
  crit_requirement: number;
  indexed_item_count?: number;
  profiles: PveProfile[];
};
