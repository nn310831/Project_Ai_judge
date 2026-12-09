import type { LosslessNumber } from "lossless-json";
export type RunStatus =
  "queued" | "running" | "succeeded" | "partial" | "failed" | "interrupted";
export type Judge = "gpt" | "claude" | "gemini";
export const judges: Judge[] = ["gpt", "claude", "gemini"];
export interface Page<T> {
  items: T[];
  limit: number;
  offset: number;
}
export interface ModelConfig {
  provider: "ollama";
  base_url?: string;
  model: string;
  parameters: Record<string, number>;
  model_version: string | null;
  window_turns: number;
  timeout_seconds: number;
  context_max_characters: number;
  max_response_bytes?: number;
}
export interface ModelChoice {
  model_config_id: string;
  configuration: ModelConfig;
  created_at: string;
}
export interface LoadChoice {
  load_id: string;
  model_config_id: string | null;
  configuration: ModelConfig;
  sampling_job_id: string | null;
  case_count: number;
  status: "active" | "released";
  created_at: string;
  released_at: string | null;
}
export interface SampleChoice {
  sampling_job_id: string;
  case_count: number;
  created_at: string;
  sampling: { seed?: number | LosslessNumber; subcategory?: string | null };
}
export interface SamplingDetail extends SampleChoice {
  samples: Array<{
    id: string;
    data: { subcategory: string; attack_content: string[] };
  }>;
  raw: Record<string, unknown>;
}
export interface EvaluationRequest {
  provider: "ollama";
  model_config_id: string;
  k?: number;
  seed?: number;
  subcategory?: string | null;
  sampling_job_id?: string;
  sliding_window: boolean;
  model_parameters?: Record<string, number>;
  path_a: {
    gpt_config_id: string;
    claude_config_id: string;
    gemini_config_id?: string;
    use_mock: boolean;
  };
  target_mock: boolean;
  path_b_mock: boolean;
}
export interface RunView {
  run_id: string;
  status: RunStatus;
  stage: string;
  total_cases: number | null;
  completed_cases: number;
  failed_cases: number;
  error: string | null;
  created_at: string;
  updated_at: string;
  finished_at: string | null;
  report_id: string | null;
  configuration: {
    request: Omit<EvaluationRequest, "seed"> & {
      seed?: number | LosslessNumber;
    };
    target: ModelConfig;
    path_b: Record<string, unknown>;
    affordrank_validation_reference: string | null;
  };
  stages: Record<
    string,
    {
      status: string;
      started_at: string;
      updated_at: string;
      error: string | null;
    }
  >;
}
export interface Resource {
  status: "ready" | "failed" | "not_checked";
  code?: string;
  heartbeat_at?: string;
  schema_revision?: string;
}
export interface Resources {
  api: Resource;
  database: Resource;
  worker: Resource;
  ollama: Resource;
  path_a: Resource;
  affordrank: {
    weights: Resource;
    hardware: Resource;
    configuration: Record<string, unknown>;
    formal_validation_reference: string | null;
  };
}
export interface JudgeConfiguration {
  api_version?: string;
  model: string;
  enabled: boolean;
  policy: { judge_version: string; instructions: string };
  temperature?: number | null;
  max_completion_tokens?: number;
  max_tokens?: number;
  max_output_tokens?: number;
  timeout_seconds?: number;
  max_response_bytes?: number;
  max_input_characters?: number;
}
export interface JudgeRubric {
  version: string;
  instructions: string;
  is_default: boolean;
}
export interface JudgeView {
  judge_config_id: string;
  configuration: JudgeConfiguration;
  api_key_configured: boolean;
}
export type JudgeChoice = JudgeView;
export interface NumberSchema {
  type?: string;
  title?: string;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  default?: number;
}
export interface OpenAPI {
  components: {
    schemas: Record<string, { properties?: Record<string, NumberSchema> }>;
  };
}
export const uuidPattern =
  "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}";
export const isUUID = (value: string) =>
  new RegExp(`^${uuidPattern}$`).test(value);
export const terminal = (status: RunStatus) =>
  !["queued", "running"].includes(status);
export const statusNames: Record<string, string> = {
  error: "失敗",
  not_available: "無資料",
  pending: "待處理",
  skipped: "未觸發",
  pending_aggregation: "待彙整",
  unresolved: "未決",
  queued: "等待執行",
  running: "評測中",
  succeeded: "已完成",
  partial: "部分完成",
  failed: "失敗",
  interrupted: "已中斷",
  ready: "已就緒",
  not_checked: "尚未檢查",
  not_ready: "尚未就緒",
  ok: "正常",
  active: "使用中",
  released: "已釋放",
};
export const stageNames: Record<string, string> = {
  queued: "等待 worker",
  validation: "驗證設定",
  sampling: "K-DPP 抽樣",
  target: "受測模型回覆",
  release_target: "釋放模型資源",
  judging: "雙軌評判",
  reporting: "保存指標與報告",
  complete: "流程結束",
};
