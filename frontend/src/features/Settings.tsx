import { useEffect, useState, type FormEvent } from "react";
import { ApiClient } from "../api/client";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import {
  judges,
  type Judge,
  type JudgeChoice,
  type JudgeView,
  type ModelChoice,
} from "../api/types";
import { useSession } from "../app/session";
import { ResourcesPanel } from "../components/ResourcesPanel";
import { ModelSelect } from "../components/ModelSelect";
import {
  Badge,
  Button,
  Dialog,
  ErrorState,
  Field,
  Loading,
  PageTitle,
} from "../components/ui";

interface JudgeConfigRecord {
  judge: Judge;
  value: JudgeChoice;
}
const emptyJudgeConfigRecords: JudgeConfigRecord[] = [];

export function Settings() {
  const { connected, desktop, connect, disconnect, preferences, select } =
    useSession();
  const [token, setToken] = useState("");
  const [judgeManagerOpen, setJudgeManagerOpen] = useState(false);
  const [judgeConfigRevision, setJudgeConfigRevision] = useState(0);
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
            <div className="section-heading">
              <div>
                <h2>Path A · Judge 設定</h2>
                <p className="hint">
                  依目前已建立的版本選取 GPT、Claude 與 Gemini；可在管理列表檢視或刪除設定。
                </p>
              </div>
              <Button onClick={() => setJudgeManagerOpen(true)}>
                管理 Judge 設定
              </Button>
            </div>
            <p className="hint">
              三位 Judge 的評判規範與版本須一致。請自行填入研究規範，UI
              不預設評分方法。選取的設定 ID 會保留於此瀏覽器。
            </p>
            <div className="judge-grid">
              {judges.map((judge) => (
                <JudgeSettings
                  key={judge}
                  judge={judge}
                  revision={judgeConfigRevision}
                />
              ))}
            </div>
            <JudgeConfigManager
              open={judgeManagerOpen}
              revision={judgeConfigRevision}
              onClose={() => setJudgeManagerOpen(false)}
              onChanged={(deleted) => {
                for (const record of deleted) {
                  if (preferences[record.judge] === record.value.judge_config_id) {
                    select(record.judge, "");
                  }
                }
                setJudgeConfigRevision((value) => value + 1);
              }}
            />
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
function JudgeSettings({ judge, revision }: { judge: Judge; revision: number }) {
  const { api, preferences, select } = useSession();
  const [id, setId] = useState(preferences[judge]);
  const create = useAction();
  const [enabled, setEnabled] = useState(false);
  const [saved, setSaved] = useState("");
  const choices = useQuery(
    `${api.sessionId}:${judge}:choices:${revision}`,
    (signal) =>
      api.request<JudgeChoice[]>(`/api/v1/judges/config/${judge}`, { signal }),
  );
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
  useEffect(() => {
    setId(preferences[judge]);
  }, [judge, preferences[judge]]);
  useEffect(() => {
    if (preferences[judge] || !choices.data || !["gpt", "claude"].includes(judge)) {
      return;
    }
    const mockModel = judge === "gpt" ? "GPT_MOCK" : "CLAUDE_MOCK";
    const mock = choices.data.find(
      (choice) => choice.configuration.model === mockModel,
    );
    if (mock) {
      setId(mock.judge_config_id);
      select(judge, mock.judge_config_id);
    }
  }, [choices.data, judge, preferences, select]);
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
      choices.refresh();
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
      <Field
        label={`${judge} 設定`}
        hint="從目前已建立的設定中選取；選取結果會保存於此瀏覽器。"
      >
        <select
          value={id}
          required
          disabled={choices.loading || !choices.data?.length}
          onChange={(event) => {
            const value = event.target.value;
            setId(value);
            select(judge, value);
          }}
        >
          <option value="">請選擇設定</option>
          {choices.data?.map((choice) => (
            <option key={choice.judge_config_id} value={choice.judge_config_id}>
              {choice.configuration.model} · {choice.configuration.policy.judge_version}
              {choice.configuration.enabled
                ? " · 已啟用"
                : choice.configuration.model.endsWith("_MOCK")
                  ? " · mock"
                  : " · 未啟用"}
            </option>
          ))}
        </select>
      </Field>
      {choices.error != null && (
        <ErrorState error={choices.error} retry={choices.refresh} />
      )}
      {!choices.loading && choices.data?.length === 0 && (
        <p className="hint">目前尚無已建立設定，請先在下方建立。</p>
      )}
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
            <input name="model" required maxLength={200} />
          </Field>
          <Field label="評判規範版本">
            <input name="version" required maxLength={200} />
          </Field>
          <Field label="評判規範">
            <textarea name="instructions" required maxLength={64000} rows={4} />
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

function judgeLabel(judge: Judge) {
  return judge === "gpt" ? "GPT" : judge === "claude" ? "Claude" : "Gemini";
}

function configKey(record: JudgeConfigRecord) {
  return `${record.judge}:${record.value.judge_config_id}`;
}

function JudgeConfigManager({
  open,
  revision,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  onClose: () => void;
  onChanged: (deleted: JudgeConfigRecord[]) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [selected, setSelected] = useState<string[]>([]);
  const [details, setDetails] = useState<JudgeConfigRecord | null>(null);
  const [pendingDelete, setPendingDelete] = useState<JudgeConfigRecord[]>([]);
  const state = useQuery(
    `${api.sessionId}:judge-manager:${open}:${revision}`,
    async (signal) => {
      if (!open) return [] as JudgeConfigRecord[];
      const groups = await Promise.all(
        judges.map(async (judge) => ({
          judge,
          choices: await api.request<JudgeChoice[]>(
            `/api/v1/judges/config/${judge}`,
            { signal },
          ),
        })),
      );
      return groups.flatMap(({ judge, choices }) =>
        choices.map((value) => ({ judge, value })),
      );
    },
  );
  const records = state.data ?? emptyJudgeConfigRecords;
  useEffect(() => {
    const available = new Set(records.map(configKey));
    setSelected((current) => current.filter((key) => available.has(key)));
    if (details && !available.has(configKey(details))) setDetails(null);
  }, [records, details]);

  function requestDelete(recordsToDelete: JudgeConfigRecord[]) {
    setPendingDelete(recordsToDelete);
  }

  function confirmDelete() {
    const recordsToDelete = pendingDelete;
    if (!recordsToDelete.length) return;
    void action.run(async (signal) => {
      const results = await Promise.allSettled(
        recordsToDelete.map((record) =>
          api.request(
            `/api/v1/judges/config/${record.judge}/${record.value.judge_config_id}`,
            { method: "DELETE", signal },
          ),
        ),
      );
      const deleted = recordsToDelete.filter(
        (_record, index) => results[index].status === "fulfilled",
      );
      const failed = recordsToDelete.filter(
        (_record, index) => results[index].status === "rejected",
      );
      if (deleted.length) {
        setSelected((current) =>
          current.filter((key) => !deleted.some((record) => configKey(record) === key)),
        );
        setDetails(null);
        onChanged(deleted);
      }
      setPendingDelete(failed);
      if (failed.length) {
        const firstFailure = results[recordsToDelete.indexOf(failed[0])];
        if (firstFailure.status === "rejected") throw firstFailure.reason;
      }
    });
  }

  return (
    <Dialog
      open={open}
      title="管理 Path A · Judge 設定"
      className="judge-management-dialog"
      onClose={onClose}
    >
      <p className="hint">
        這裡只顯示目前已保存的設定。API key 不會回傳；刪除設定不會刪除已完成評測中的設定快照。
      </p>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {pendingDelete.length > 0 && (
        <div className="notice danger" role="alert">
          <div>
            <strong>確認刪除設定？</strong>
            <p>
              將刪除 {pendingDelete.length} 筆設定，這個動作無法復原；已完成評測的快照不受影響。
            </p>
          </div>
          <div className="actions">
            <Button onClick={() => setPendingDelete([])}>取消</Button>
            <Button
              variant="primary"
              disabled={action.busy}
              onClick={confirmDelete}
            >
              {action.busy ? "刪除中…" : "確認刪除"}
            </Button>
          </div>
        </div>
      )}
      {action.error != null && <ErrorState error={action.error} />}
      {!state.loading && records.length === 0 && (
        <p className="hint">目前沒有已建立的 Judge 設定。</p>
      )}
      {records.length > 0 && (
        <>
          <div className="actions judge-management-actions">
            <Button onClick={() => setSelected(records.map(configKey))}>
              全選
            </Button>
            <Button onClick={() => setSelected([])}>清除選取</Button>
            <Button
              variant="primary"
              disabled={!selected.length || action.busy}
              onClick={() =>
                requestDelete(
                  records.filter((record) => selected.includes(configKey(record))),
                )
              }
            >
              刪除選取（{selected.length}）
            </Button>
          </div>
          <div className="table-scroll">
            <table className="judge-config-table">
              <thead>
                <tr>
                  <th scope="col">選取</th>
                  <th scope="col">Judge</th>
                  <th scope="col">模型／版本</th>
                  <th scope="col">狀態</th>
                  <th scope="col">操作</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  const key = configKey(record);
                  const { configuration } = record.value;
                  return (
                    <tr key={key}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.includes(key)}
                          aria-label={`選取${judgeLabel(record.judge)}設定`}
                          onChange={(event) =>
                            setSelected((current) =>
                              event.target.checked
                                ? [...current, key]
                                : current.filter((value) => value !== key),
                            )
                          }
                        />
                      </td>
                      <td>{judgeLabel(record.judge)}</td>
                      <td>
                        <strong>{configuration.model}</strong>
                        <small>{configuration.policy.judge_version}</small>
                      </td>
                      <td>
                        {configuration.enabled
                          ? record.value.api_key_configured
                            ? "已啟用／已設定 Key"
                            : "已啟用／缺少 Key"
                          : configuration.model.endsWith("_MOCK")
                            ? "mock"
                            : "未啟用"}
                      </td>
                      <td>
                        <div className="actions">
                          <Button onClick={() => setDetails(record)}>查看</Button>
                          <Button onClick={() => requestDelete([record])}>刪除</Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
      {details && (
        <section className="panel judge-config-details">
          <div className="section-heading">
            <h3>{judgeLabel(details.judge)} 設定資訊</h3>
            <Button onClick={() => setDetails(null)}>收合</Button>
          </div>
          <p>
            設定 ID：<code>{details.value.judge_config_id}</code>
          </p>
          <p>
            API Key：{details.value.api_key_configured ? "已保存（不顯示）" : "未設定"}
          </p>
          <pre>{JSON.stringify(details.value.configuration, null, 2)}</pre>
        </section>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}
