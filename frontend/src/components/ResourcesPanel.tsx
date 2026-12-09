import { useSession } from "../app/session";
import { useQuery } from "../api/useQuery";
import type { Resources } from "../api/types";
import { Badge, Button, ErrorState, Loading } from "./ui";

export function ResourcesPanel({ detailed = false }: { detailed?: boolean }) {
  const { api, preferences, desktop } = useSession();
  const params = new URLSearchParams();
  if (preferences.model) params.set("model_config_id", preferences.model);
  for (const name of ["gpt", "claude", "gemini"] as const)
    if (preferences[name]) params.set(`${name}_config_id`, preferences[name]);
  const path = `/api/v1/evaluations/resources?${params}`;
  const state = useQuery(`${api.sessionId}:${path}`, (signal) =>
    api.request<Resources>(path, { signal }),
  );
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>環境就緒狀態</h2>
          <p>檢查連線與設定，不啟動模型推論。</p>
        </div>
        <Button onClick={state.refresh}>重新檢查</Button>
      </div>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {state.data && (
        <>
          <div className="resource-grid">
            {[
              ["API", "本地評測服務", state.data.api],
              ["PostgreSQL", "連線與資料庫版本", state.data.database],
              ["Worker", "評測任務執行程序", state.data.worker],
              ["Ollama", "已選取的受測模型", state.data.ollama],
              ["Path A", "GPT、Claude、Gemini 設定", state.data.path_a],
              ["AffordRank", "本地模型檔案", state.data.affordrank.weights],
            ].map(
              ([title, subtitle, resource]) =>
                typeof resource === "object" && (
                  <div className="resource" key={String(title)}>
                    <div>
                      <strong>{String(title)}</strong>
                      <small>{String(subtitle)}</small>
                    </div>
                    <Badge status={resource.status} />
                  </div>
                ),
            )}
          </div>
          <p className="hint">
            未選取模型或完整 Judge
            設定時，相關項目顯示「尚未檢查」。檔案存在也不代表正式推論已驗收。
          </p>
          {detailed && (
            <div className="hardware">
              <h3>AffordRank 硬體與模型</h3>
              <p className="hint">
                正式驗收紀錄：
                {state.data.affordrank.formal_validation_reference ||
                  "尚未設定"}
              </p>
              <dl className="facts">
                {[
                  "model_name",
                  "hardware_profile",
                  "device",
                  "cuda_device_index",
                  "precision",
                  "load_in_4bit",
                  "max_input_tokens",
                ].map((key) => (
                  <div key={key}>
                    <dt>
                      {
                        (
                          {
                            model_name: "模型資料夾名稱",
                            hardware_profile: "硬體設定代號",
                            device: "運算裝置",
                            cuda_device_index: "CUDA 裝置索引",
                            precision: "精度",
                            load_in_4bit: "4-bit 量化",
                            max_input_tokens: "最大輸入 tokens",
                          } as Record<string, string>
                        )[key]
                      }
                    </dt>
                    <dd>
                      {String(
                        state.data?.affordrank.configuration[key] ?? "尚未設定",
                      )}
                    </dd>
                  </div>
                ))}
              </dl>
              <p>
                硬體驗證：
                <Badge status={state.data.affordrank.hardware.status} />
              </p>
              <p className="hint">
                {desktop
                  ? '權重路徑與硬體選項可從「設定與環境」頁的「本機啟動設定」修改，儲存後重啟軟體。目標電腦的正式驗收須另有紀錄。'
                  : '權重完整路徑與硬體選項請在後端本機環境設定（AI_JUDGE_PATH_B_MODEL_DIR 等），再重啟 API／worker。本頁無寫入本機環境的權限；目標電腦的正式驗收須另有紀錄。'}
              </p>
            </div>
          )}
        </>
      )}
    </section>
  );
}
