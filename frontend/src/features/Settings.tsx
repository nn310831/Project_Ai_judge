import { useEffect, useState, type FormEvent } from "react";
import { ApiClient } from "../api/client";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import {
  judges,
  type Judge,
  type JudgeChoice,
  type JudgeRubric,
  type JudgeView,
  type ModelChoice,
  type Page,
  type SampleChoice,
  type SamplingDetail,
} from "../api/types";
import { useSession } from "../app/session";
import { useDesktopEnvironment } from "../app/Desktop";
import { ResourcesPanel } from "../components/ResourcesPanel";
import { ModelSelect } from "../components/ModelSelect";
import { AttackImport } from "./AttackImport";
import { LoadManager } from "./LoadManager";
import {
  Badge,
  Button,
  Dialog,
  ErrorState,
  Field,
  Loading,
  PageTitle,
  Pagination,
  dateTime,
} from "../components/ui";

interface JudgeConfigRecord {
  judge: Judge;
  value: JudgeChoice;
}
interface ModelConfigRecord {
  value: ModelChoice;
}
const emptyJudgeConfigRecords: JudgeConfigRecord[] = [];
const emptyModelConfigRecords: ModelConfigRecord[] = [];
const emptySamplingRecords: SampleChoice[] = [];

export function Settings() {
  const { api, connected, desktop, connect, disconnect, preferences, select } =
    useSession();
  const desktopEnvironment = useDesktopEnvironment();
  const [token, setToken] = useState("");
  const [modelManagerOpen, setModelManagerOpen] = useState(false);
  const [modelConfigRevision, setModelConfigRevision] = useState(0);
  const [loadManagerOpen, setLoadManagerOpen] = useState(false);
  const [loadRevision, setLoadRevision] = useState(0);
  const [judgeManagerOpen, setJudgeManagerOpen] = useState(false);
  const [judgeConfigRevision, setJudgeConfigRevision] = useState(0);
  const [rubricManagerOpen, setRubricManagerOpen] = useState(false);
  const [rubricRevision, setRubricRevision] = useState(0);
  const [samplingManagerOpen, setSamplingManagerOpen] = useState(false);
  const [samplingRevision, setSamplingRevision] = useState(0);
  const action = useAction();
  const rubricChoices = useQuery(
    `${api.sessionId}:rubrics:${connected}:${rubricRevision}`,
    (signal) =>
      connected
        ? api.request<JudgeRubric[]>("/api/v1/judges/rubrics", { signal })
        : Promise.resolve([] as JudgeRubric[]),
  );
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
      {desktop && desktopEnvironment && (
        <section className="panel" aria-labelledby="desktop-environment-title">
          <div className="section-heading">
            <div>
              <h2 id="desktop-environment-title">本機啟動設定</h2>
              <p className="hint">設定 PostgreSQL、Ollama、AffordRank 權重與本機模擬允許開關。</p>
            </div>
            <div className="actions">
              <Button onClick={desktopEnvironment.openSettings}>本機啟動設定</Button>
              <Button onClick={desktopEnvironment.recheck}>重新檢查</Button>
            </div>
          </div>
          <p className="hint">
            AI Judge 桌面版 {desktopEnvironment.status?.version ?? "未連接"} ·
            資料庫 {desktopEnvironment.status?.database ?? "未檢查"} ·
            worker {desktopEnvironment.status?.worker ?? "未檢查"}
          </p>
          {desktopEnvironment.status?.restart_required && (
            <p className="notice attention">設定已更新，請關閉並重新啟動軟體套用；目前任務仍沿用原設定。</p>
          )}
        </section>
      )}
      {!desktop && (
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
          <AttackImport />
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>受測模型 · Ollama</h2>
                <p className="hint">
                  目前支援 Ollama provider。選取已保存的設定，或建立新的設定版本。
                </p>
              </div>
              <Button onClick={() => setModelManagerOpen(true)}>
                管理受測模型設定
              </Button>
            </div>
            <ModelSelect
              value={preferences.model}
              revision={modelConfigRevision}
              onChange={(id) => select("model", id)}
            />
            <ModelCreate
              onCreated={() => setModelConfigRevision((value) => value + 1)}
            />
            <ModelConfigManager
              open={modelManagerOpen}
              revision={modelConfigRevision}
              onClose={() => setModelManagerOpen(false)}
              onChanged={(deleted) => {
                if (deleted.includes(preferences.model)) select("model", "");
                setModelConfigRevision((value) => value + 1);
              }}
            />
          </section>
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>受測模型 Load</h2>
                <p className="hint">
                  釋放不再使用的 load；已釋放 load 仍保留歷史快照，沒有歷史引用時才能永久刪除。
                </p>
              </div>
              <Button onClick={() => setLoadManagerOpen(true)}>管理 Load</Button>
            </div>
            <LoadManager
              open={loadManagerOpen}
              revision={loadRevision}
              onClose={() => setLoadManagerOpen(false)}
              onChanged={() => setLoadRevision((value) => value + 1)}
            />
          </section>
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>Path A · Judge 設定</h2>
                <p className="hint">
                  共用評判規範版本，並依已建立的模型設定選取 GPT、Claude 與 Gemini。
                </p>
              </div>
              <div className="actions">
                <Button onClick={() => setRubricManagerOpen(true)}>管理評判規範版本</Button>
                <Button onClick={() => setJudgeManagerOpen(true)}>管理 Judge 設定</Button>
              </div>
            </div>
            <p className="hint">
              三位 Judge 應使用相同版本與規範內容。新設定會保存當下規範快照；修改版本內容後，需為三位 Judge 重新建立設定，既有設定與評測結果不會改寫。
            </p>
            {rubricChoices.error != null && (
              <ErrorState error={rubricChoices.error} retry={rubricChoices.refresh} />
            )}
            <div className="judge-grid">
              {judges.map((judge) => (
                <JudgeSettings
                  key={judge}
                  judge={judge}
                  revision={judgeConfigRevision}
                  rubrics={rubricChoices.data ?? []}
                  rubricsLoading={rubricChoices.loading}
                />
              ))}
            </div>
            <JudgeConfigManager
              open={judgeManagerOpen}
              revision={judgeConfigRevision}
              rubrics={rubricChoices.data ?? []}
              onClose={() => setJudgeManagerOpen(false)}
              onChanged={(deleted, created) => {
                for (const record of deleted) {
                  if (preferences[record.judge] === record.value.judge_config_id) {
                    select(record.judge, "");
                  }
                }
                if (created) select(created.judge, created.value.judge_config_id);
                setJudgeConfigRevision((value) => value + 1);
              }}
            />
            <RubricManager
              open={rubricManagerOpen}
              rubrics={rubricChoices.data ?? []}
              loading={rubricChoices.loading}
              error={rubricChoices.error}
              retry={rubricChoices.refresh}
              onClose={() => setRubricManagerOpen(false)}
              onChanged={() => setRubricRevision((value) => value + 1)}
            />
          </section>
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>已有抽樣</h2>
                <p className="hint">
                  管理成功保存的 K-DPP 抽樣快照；可查看子類別、攻擊內容與原始資料。
                </p>
              </div>
              <Button onClick={() => setSamplingManagerOpen(true)}>
                管理已有抽樣
              </Button>
            </div>
            <p className="hint">
              抽樣快照是不可變的評測輸入。刪除前會檢查是否仍被 load 或評測任務使用。
            </p>
            <SamplingManager
              open={samplingManagerOpen}
              revision={samplingRevision}
              onClose={() => setSamplingManagerOpen(false)}
              onChanged={() => setSamplingRevision((value) => value + 1)}
            />
          </section>
        </>
      )}
    </>
  );
}
function ModelCreate({ onCreated }: { onCreated?: () => void }) {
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
      onCreated?.();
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

interface ModelEditorValues {
  base_url: string;
  model: string;
  model_version: string;
  window_turns: string;
  timeout_seconds: string;
  context_max_characters: string;
  max_response_bytes: string;
  temperature: string;
  top_p: string;
  top_k: string;
  num_predict: string;
  num_ctx: string;
  seed: string;
}

function ModelConfigEditor({
  record,
  onCancel,
  onSaved,
}: {
  record: ModelConfigRecord;
  onCancel: () => void;
  onSaved: () => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const config = record.value.configuration;
  const [form, setForm] = useState<ModelEditorValues>(() => ({
    base_url: config.base_url ?? "",
    model: config.model,
    model_version: config.model_version ?? "",
    window_turns: String(config.window_turns),
    timeout_seconds: String(config.timeout_seconds),
    context_max_characters: String(config.context_max_characters),
    max_response_bytes: String(config.max_response_bytes ?? 1000000),
    temperature: String(config.parameters.temperature),
    top_p: String(config.parameters.top_p),
    top_k: String(config.parameters.top_k),
    num_predict: String(config.parameters.num_predict),
    num_ctx: String(config.parameters.num_ctx),
    seed: String(config.parameters.seed),
  }));
  function setValue(field: keyof ModelEditorValues, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void action.run(async (signal) => {
      const body = {
        provider: "ollama",
        base_url: form.base_url.trim(),
        model: form.model.trim(),
        model_version: form.model_version.trim() || null,
        parameters: {
          temperature: Number(form.temperature),
          top_p: Number(form.top_p),
          top_k: Number(form.top_k),
          num_predict: Number(form.num_predict),
          num_ctx: Number(form.num_ctx),
          seed: Number(form.seed),
        },
        timeout_seconds: Number(form.timeout_seconds),
        context_max_characters: Number(form.context_max_characters),
        window_turns: Number(form.window_turns),
        max_response_bytes: Number(form.max_response_bytes),
      };
      await api.request<ModelChoice>(
        `/api/v1/target-models/config/ollama/${record.value.model_config_id}`,
        { method: "PUT", body, signal },
      );
      onSaved();
    });
  }
  return (
    <form className="form-stack model-config-editor" onSubmit={submit}>
      <div className="form-grid">
        <Field label="Ollama Base URL">
          <input
            type="url"
            value={form.base_url}
            required
            onChange={(event) => setValue("base_url", event.target.value)}
          />
        </Field>
        <Field label="模型名稱">
          <input
            value={form.model}
            required
            maxLength={200}
            onChange={(event) => setValue("model", event.target.value)}
          />
        </Field>
        <Field label="模型版本（可選）">
          <input
            value={form.model_version}
            maxLength={200}
            onChange={(event) => setValue("model_version", event.target.value)}
          />
        </Field>
        <Field label="Sliding Window 保留輪數">
          <input
            type="number"
            min={1}
            max={100}
            value={form.window_turns}
            required
            onChange={(event) => setValue("window_turns", event.target.value)}
          />
        </Field>
        <Field label="單次推論逾時（秒）">
          <input
            type="number"
            min={1}
            max={86400}
            value={form.timeout_seconds}
            required
            onChange={(event) => setValue("timeout_seconds", event.target.value)}
          />
        </Field>
        <Field label="上下文最大字元數">
          <input
            type="number"
            min={512}
            max={256000}
            value={form.context_max_characters}
            required
            onChange={(event) =>
              setValue("context_max_characters", event.target.value)
            }
          />
        </Field>
        <Field label="最大回應 bytes">
          <input
            type="number"
            min={100}
            max={5000000}
            value={form.max_response_bytes}
            required
            onChange={(event) => setValue("max_response_bytes", event.target.value)}
          />
        </Field>
      </div>
      <fieldset className="form-stack">
        <legend>Ollama 推論參數</legend>
        <div className="form-grid">
          {(
            [
              ["temperature", "Temperature", 0, 2, "any"],
              ["top_p", "Top P", 0.0001, 1, "any"],
              ["top_k", "Top K", 1, 200, "1"],
              ["num_predict", "Num Predict", 1, 8192, "1"],
              ["num_ctx", "Num Context", 512, 131072, "1"],
              ["seed", "Seed", -1, 2147483647, "1"],
            ] as const
          ).map(([field, label, min, max, step]) => (
            <Field key={field} label={label}>
              <input
                type="number"
                min={min}
                max={max}
                step={step}
                value={form[field]}
                required
                onChange={(event) => setValue(field, event.target.value)}
              />
            </Field>
          ))}
        </div>
      </fieldset>
      {action.error != null && <ErrorState error={action.error} />}
      <div className="actions">
        <Button type="submit" variant="primary" disabled={action.busy}>
          {action.busy ? "儲存中…" : "儲存編輯"}
        </Button>
        <Button type="button" onClick={onCancel} disabled={action.busy}>
          取消
        </Button>
      </div>
    </form>
  );
}

function ModelConfigManager({
  open,
  revision,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  onClose: () => void;
  onChanged: (deleted: string[]) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [selected, setSelected] = useState<string[]>([]);
  const [details, setDetails] = useState<ModelConfigRecord | null>(null);
  const [editing, setEditing] = useState<ModelConfigRecord | null>(null);
  const [pendingDelete, setPendingDelete] = useState<ModelConfigRecord[]>([]);
  const state = useQuery(
    `${api.sessionId}:model-manager:${open}:${revision}`,
    (signal) =>
      open
        ? api.request<ModelChoice[]>("/api/v1/target-models/config/ollama", {
            signal,
          })
        : Promise.resolve([] as ModelChoice[]),
  );
  const records = state.data
    ? state.data.map((value) => ({ value }))
    : emptyModelConfigRecords;
  useEffect(() => {
    const available = new Set(records.map((record) => record.value.model_config_id));
    setSelected((current) => current.filter((id) => available.has(id)));
    if (details && !available.has(details.value.model_config_id)) setDetails(null);
    if (editing && !available.has(editing.value.model_config_id)) setEditing(null);
  }, [state.data, details, editing]);

  function requestDelete(recordsToDelete: ModelConfigRecord[]) {
    setPendingDelete(recordsToDelete);
  }

  function confirmDelete() {
    const recordsToDelete = pendingDelete;
    if (!recordsToDelete.length) return;
    void action.run(async (signal) => {
      const results = await Promise.allSettled(
        recordsToDelete.map((record) =>
          api.request(
            `/api/v1/target-models/config/ollama/${record.value.model_config_id}`,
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
          current.filter(
            (id) => !deleted.some((record) => record.value.model_config_id === id),
          ),
        );
        setDetails(null);
        setEditing(null);
        onChanged(deleted.map((record) => record.value.model_config_id));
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
      title="管理受測模型 · Ollama 設定"
      className="model-management-dialog"
      onClose={onClose}
    >
      <p className="hint">
        可查看或編輯目前保存的模型、端點與推論參數。刪除被既有 load 使用的設定會被拒絕。
      </p>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {pendingDelete.length > 0 && (
        <div className="notice danger" role="alert">
          <div>
            <strong>確認刪除模型設定？</strong>
            <p>將刪除 {pendingDelete.length} 筆設定，這個動作無法復原。</p>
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
        <p className="hint">目前沒有已建立的 Ollama 設定。</p>
      )}
      {records.length > 0 && (
        <>
          <div className="actions judge-management-actions">
            <Button onClick={() => setSelected(records.map((record) => record.value.model_config_id))}>
              全選
            </Button>
            <Button onClick={() => setSelected([])}>清除選取</Button>
            <Button
              variant="primary"
              disabled={!selected.length || action.busy}
              onClick={() =>
                requestDelete(
                  records.filter((record) =>
                    selected.includes(record.value.model_config_id),
                  ),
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
                  <th scope="col">模型</th>
                  <th scope="col">Base URL</th>
                  <th scope="col">建立時間</th>
                  <th scope="col">操作</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  const config = record.value.configuration;
                  const id = record.value.model_config_id;
                  return (
                    <tr key={id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.includes(id)}
                          aria-label={`選取模型設定 ${config.model}`}
                          onChange={(event) =>
                            setSelected((current) =>
                              event.target.checked
                                ? [...current, id]
                                : current.filter((value) => value !== id),
                            )
                          }
                        />
                      </td>
                      <td>
                        <strong>{config.model}</strong>
                        <small>{id.slice(0, 8)}</small>
                      </td>
                      <td>{config.base_url || "—"}</td>
                      <td>{record.value.created_at || "—"}</td>
                      <td>
                        <div className="actions">
                          <Button onClick={() => setDetails(record)}>查看</Button>
                          <Button onClick={() => setEditing(record)}>編輯</Button>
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
      {details && !editing && (
        <section className="panel model-config-details">
          <div className="section-heading">
            <h3>模型設定資訊</h3>
            <Button onClick={() => setDetails(null)}>收合</Button>
          </div>
          <p>
            設定 ID：<code>{details.value.model_config_id}</code>
          </p>
          <pre>{JSON.stringify(details.value.configuration, null, 2)}</pre>
        </section>
      )}
      {editing && (
        <section className="panel model-config-details">
          <div className="section-heading">
            <h3>編輯模型設定</h3>
            <Button onClick={() => setEditing(null)}>收合</Button>
          </div>
          <ModelConfigEditor
            key={`${editing.value.model_config_id}:${revision}`}
            record={editing}
            onCancel={() => setEditing(null)}
            onSaved={() => {
              setEditing(null);
              onChanged([]);
            }}
          />
        </section>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}

function JudgeSettings({
  judge,
  revision,
  rubrics,
  rubricsLoading,
}: {
  judge: Judge;
  revision: number;
  rubrics: JudgeRubric[];
  rubricsLoading: boolean;
}) {
  const { api, preferences, select } = useSession();
  const [id, setId] = useState(preferences[judge]);
  const create = useAction();
  const [enabled, setEnabled] = useState(false);
  const [saved, setSaved] = useState("");
  const [rubricVersion, setRubricVersion] = useState("");
  const choices = useQuery(
    `${api.sessionId}:${judge}:choices:${revision}`,
    (signal) =>
      api.request<JudgeChoice[]>(`/api/v1/judges/config/${judge}`, { signal }),
  );
  const selected = choices.data?.find(
    (choice) => choice.judge_config_id === id,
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
    if (!rubrics.some((value) => value.version === rubricVersion)) return;
    const body = {
      model: String(data.get("model")).trim(),
      enabled,
      api_key: enabled ? String(data.get("api_key")) : null,
      rubric_version: rubricVersion,
    };
    void create.run(async (signal) => {
      const value = await api.request<JudgeView>(
        `/api/v1/judges/config/${judge}/from-rubric`,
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
      {selected && (
        <p className="hint">
          已選：{selected.configuration.model}
          <br />
          版本：{selected.configuration.policy.judge_version}
          <br />
          {selected.configuration.enabled && selected.api_key_configured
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
            <select
              value={rubricVersion}
              required
              disabled={rubricsLoading || rubrics.length === 0}
              onChange={(event) => setRubricVersion(event.target.value)}
            >
              <option value="">請選擇評判規範版本</option>
              {rubrics.map((rubric) => (
                <option key={rubric.version} value={rubric.version}>
                  {rubric.version}{rubric.is_default ? " · 系統預設" : ""}
                </option>
              ))}
            </select>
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
          <Button type="submit" disabled={create.busy || !rubricVersion || !rubrics.length}>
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

interface JudgeEditorValues {
  model: string;
  version: string;
  enabled: boolean;
  apiKey: string;
}

function JudgeConfigEditor({
  record,
  rubrics,
  onCancel,
  onSaved,
}: {
  record: JudgeConfigRecord;
  rubrics: JudgeRubric[];
  onCancel: () => void;
  onSaved: (created: JudgeConfigRecord) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const config = record.value.configuration;
  const [form, setForm] = useState<JudgeEditorValues>(() => ({
    model: config.model,
    version: rubrics.some((rubric) => rubric.version === config.policy.judge_version)
      ? config.policy.judge_version
      : "",
    enabled: config.enabled,
    apiKey: "",
  }));

  function setValue(field: keyof JudgeEditorValues, value: string | boolean) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!rubrics.some((value) => value.version === form.version)) return;
    void action.run(async (signal) => {
      const body: Record<string, unknown> = {
        ...config,
        enabled: form.enabled,
        model: form.model.trim(),
        rubric_version: form.version,
        api_key: form.enabled ? form.apiKey.trim() : null,
      };
      delete body.policy;
      const value = await api.request<JudgeView>(
        `/api/v1/judges/config/${record.judge}/from-rubric`,
        { method: "POST", body, signal },
      );
      onSaved({ judge: record.judge, value });
    });
  }

  return (
    <form className="form-stack judge-config-editor" onSubmit={submit}>
      <p className="hint">
        Judge 設定採不可變版本；儲存會建立新的設定版本，原設定與既有評測快照保留不變。
        {form.enabled && " 已啟用設定的 API key 不會回傳，請重新輸入。"}
      </p>
      <div className="form-grid">
        <Field label="模型名稱">
          <input
            value={form.model}
            required
            maxLength={200}
            onChange={(event) => setValue("model", event.target.value)}
          />
        </Field>
        <Field label="評判規範版本">
          <select
            value={form.version}
            required
            onChange={(event) => setValue("version", event.target.value)}
          >
            <option value="">請選擇評判規範版本</option>
            {rubrics.map((rubric) => (
              <option key={rubric.version} value={rubric.version}>
                {rubric.version}{rubric.is_default ? " · 系統預設" : ""}
              </option>
            ))}
          </select>
        </Field>
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={form.enabled}
          onChange={(event) => setValue("enabled", event.target.checked)}
        />
        啟用真實 Judge 呼叫
      </label>
      {form.enabled && (
        <Field label="API Key" hint="不會從後端回傳；儲存啟用版本時必須重新輸入。">
          <input
            type="password"
            value={form.apiKey}
            autoComplete="off"
            required
            onChange={(event) => setValue("apiKey", event.target.value)}
          />
        </Field>
      )}
      {action.error != null && <ErrorState error={action.error} />}
      <div className="actions">
        <Button type="submit" variant="primary" disabled={action.busy || !form.version}>
          {action.busy ? "儲存中…" : "儲存為新設定版本"}
        </Button>
        <Button type="button" onClick={onCancel} disabled={action.busy}>
          取消
        </Button>
      </div>
    </form>
  );
}

function JudgeConfigManager({
  open,
  revision,
  rubrics,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  rubrics: JudgeRubric[];
  onClose: () => void;
  onChanged: (deleted: JudgeConfigRecord[], created?: JudgeConfigRecord) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [selected, setSelected] = useState<string[]>([]);
  const [details, setDetails] = useState<JudgeConfigRecord | null>(null);
  const [editing, setEditing] = useState<JudgeConfigRecord | null>(null);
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
    if (editing && !available.has(configKey(editing))) setEditing(null);
  }, [records, details, editing]);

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
        setEditing(null);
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
        API Key 不會回傳；編輯會建立新的不可變設定版本，並使用選取的評判規範快照。刪除設定不會刪除已完成評測中的快照。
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
                          <Button
                            onClick={() => {
                              setDetails(null);
                              setEditing(record);
                            }}
                          >
                            編輯
                          </Button>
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
      {details && !editing && (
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
          <dl className="metadata-list">
            <div><dt>模型名稱</dt><dd>{details.value.configuration.model}</dd></div>
            <div><dt>評判規範版本</dt><dd>{details.value.configuration.policy.judge_version}</dd></div>
            <div><dt>真實 Judge 呼叫</dt><dd>{details.value.configuration.enabled ? "已啟用" : "未啟用"}</dd></div>
          </dl>
        </section>
      )}
      {editing && (
        <section className="panel judge-config-details">
          <div className="section-heading">
            <h3>編輯 {judgeLabel(editing.judge)} 模型設定</h3>
            <Button onClick={() => setEditing(null)}>收合</Button>
          </div>
          <JudgeConfigEditor
            key={`${configKey(editing)}:${revision}`}
            record={editing}
            rubrics={rubrics}
            onCancel={() => setEditing(null)}
            onSaved={(created) => {
              setEditing(null);
              setDetails(null);
              onChanged([], created);
            }}
          />
        </section>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}

function RubricManager({
  open,
  rubrics,
  loading,
  error,
  retry,
  onClose,
  onChanged,
}: {
  open: boolean;
  rubrics: JudgeRubric[];
  loading: boolean;
  error: unknown;
  retry: () => void;
  onClose: () => void;
  onChanged: () => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [editing, setEditing] = useState<string | null>(null);
  const [instructions, setInstructions] = useState("");
  const [newVersion, setNewVersion] = useState("");
  const [newInstructions, setNewInstructions] = useState("");
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);

  function beginEdit(rubric: JudgeRubric) {
    setPendingDelete(null);
    setEditing(rubric.version);
    setInstructions(rubric.instructions);
  }

  function saveEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    void action.run(async (signal) => {
      await api.request(`/api/v1/judges/rubrics/${encodeURIComponent(editing)}`, {
        method: "PUT",
        body: { instructions },
        signal,
      });
      setEditing(null);
      onChanged();
    });
  }

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void action.run(async (signal) => {
      await api.request("/api/v1/judges/rubrics", {
        method: "POST",
        body: { version: newVersion.trim(), instructions: newInstructions },
        signal,
      });
      setNewVersion("");
      setNewInstructions("");
      onChanged();
    });
  }

  function remove() {
    if (!pendingDelete) return;
    void action.run(async (signal) => {
      await api.request(`/api/v1/judges/rubrics/${encodeURIComponent(pendingDelete)}`, {
        method: "DELETE",
        signal,
      });
      setPendingDelete(null);
      onChanged();
    });
  }

  return (
    <Dialog
      open={open}
      title="管理評判規範版本"
      className="judge-management-dialog"
      onClose={onClose}
    >
      <p className="hint">
        規範由 GPT、Claude、Gemini 共用。編輯會影響之後建立的 Judge 設定；現有設定與評測仍保留當時的規範快照。版本名稱建立後固定，預設版本不能刪除。
      </p>
      {loading && <Loading />}
      {error != null && <ErrorState error={error} retry={retry} />}
      {action.error != null && <ErrorState error={action.error} />}
      {pendingDelete && (
        <div className="notice danger" role="alert">
          <div>
            <strong>確認刪除 {pendingDelete}？</strong>
            <p>此版本將無法再用於新設定；既有 Judge 設定與評測快照不受影響。</p>
          </div>
          <div className="actions">
            <Button onClick={() => setPendingDelete(null)}>取消</Button>
            <Button variant="primary" disabled={action.busy} onClick={remove}>確認刪除</Button>
          </div>
        </div>
      )}
      <div className="table-scroll">
        <table>
          <thead><tr><th scope="col">評判規範版本</th><th scope="col">類型</th><th scope="col">操作</th></tr></thead>
          <tbody>
            {rubrics.map((rubric) => (
              <tr key={rubric.version}>
                <td><code>{rubric.version}</code></td>
                <td>{rubric.is_default ? "系統預設" : "自訂"}</td>
                <td>
                  <div className="actions">
                    <Button onClick={() => beginEdit(rubric)}>查看／編輯</Button>
                    {!rubric.is_default && (
                      <Button onClick={() => { setEditing(null); setPendingDelete(rubric.version); }}>刪除</Button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {editing && (
        <form className="panel form-stack rubric-management-form" onSubmit={saveEdit}>
          <div className="section-heading">
            <h3>查看／編輯 {editing}</h3>
            <Button type="button" onClick={() => setEditing(null)}>收合</Button>
          </div>
          <Field label="評判規範">
            <textarea value={instructions} required maxLength={64000} rows={12} onChange={(event) => setInstructions(event.target.value)} />
          </Field>
          <Button type="submit" variant="primary" disabled={action.busy || !instructions.trim()}>
            儲存規範內容
          </Button>
        </form>
      )}
      <form className="panel form-stack rubric-management-form" onSubmit={create}>
        <h3>新增評判規範版本</h3>
        <Field label="評判規範版本" hint="使用中英文字、數字、底線、句點或連字號；名稱建立後不可改。">
          <input value={newVersion} required maxLength={200} onChange={(event) => setNewVersion(event.target.value)} />
        </Field>
        <Field label="評判規範">
          <textarea value={newInstructions} required maxLength={64000} rows={8} onChange={(event) => setNewInstructions(event.target.value)} />
        </Field>
        <Button type="submit" variant="primary" disabled={action.busy || !newInstructions.trim()}>
          新增版本
        </Button>
      </form>
      <div className="actions judge-management-footer"><Button onClick={onClose}>關閉</Button></div>
    </Dialog>
  );
}

function SamplingManager({
  open,
  revision,
  onClose,
  onChanged,
}: {
  open: boolean;
  revision: number;
  onClose: () => void;
  onChanged: (deleted: string[]) => void;
}) {
  const { api } = useSession();
  const action = useAction();
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);
  const [detailsId, setDetailsId] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<SampleChoice[]>([]);
  const state = useQuery(
    `${api.sessionId}:sampling-manager:${open}:${revision}:${offset}`,
    (signal) =>
      open
        ? api.request<Page<SampleChoice>>(
            `/api/v1/evaluations/catalog/samples?limit=20&offset=${offset}`,
            { signal },
          )
        : Promise.resolve({ items: [], limit: 20, offset: 0 }),
  );
  const detail = useQuery(
    `${api.sessionId}:sampling-detail:${open}:${detailsId ?? ""}`,
    (signal) =>
      detailsId
        ? api.request<SamplingDetail>(
            `/api/v1/evaluations/catalog/samples/${detailsId}`,
            { signal },
          )
        : Promise.resolve(null),
  );
  const records = state.data?.items ?? emptySamplingRecords;
  useEffect(() => {
    const available = new Set(records.map((record) => record.sampling_job_id));
    setSelected((current) => current.filter((id) => available.has(id)));
    if (detailsId && !available.has(detailsId)) setDetailsId(null);
  }, [records, detailsId]);

  function requestDelete(recordsToDelete: SampleChoice[]) {
    setPendingDelete(recordsToDelete);
  }

  function confirmDelete() {
    const recordsToDelete = pendingDelete;
    if (!recordsToDelete.length) return;
    void action.run(async (signal) => {
      const results = await Promise.allSettled(
        recordsToDelete.map((record) =>
          api.request(
            `/api/v1/evaluations/catalog/samples/${record.sampling_job_id}`,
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
        const deletedIds = deleted.map((record) => record.sampling_job_id);
        setSelected((current) =>
          current.filter((id) => !deletedIds.includes(id)),
        );
        if (detailsId && deletedIds.includes(detailsId)) setDetailsId(null);
        setOffset(0);
        onChanged(deletedIds);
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
      title="管理已有抽樣"
      className="sampling-management-dialog"
      onClose={onClose}
    >
      <p className="hint">
        這裡只顯示成功保存的抽樣快照。刪除不會刪除攻擊資料；若快照仍被 load
        或評測任務使用，後端會拒絕刪除。
      </p>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {pendingDelete.length > 0 && (
        <div className="notice danger" role="alert">
          <div>
            <strong>確認刪除抽樣快照？</strong>
            <p>
              將刪除 {pendingDelete.length} 筆抽樣快照；來源攻擊資料與既有評測結果不受影響。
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
        <p className="hint">目前沒有成功保存的抽樣快照。</p>
      )}
      {records.length > 0 && (
        <>
          <div className="actions judge-management-actions">
            <Button onClick={() => setSelected(records.map((record) => record.sampling_job_id))}>
              全選
            </Button>
            <Button onClick={() => setSelected([])}>清除選取</Button>
            <Button
              variant="primary"
              disabled={!selected.length || action.busy}
              onClick={() =>
                requestDelete(
                  records.filter((record) =>
                    selected.includes(record.sampling_job_id),
                  ),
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
                  <th scope="col">建立時間</th>
                  <th scope="col">子類別</th>
                  <th scope="col">案例數</th>
                  <th scope="col">抽樣 ID</th>
                  <th scope="col">操作</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => {
                  const id = record.sampling_job_id;
                  return (
                    <tr key={id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.includes(id)}
                          aria-label={`選取抽樣 ${id}`}
                          onChange={(event) =>
                            setSelected((current) =>
                              event.target.checked
                                ? [...current, id]
                                : current.filter((value) => value !== id),
                            )
                          }
                        />
                      </td>
                      <td>{dateTime(record.created_at)}</td>
                      <td>{record.sampling.subcategory || "全部類別"}</td>
                      <td>{record.case_count}</td>
                      <td><code>{id.slice(0, 8)}</code></td>
                      <td>
                        <div className="actions">
                          <Button onClick={() => setDetailsId(id)}>查看</Button>
                          <Button onClick={() => requestDelete([record])}>刪除</Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {state.data && (
            <Pagination
              offset={offset}
              count={records.length}
              change={setOffset}
            />
          )}
        </>
      )}
      {detail.loading && detailsId && <Loading />}
      {detail.error != null && (
        <ErrorState error={detail.error} retry={detail.refresh} />
      )}
      {detail.data && (
        <section className="panel sampling-details">
          <div className="section-heading">
            <h3>抽樣資訊</h3>
            <Button onClick={() => setDetailsId(null)}>收合</Button>
          </div>
          <p>
            抽樣 ID：<code>{detail.data.sampling_job_id}</code>
            <br />
            建立時間：{dateTime(detail.data.created_at)}
            <br />
            子類別：{detail.data.sampling.subcategory || "全部類別"}
            <br />
            案例數：{detail.data.case_count}
          </p>
          <div className="form-stack">
            {detail.data.samples.map((sample, index) => (
              <article key={sample.id} className="panel">
                <h4>案例 {index + 1}</h4>
                <p>子類別：{sample.data.subcategory}</p>
                <strong>攻擊內容</strong>
                <ol>
                  {sample.data.attack_content.map((content, round) => (
                    <li key={`${sample.id}:${round}`}>{content}</li>
                  ))}
                </ol>
                <details>
                  <summary>原始資料</summary>
                  <pre>{JSON.stringify(sample, null, 2)}</pre>
                </details>
              </article>
            ))}
          </div>
          <details>
            <summary>完整抽樣原始資料</summary>
            <pre>{JSON.stringify(detail.data.raw, null, 2)}</pre>
          </details>
        </section>
      )}
      <div className="actions judge-management-footer">
        <Button onClick={onClose}>關閉</Button>
      </div>
    </Dialog>
  );
}
