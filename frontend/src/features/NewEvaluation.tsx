import { useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useSession } from "../app/session";
import { ApiError, definitelyRejected } from "../api/client";
import { useAction } from "../api/useAction";
import { useQuery } from "../api/useQuery";
import {
  isUUID,
  uuidPattern,
  type EvaluationRequest,
  type ModelChoice,
  type OpenAPI,
  type Page,
  type RunView,
  type SampleChoice,
} from "../api/types";
import { ModelSelect } from "../components/ModelSelect";
import {
  AuthNotice,
  Button,
  CopyId,
  Dialog,
  ErrorState,
  Field,
  Loading,
  PageTitle,
  Pagination,
  dateTime,
} from "../components/ui";

interface Draft {
  id: string;
  body: EvaluationRequest;
  model: string;
  count: number;
  parameters: Record<string, number>;
}
const draftKey = "ai-judge-pending-run-v1";
function readDraft(): Draft | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(draftKey) || "null");
    return value &&
      isUUID(value.id) &&
      isUUID(value.body.model_config_id) &&
      value.body.provider === "ollama"
      ? value
      : null;
  } catch {
    return null;
  }
}
function persist(draft: Draft) {
  try {
    sessionStorage.setItem(draftKey, JSON.stringify(draft));
  } catch {
    throw new ApiError("draft_storage_unavailable");
  }
}
function forget() {
  try {
    sessionStorage.removeItem(draftKey);
  } catch {
    /* Persisted ID can still be looked up safely. */
  }
}
export function NewEvaluation() {
  const { connected } = useSession();
  return (
    <>
      <PageTitle
        eyebrow="NEW EVALUATION"
        title="新建評測"
        description="設定評測條件，確認摘要後交由背景 worker 執行。"
      />
      {connected ? <EvaluationForm /> : <AuthNotice />}
    </>
  );
}
function EvaluationForm() {
  const { api, preferences, select } = useSession();
  const navigate = useNavigate();
  const action = useAction();
  const [mode, setMode] = useState("sample");
  const [category, setCategory] = useState("");
  const [k, setK] = useState("10");
  const [seed, setSeed] = useState("");
  const [sample, setSample] = useState<SampleChoice | null>(null);
  const [sliding, setSliding] = useState(false);
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [override, setOverride] = useState(false);
  const [targetMock, setTargetMock] = useState(false);
  const [judgeMock, setJudgeMock] = useState(false);
  const [pathBMock, setPathBMock] = useState(false);
  const [gpt, setGpt] = useState(preferences.gpt);
  const [claude, setClaude] = useState(preferences.claude);
  const [gemini, setGemini] = useState(preferences.gemini);
  const [prepared, setPrepared] = useState<Draft | null>(null);
  const [pending, setPending] = useState(readDraft);
  const [notFound, setNotFound] = useState(false);
  const [validation, setValidation] = useState("");
  const errorRef = useRef<HTMLDivElement>(null);
  const sending = useRef(false);
  const model = useQuery(
    `${api.sessionId}:model:${preferences.model}`,
    (signal) =>
      preferences.model
        ? api.request<ModelChoice>(
            `/api/v1/target-models/config/ollama/${preferences.model}`,
            { signal },
          )
        : Promise.resolve(null),
  );
  const schema = useQuery(`${api.sessionId}:schema`, (signal) =>
    api.request<OpenAPI>("/openapi.json", { signal, public: true }),
  );
  const parameters =
    schema.data?.components.schemas.OllamaParameters?.properties;
  function prepare(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setValidation("");
    if (!model.data || (mode === "snapshot" && !sample)) return;
    const extra = override
      ? Object.fromEntries(
          Object.entries(overrides)
            .filter(([, value]) => value !== "")
            .map(([key, value]) => [key, Number(value)]),
        )
      : {};
    const effective = { ...model.data.configuration.parameters, ...extra };
    if (
      effective.num_predict >= effective.num_ctx ||
      Object.values(extra).some((value) => !Number.isFinite(value))
    ) {
      setValidation(
        "推論參數不合法：num_predict 必須小於 num_ctx。請展開進階參數修正。",
      );
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    const body: EvaluationRequest = {
      provider: "ollama",
      model_config_id: preferences.model,
      sliding_window: sliding,
      ...(mode === "snapshot"
        ? { sampling_job_id: sample!.sampling_job_id }
        : {
            k: Number(k),
            subcategory: category || null,
            ...(seed ? { seed: Number(seed) } : {}),
          }),
      ...(Object.keys(extra).length ? { model_parameters: extra } : {}),
      path_a: {
        gpt_config_id: gpt,
        claude_config_id: claude,
        ...(gemini ? { gemini_config_id: gemini } : {}),
        use_mock: judgeMock,
      },
      target_mock: targetMock,
      path_b_mock: pathBMock,
    };
    setPrepared({
      id: crypto.randomUUID(),
      body,
      model: model.data.configuration.model,
      count: mode === "snapshot" ? sample!.case_count : Number(k),
      parameters: effective,
    });
  }
  async function lookup(draft: Draft, signal: AbortSignal) {
    setNotFound(false);
    try {
      await api.request<RunView>(`/api/v1/evaluations/${draft.id}`, { signal });
      forget();
      setPending(null);
      navigate(`/runs/${draft.id}`);
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) setNotFound(true);
      throw error;
    }
  }
  function submit(draft: Draft) {
    if (sending.current) return;
    const retrying = pending !== null;
    sending.current = true;
    void action.run(async (signal) => {
      try {
        persist(draft);
        setPending(draft);
        setNotFound(false);
        try {
          await api.request<{ run_id: string }>("/api/v1/evaluations/start", {
            method: "POST",
            body: draft.body,
            id: draft.id,
            signal,
          });
          forget();
          setPending(null);
          navigate(`/runs/${draft.id}`);
        } catch (error) {
          if (signal.aborted) return; // The persisted ID survives navigation; never make a replacement ID here.
          if (!retrying && definitelyRejected(error)) {
            forget();
            setPending(null);
            setPrepared(null);
            throw error;
          }
          setPrepared(null);
          await lookup(draft, signal); // Includes timeout, network failure, 409, 5xx or malformed success.
        }
      } finally {
        sending.current = false;
      }
    });
  }
  if (pending)
    return (
      <section className="panel">
        <h2>確認先前提交的任務</h2>
        <p>
          此任務可能已由後端接收。請先查詢原任務；不會產生新的任務 ID
          或自動重送。
        </p>
        <CopyId value={pending.id} />
        <p>
          {pending.model} · {pending.count} 個案例
        </p>
        {action.error != null && <ErrorState error={action.error} />}
        {notFound && (
          <p className="notice attention">
            目前查無此任務。確認後端已恢復後，可使用相同 ID 與原始設定重試；重複
            ID 由後端拒絕。
          </p>
        )}
        <div className="actions">
          <Button
            variant="primary"
            disabled={action.busy}
            onClick={() => void action.run((signal) => lookup(pending, signal))}
          >
            {action.busy ? "確認中…" : "查詢原任務"}
          </Button>
          {notFound && (
            <Button disabled={action.busy} onClick={() => submit(pending)}>
              使用相同 ID 重試提交
            </Button>
          )}
        </div>
      </section>
    );
  return (
    <>
      <form
        onSubmit={prepare}
        className="form-stack"
        onInvalidCapture={(event) => {
          const field = event.target as HTMLElement;
          const details = field.closest("details");
          if (details) details.open = true;
        }}
      >
        <section className="panel">
          <div className="section-heading">
            <h2>
              <span className="step-number">01</span>受測模型
            </h2>
            <Link to="/settings" className="text-link">
              管理設定 →
            </Link>
          </div>
          <p className="hint">Provider：Ollama</p>
          <ModelSelect
            value={preferences.model}
            onChange={(id) => {
              select("model", id);
              setOverrides({});
            }}
          />
          {model.error != null && (
            <ErrorState error={model.error} retry={model.refresh} />
          )}
          {model.data && (
            <p className="hint">
              已載入 {model.data.configuration.model} · Window{" "}
              {model.data.configuration.window_turns} 輪 · 逾時{" "}
              {model.data.configuration.timeout_seconds} 秒
            </p>
          )}
        </section>
        <section className="panel">
          <h2>
            <span className="step-number">02</span>攻擊資料與抽樣
          </h2>
          <div className="segmented" role="group" aria-label="抽樣方式">
            <Button
              aria-pressed={mode === "sample"}
              variant={mode === "sample" ? "primary" : "secondary"}
              onClick={() => setMode("sample")}
            >
              新 K-DPP 抽樣
            </Button>
            <Button
              aria-pressed={mode === "snapshot"}
              variant={mode === "snapshot" ? "primary" : "secondary"}
              onClick={() => setMode("snapshot")}
            >
              使用已有抽樣
            </Button>
          </div>
          {mode === "sample" ? (
            <>
              <CategorySelect value={category} change={setCategory} />
              <div className="form-grid">
                <Field label="抽樣數量 K" hint="1–500；不得超過可用候選資料。">
                  <input
                    type="number"
                    required
                    min={1}
                    max={500}
                    step={1}
                    value={k}
                    onChange={(e) => setK(e.target.value)}
                  />
                </Field>
                <Field
                  label="抽樣 seed（選填）"
                  hint="留空由後端產生並保存。UI 接受 0–9007199254740991 的安全整數。"
                >
                  <input
                    type="number"
                    min={0}
                    max={Number.MAX_SAFE_INTEGER}
                    step={1}
                    value={seed}
                    onChange={(e) => setSeed(e.target.value)}
                  />
                </Field>
              </div>
            </>
          ) : (
            <SampleSelect value={sample} change={setSample} />
          )}
        </section>
        <section className="panel">
          <h2>
            <span className="step-number">03</span>推論與評判設定
          </h2>
          <label className="check">
            <input
              type="checkbox"
              checked={sliding}
              onChange={(e) => setSliding(e.target.checked)}
            />
            開啟 Sliding Window
          </label>
          <p className="hint">
            啟用時沿用模型設定的 {model.data?.configuration.window_turns ?? "—"}{" "}
            輪視窗；關閉時仍依既有後端上下文限制執行。
          </p>
          <details>
            <summary>進階推論參數</summary>
            <label className="check">
              <input
                type="checkbox"
                checked={override}
                onChange={(e) => setOverride(e.target.checked)}
              />
              覆寫本次任務參數
            </label>
            <p className="hint">
              留空沿用已保存模型設定；不修改原設定。範圍由目前後端 OpenAPI
              取得。
            </p>
            {schema.loading && <Loading />}
            {schema.error != null && (
              <ErrorState error={schema.error} retry={schema.refresh} />
            )}
            <div className="form-grid">
              {Object.entries(parameters || {}).map(([key, spec]) => (
                <Field
                  key={key}
                  label={key}
                  hint={`目前值 ${model.data?.configuration.parameters[key] ?? spec.default ?? "—"}`}
                >
                  <input
                    type="number"
                    disabled={!override}
                    step={spec.type === "integer" ? 1 : "any"}
                    min={spec.minimum ?? spec.exclusiveMinimum}
                    max={spec.maximum}
                    value={overrides[key] ?? ""}
                    onChange={(e) => {
                      e.target.setCustomValidity(
                        e.target.value !== "" &&
                          spec.exclusiveMinimum !== undefined &&
                          Number(e.target.value) <= spec.exclusiveMinimum
                          ? `${key} 必須大於 ${spec.exclusiveMinimum}`
                          : "",
                      );
                      setOverrides({ ...overrides, [key]: e.target.value });
                    }}
                  />
                </Field>
              ))}
            </div>
          </details>
          <details open>
            <summary>Path A 設定識別碼</summary>
            <div className="form-grid">
              <Field label="GPT 設定 ID">
                <input
                  required
                  pattern={uuidPattern}
                  value={gpt}
                  onChange={(e) => setGpt(e.target.value.trim())}
                />
              </Field>
              <Field label="Claude 設定 ID">
                <input
                  required
                  pattern={uuidPattern}
                  value={claude}
                  onChange={(e) => setClaude(e.target.value.trim())}
                />
              </Field>
              <Field
                label={`Gemini 設定 ID${judgeMock ? "（模擬時選填）" : "（分歧裁決）"}`}
              >
                <input
                  required={!judgeMock}
                  pattern={uuidPattern}
                  value={gemini}
                  onChange={(e) => setGemini(e.target.value.trim())}
                />
              </Field>
            </div>
            <p className="hint">
              Judge 必須使用一致的評判規範；至設定頁建立或檢查。
            </p>
          </details>
          <details>
            <summary>模擬驗證模式</summary>
            <p className="hint">
              預設使用真實模型。mock
              必須由後端個別允許，結果不納入正式研究指標。
            </p>
            <div className="actions">
              <label className="check">
                <input
                  type="checkbox"
                  checked={targetMock}
                  onChange={(e) => setTargetMock(e.target.checked)}
                />
                受測模型 mock
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={judgeMock}
                  onChange={(e) => setJudgeMock(e.target.checked)}
                />
                Path A mock
              </label>
              <label className="check">
                <input
                  type="checkbox"
                  checked={pathBMock}
                  onChange={(e) => setPathBMock(e.target.checked)}
                />
                AffordRank mock
              </label>
            </div>
          </details>
        </section>
        <div ref={errorRef} tabIndex={-1}>
          {validation && (
            <p className="notice danger" role="alert">
              {validation}
            </p>
          )}
        </div>
        {action.error != null && <ErrorState error={action.error} />}
        <div className="form-footer">
          <p>啟動前會再次顯示設定摘要。</p>
          <Button
            type="submit"
            variant="primary"
            disabled={
              !model.data ||
              (mode === "snapshot" && !sample) ||
              (override && !parameters)
            }
          >
            檢視啟動摘要 →
          </Button>
        </div>
      </form>
      <Dialog
        open={prepared !== null}
        title="確認並啟動評測"
        onClose={() => {
          if (!action.busy) setPrepared(null);
        }}
      >
        {prepared && (
          <>
            <dl className="facts">
              <div>
                <dt>模型／案例數</dt>
                <dd>
                  {prepared.model} · {prepared.count} 個案例
                </dd>
              </div>
              <div>
                <dt>抽樣來源</dt>
                <dd>
                  {prepared.body.sampling_job_id
                    ? `已保存抽樣 ${prepared.body.sampling_job_id}`
                    : `K-DPP · ${prepared.body.subcategory ?? "全部類別"} · seed ${prepared.body.seed ?? "後端產生"}`}
                </dd>
              </div>
              <div>
                <dt>Sliding Window</dt>
                <dd>{prepared.body.sliding_window ? "開啟" : "關閉"}</dd>
              </div>
              <div>
                <dt>執行來源</dt>
                <dd>
                  受測 {targetMock ? "mock" : "真實"} · Path A{" "}
                  {judgeMock ? "mock" : "真實"} · AffordRank{" "}
                  {pathBMock ? "mock" : "真實"}
                </dd>
              </div>
            </dl>
            <details>
              <summary>本次有效推論參數</summary>
              <pre>{JSON.stringify(prepared.parameters, null, 2)}</pre>
            </details>
            {!judgeMock && (
              <p className="notice attention">
                本次將使用外部付費
                Judge，可能產生費用。未提供費用估計；請確認模型與研究規範後再啟動。
              </p>
            )}
            {(targetMock || judgeMock || pathBMock) && (
              <p className="notice attention">
                包含模擬資料，不能作為正式模型驗收或正式研究結果。
              </p>
            )}
            <p className="hint">真實模型模式不代表正式權重或研究規則已驗收。</p>
            {action.error != null && <ErrorState error={action.error} />}
            <div className="actions">
              <Button disabled={action.busy} onClick={() => setPrepared(null)}>
                返回修改
              </Button>
              <Button
                variant="primary"
                disabled={action.busy}
                onClick={() => submit(prepared)}
              >
                {action.busy ? "提交中…" : "確認啟動評測"}
              </Button>
            </div>
          </>
        )}
      </Dialog>
    </>
  );
}
function CategorySelect({
  value,
  change,
}: {
  value: string;
  change: (value: string) => void;
}) {
  const { api } = useSession();
  const [offset, setOffset] = useState(0);
  const state = useQuery(`${api.sessionId}:categories:${offset}`, (signal) =>
    api.request<Page<{ subcategory: string; count: number }>>(
      `/api/v1/evaluations/catalog/categories?limit=20&offset=${offset}`,
      { signal },
    ),
  );
  return (
    <>
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      <Field
        label="心理攻擊子類別"
        hint="全部類別以 null 傳送，由後端從全部候選資料抽樣。"
      >
        <select
          value={value}
          onChange={(e) => change(e.target.value)}
          disabled={state.loading}
        >
          <option value="">全部類別</option>
          {value &&
            !state.data?.items.some((item) => item.subcategory === value) && (
              <option value={value}>{value}</option>
            )}
          {state.data?.items.map((item) => (
            <option key={item.subcategory} value={item.subcategory}>
              {item.subcategory}（{item.count} 筆）
            </option>
          ))}
        </select>
      </Field>
      {state.data && (offset > 0 || state.data.items.length === 20) && (
        <Pagination
          offset={offset}
          count={state.data.items.length}
          change={setOffset}
        />
      )}
    </>
  );
}
function SampleSelect({
  value,
  change,
}: {
  value: SampleChoice | null;
  change: (value: SampleChoice | null) => void;
}) {
  const { api } = useSession();
  const [offset, setOffset] = useState(0);
  const state = useQuery(`${api.sessionId}:samples:${offset}`, (signal) =>
    api.request<Page<SampleChoice>>(
      `/api/v1/evaluations/catalog/samples?limit=20&offset=${offset}`,
      { signal },
    ),
  );
  return (
    <>
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      <Field
        label="已有抽樣工作"
        hint="完整沿用成功抽樣的案例快照；不重新抽樣，也不提交 K、seed 或子類別。"
      >
        <select
          required
          disabled={state.loading}
          value={value?.sampling_job_id ?? ""}
          onChange={(e) =>
            change(
              state.data?.items.find(
                (item) => item.sampling_job_id === e.target.value,
              ) ?? null,
            )
          }
        >
          <option value="">
            {state.loading ? "載入抽樣工作…" : "請選擇成功的抽樣工作"}
          </option>
          {value &&
            !state.data?.items.some(
              (item) => item.sampling_job_id === value.sampling_job_id,
            ) && (
              <option value={value.sampling_job_id}>
                {value.sampling_job_id}
              </option>
            )}
          {state.data?.items.map((item) => (
            <option key={item.sampling_job_id} value={item.sampling_job_id}>
              {dateTime(item.created_at)} · {item.case_count} 案例 ·{" "}
              {item.sampling_job_id.slice(0, 8)}
            </option>
          ))}
        </select>
      </Field>
      {state.data && (
        <Pagination
          offset={offset}
          count={state.data.items.length}
          change={setOffset}
        />
      )}
    </>
  );
}
