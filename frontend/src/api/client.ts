import { parseResponse } from "./json";
export class ApiError extends Error {
  constructor(
    public code: string,
    public status = 0,
    public details: unknown[] = [],
  ) {
    super(code);
  }
}
// These responses are emitted by the existing start API before enqueueing.
// Generic gateway errors, timeouts and storage errors remain ambiguous.
export function definitelyRejected(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  if ([401, 403, 404, 422].includes(error.status))
    return error.code !== "invalid_response" && !error.code.startsWith("http_");
  return (
    error.status === 503 &&
    ([
      "affordrank_model_not_found",
      "affordrank_model_incomplete",
      "target_api_not_configured",
    ].includes(error.code) ||
      /^(gpt|claude|gemini)_(not_configured|config_permissions_invalid|config_storage_unavailable)$/.test(
        error.code,
      ) ||
      /^invalid_saved_(gpt|claude|gemini)_config$/.test(error.code))
  );
}
export const errorText = (error: unknown): string => {
  const code = error instanceof ApiError ? error.code : "unexpected_error";
  const messages: Record<string, string> = {
    draft_storage_unavailable:
      "無法保存待確認任務 ID，尚未提交。請允許此本地頁面使用 sessionStorage 後重試。",
    unauthorized: "授權未通過，請至設定重新輸入管理 token。",
    desktop_backend_not_ready: "桌面後端尚未就緒，請檢查本機啟動設定。",
    desktop_settings_invalid:
      "部署設定格式不正確，請檢查連線 URL、絕對路徑與精度。",
    desktop_shutting_down: "軟體正在關閉，未接受新的操作。",
    missing_token: "請先至設定連接本地 API。",
    timeout: "連線逾時。請查詢原任務，避免重複提交。",
    network_error: "無法連接後端，請確認 API 已啟動後重試。",
    evaluation_case_not_found:
      "這個任務找不到指定案例，請核對 run_id 與案例 ID。",
    invalid_risk_range: "最低風險不能大於最高風險，請修正篩選範圍。",
    evaluation_not_found: "找不到這筆評測，請核對任務 ID。",
    model_config_not_found: "找不到受測模型設定，請重新選取。",
    model_config_in_use: "此模型設定仍被既有 load 使用，暫時無法刪除。",
    load_in_use: "此 load 仍被等待執行或評測中的測試使用，暫時無法釋放。",
    load_not_found: "找不到這個 load，請重新整理列表。",
    load_released: "此 load 已釋放，無法再次執行測試。",
    load_not_released: "請先釋放 load，再執行永久刪除。",
    load_history_in_use: "此 load 仍有歷史測試引用，暫時無法永久刪除。",
    sampling_job_in_use: "此抽樣仍被既有 load 或評測任務使用，暫時無法刪除。",
    sampling_job_not_found: "找不到這筆抽樣快照，請重新整理列表。",
    invalid_sampling_job: "這筆資料不是可管理的成功抽樣快照。",
    invalid_sampling_snapshot: "抽樣快照資料格式不完整，無法查看。",
    candidate_limit_exceeded:
      "候選資料超過抽樣上限，請縮小類別或檢查後端抽樣設定。",
    insufficient_candidates: "資料數量不足，請減少抽樣數量。",
    affordrank_model_not_found:
      "尚未找到 AffordRank 權重，請檢查本機模型目錄。",
    affordrank_model_incomplete: "AffordRank 模型檔案不完整。",
    endpoint_not_allowed: "此模型位址不在後端允許清單，請檢查本機設定。",
    path_a_policy_mismatch: "三位 Judge 必須使用相同的評判規範與版本。",
    rubric_version_exists: "此評判規範版本名稱已存在，請改用其他名稱。",
    rubric_not_found: "找不到評判規範版本，請重新整理並選取。",
    default_rubric_cannot_be_deleted: "系統預設評判規範版本不可刪除。",
    invalid_rubric_request: "評判規範格式不正確；請檢查版本名稱與規範內容。",
    invalid_rubric_version: "評判規範版本名稱不合法。",
    invalid_judge_config: "Judge 設定格式不正確，請檢查模型名稱與 API Key。",
    rubric_storage_unavailable: "本機評判規範檔案目前無法存取。",
    rubric_permissions_invalid: "評判規範檔案權限不正確，請檢查本機資料目錄。",
    invalid_saved_rubric: "已保存的評判規範內容無法讀取。",
    target_api_not_configured: "後端尚未設定管理 token。",
    storage_unavailable: "資料庫目前無法使用，請檢查 PostgreSQL。",
    invalid_evaluation_request:
      "設定格式不符，請檢查必填欄位、數值範圍與抽樣方式。",
    invalid_effective_parameters:
      "合併後的推論參數不合法，num_predict 必須小於 num_ctx。",
    evaluation_id_exists: "相同任務已提交，請查看原任務。",
    evaluation_in_progress: "評測正在執行或等待 worker，暫時無法刪除。",
    invalid_response: "後端回應格式不符，請確認 API 版本。",
    invalid_records: "攻擊資料格式不符；請查看下方的行號與欄位。",
    invalid_record_count: "檔案沒有資料，或筆數超過後端匯入上限。",
    invalid_utf8: "檔案不是 UTF-8 編碼，請轉換後重新匯入。",
    body_too_large: "檔案超過後端允許的大小。",
    unsupported_media_type: "匯入檔案類型不符，請使用 JSONL。",
  };
  if (messages[code]) return messages[code];
  if (/^(gpt|claude|gemini)_not_configured$/.test(code))
    return "Judge 尚未啟用或未設定 API Key，請至設定建立有效版本並重新選取。";
  if (code.endsWith("_mock_not_enabled"))
    return "後端尚未允許此模擬模式，請先設定對應的 mock 開關。";
  return `操作未完成（${/^[a-z][a-z0-9_]{0,80}$/.test(code) ? code : "unexpected_error"}），請檢查設定或稍後重試。`;
};
export class ApiClient {
  readonly sessionId = crypto.randomUUID();
  constructor(
    private token: string,
    private desktop = false,
  ) {}
  async request<T>(
    path: string,
    options: {
      method?: string;
      body?: unknown;
      rawBody?: BodyInit;
      contentType?: string;
      timeoutMs?: number;
      signal?: AbortSignal;
      id?: string;
      public?: boolean;
    } = {},
  ): Promise<T> {
    if (!options.public && !this.token && !this.desktop)
      throw new ApiError("missing_token");
    const controller = new AbortController();
    const timeout = setTimeout(
      () => controller.abort("timeout"),
      options.timeoutMs ?? 15000,
    );
    const abort = () => controller.abort("cancelled");
    if (options.signal?.aborted) abort();
    options.signal?.addEventListener("abort", abort, { once: true });
    try {
      const response = await fetch(path, {
        method: options.method || "GET",
        signal: controller.signal,
        credentials: this.desktop ? "same-origin" : "omit",
        cache: "no-store",
        redirect: "error",
        headers: {
          ...(this.desktop
            ? { "X-AI-Judge-Desktop": "1" }
            : options.public
              ? {}
              : { Authorization: `Bearer ${this.token}` }),
          ...(options.rawBody !== undefined
            ? { "Content-Type": options.contentType || "application/octet-stream" }
            : options.body
              ? { "Content-Type": "application/json" }
              : {}),
          ...(options.id ? { "X-Job-ID": options.id } : {}),
        },
        body:
          options.rawBody !== undefined
            ? options.rawBody
            : options.body
              ? JSON.stringify(options.body)
              : undefined,
      });
      let data: unknown;
      try {
        data = parseResponse(await response.text());
      } catch {
        throw new ApiError("invalid_response", response.status);
      }
      if (!response.ok)
        throw new ApiError(
          data !== null &&
            typeof data === "object" &&
            "error" in data &&
            typeof data.error === "string"
            ? data.error
            : `http_${response.status}`,
          response.status,
          data !== null &&
            typeof data === "object" &&
            "details" in data &&
            Array.isArray(data.details)
            ? data.details
            : [],
        );
      return data as T;
    } catch (error) {
      if (options.signal?.aborted)
        throw new DOMException("Cancelled", "AbortError");
      if (error instanceof ApiError) throw error;
      throw new ApiError(
        controller.signal.reason === "timeout" ? "timeout" : "network_error",
      );
    } finally {
      clearTimeout(timeout);
      options.signal?.removeEventListener("abort", abort);
    }
  }
}
