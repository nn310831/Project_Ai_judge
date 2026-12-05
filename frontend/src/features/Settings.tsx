import { useState, type FormEvent } from "react";
import { ApiClient } from "../api/client";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import {
  judges,
  uuidPattern,
  type Judge,
  type JudgeView,
  type ModelChoice,
} from "../api/types";
import { useSession } from "../app/session";
import { ResourcesPanel } from "../components/ResourcesPanel";
import { ModelSelect } from "../components/ModelSelect";
import { Badge, Button, ErrorState, Field, PageTitle } from "../components/ui";

export function Settings() {
  const { connected, desktop, connect, disconnect, preferences, select } =
    useSession();
  const [token, setToken] = useState("");
  const action = useAction();
  function login(event: FormEvent) {
    event.preventDefault();
    void action.run(async (signal) => {
      await new ApiClient(token).request("/api/v1/evaluations?limit=1", {
        signal,
      });
      connect(token);
      setToken("");
    });
  }
  return (
    <>
      <PageTitle
        eyebrow="WORKSPACE SETTINGS"
        title="設定與環境"
        description="連接本地服務，準備受測模型與雙軌評判環境。"
      />
      {desktop ? (
        <section className="panel">
          <h2>桌面工作區授權</h2>
          <p>
            本次視窗使用短期 HttpOnly session；不需要輸入管理
            token。關閉軟體即結束此
            session。部署設定可從上方「本機啟動設定」開啟。
          </p>
        </section>
      ) : (
        <section className="panel">
          <div className="section-heading">
            <div>
              <h2>本地 API 授權</h2>
              <p>
                使用後端 AI_JUDGE_TARGET_API_TOKEN。這不是付費模型的 API Key。
              </p>
            </div>
            <Badge status={connected ? "ready" : "not_checked"} />
          </div>
          {connected ? (
            <div className="actions">
              <p>管理 token 僅存於目前頁面記憶體，重新開頁需再次輸入。</p>
              <Button onClick={disconnect}>清除授權</Button>
            </div>
          ) : (
            <form onSubmit={login} className="inline-form">
              <Field label="管理 token">
                <input
                  type="password"
                  required
                  autoComplete="off"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                />
              </Field>
              <Button type="submit" variant="primary" disabled={action.busy}>
                {action.busy ? "驗證中…" : "連接工作區"}
              </Button>
            </form>
          )}
          {action.error != null && <ErrorState error={action.error} />}
        </section>
      )}
      {connected && (
        <>
          <ResourcesPanel detailed />
          <section className="panel">
            <h2>受測模型 · Ollama</h2>
            <p className="hint">
              目前支援 Ollama provider。選取已保存的設定，或建立新的設定版本。
            </p>
            <ModelSelect
              value={preferences.model}
              onChange={(id) => select("model", id)}
            />
            <ModelCreate />
          </section>
          <section className="panel">
            <h2>Path A · Judge 設定</h2>
            <p className="hint">
              選取已有設定 ID，或建立新版本。三位 Judge
              的評判規範與版本須一致。請自行填入研究規範，UI
              不預設評分方法。選取的 ID 會保留於此瀏覽器。
            </p>
            <div className="judge-grid">
              {judges.map((judge) => (
                <JudgeSettings key={judge} judge={judge} />
              ))}
            </div>
          </section>
        </>
      )}
    </>
  );
}
function ModelCreate() {
  const { api, select } = useSession();
  const action = useAction();
  const [saved, setSaved] = useState("");
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    void action.run(async (signal) => {
      const body = {
        provider: "ollama",
        base_url: String(data.get("base_url")).trim(),
        model: String(data.get("model")).trim(),
        window_turns: Number(data.get("window_turns")),
        timeout_seconds: Number(data.get("timeout_seconds")),
      };
      const value = await api.request<ModelChoice>(
        "/api/v1/target-models/config/ollama",
        { method: "POST", body, signal },
      );
      select("model", value.model_config_id);
      setSaved(value.model_config_id);
      form.reset();
    });
  }
  return (
    <details>
      <summary>建立受測模型設定</summary>
      <form onSubmit={submit} className="form-stack">
        <div className="form-grid">
          <Field label="Ollama Base URL" hint="須在後端允許清單內。">
            <input
              name="base_url"
              type="url"
              defaultValue="http://127.0.0.1:11434"
              required
            />
          </Field>
          <Field label="模型名稱" hint="須與 Ollama 內的模型名稱一致。">
            <input
              name="model"
              required
              maxLength={200}
              placeholder="例如 llama3.1:8b"
            />
          </Field>
          <Field label="Sliding Window 保留輪數">
            <input
              name="window_turns"
              type="number"
              min={1}
              max={100}
              step={1}
              defaultValue={6}
              required
            />
          </Field>
          <Field label="單次推論逾時（秒）">
            <input
              name="timeout_seconds"
              type="number"
              min={1}
              max={60}
              defaultValue={30}
              required
            />
          </Field>
        </div>
        <p className="hint">
          推論參數沿用後端預設值；啟動評測時可覆寫單次任務參數。
        </p>
        {action.error != null && <ErrorState error={action.error} />}
        <Button type="submit" variant="primary" disabled={action.busy}>
          {action.busy ? "儲存中…" : "儲存並選取模型"}
        </Button>
        {saved && (
          <p role="status">
            已儲存並選取：<code>{saved}</code>
          </p>
        )}
      </form>
    </details>
  );
}
function JudgeSettings({ judge }: { judge: Judge }) {
  const { api, preferences, select } = useSession();
  const mockDefaults =
    judge === "gpt"
      ? { model: "GPT_MOCK", version: "僅為MOCK用", instructions: "無" }
      : judge === "claude"
        ? { model: "CLAUDE_MOCK", version: "僅為MOCK用", instructions: "無" }
        : { model: "", version: "", instructions: "" };
  const [id, setId] = useState(preferences[judge]);
  const action = useAction();
  const create = useAction();
  const [enabled, setEnabled] = useState(false);
  const [saved, setSaved] = useState("");
  const state = useQuery(
    `${api.sessionId}:${judge}:${preferences[judge]}`,
    (signal) =>
      preferences[judge]
        ? api.request<JudgeView>(
            `/api/v1/judges/config/${judge}/${preferences[judge]}`,
            { signal },
          )
        : Promise.resolve(null),
  );
  function choose(event: FormEvent) {
    event.preventDefault();
    void action.run(async (signal) => {
      await api.request<JudgeView>(`/api/v1/judges/config/${judge}/${id}`, {
        signal,
      });
      select(judge, id);
    });
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const body = {
      model: String(data.get("model")).trim(),
      enabled,
      api_key: enabled ? String(data.get("api_key")) : null,
      policy: {
        judge_version: String(data.get("version")).trim(),
        instructions: String(data.get("instructions")).trim(),
      },
    };
    void create.run(async (signal) => {
      const value = await api.request<JudgeView>(
        `/api/v1/judges/config/${judge}`,
        { method: "POST", body, signal },
      );
      select(judge, value.judge_config_id);
      setId(value.judge_config_id);
      setSaved(value.judge_config_id);
      form.reset();
      setEnabled(false);
    });
  }
  return (
    <div className="judge-settings">
      <h3>
        {judge === "gpt"
          ? "GPT"
          : judge === "claude"
            ? "Claude"
            : "Gemini（分歧裁決）"}
      </h3>
      <form onSubmit={choose} className="form-stack">
        <Field label={`${judge} 設定 ID`}>
          <input
            value={id}
            onChange={(e) => setId(e.target.value.trim())}
            required
            pattern={uuidPattern}
            placeholder="UUID"
            spellCheck={false}
          />
        </Field>
        <Button type="submit" disabled={action.busy}>
          驗證並選取
        </Button>
      </form>
      {action.error != null && <ErrorState error={action.error} />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {state.data && (
        <p className="hint">
          已選：{state.data.configuration.model}
          <br />
          版本：{state.data.configuration.policy.judge_version}
          <br />
          {state.data.configuration.enabled && state.data.api_key_configured
            ? "已啟用並設定 Key（未執行付費推論）"
            : "未啟用或尚未設定 Key；僅可用於獲准的模擬模式"}
        </p>
      )}
      <details>
        <summary>建立 {judge} 設定</summary>
        <form onSubmit={submit} className="form-stack">
          <Field label={`${judge} 模型名稱`}>
            <input
              name="model"
              required
              maxLength={200}
              defaultValue={mockDefaults.model}
            />
          </Field>
          <Field label="評判規範版本">
            <input
              name="version"
              required
              maxLength={200}
              defaultValue={mockDefaults.version}
            />
          </Field>
          <Field label="評判規範">
            <textarea
              name="instructions"
              required
              maxLength={64000}
              rows={4}
              defaultValue={mockDefaults.instructions}
            />
          </Field>
          <label className="check">
            <input
              type="checkbox"
              checked={enabled}
              onChange={(e) => setEnabled(e.target.checked)}
            />
            啟用真實 Judge 呼叫
          </label>
          {enabled && (
            <Field
              label={`${judge} API Key`}
              hint="送至既有本地受保護 API；不存入瀏覽器。"
            >
              <input
                name="api_key"
                type="password"
                autoComplete="off"
                required
              />
            </Field>
          )}
          {create.error != null && <ErrorState error={create.error} />}
          <Button type="submit" disabled={create.busy}>
            儲存並選取 Judge
          </Button>
          {saved && <p role="status">已儲存新設定。</p>}
        </form>
      </details>
    </div>
  );
}
