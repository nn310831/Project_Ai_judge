import { formatJSON } from "../api/json";
import { useState, type FormEvent } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import { useSession } from "../app/session";
import { useQuery } from "../api/useQuery";
import { EvaluationManager } from "./EvaluationManager";
import { ApiError } from "../api/client";
import {
  isUUID,
  statusNames,
  terminal,
  uuidPattern,
  type Page,
  type RunView,
} from "../api/types";
import {
  AuthNotice,
  Badge,
  Button,
  CopyId,
  Dialog,
  EmptyState,
  ErrorState,
  Field,
  Loading,
  PageTitle,
  Pagination,
  Progress,
  dateTime,
  stageText,
} from "../components/ui";

export function RunList({
  compact = false,
  revision = 0,
}: {
  compact?: boolean;
  revision?: number;
}) {
  const { api } = useSession();
  const [params, setParams] = useSearchParams();
  const status = compact ? "" : params.get("status") || "";
  const offset = compact
    ? 0
    : Math.max(0, Math.floor(Number(params.get("offset")) || 0));
  const limit = compact ? 5 : 20;
  const path = `/api/v1/evaluations?limit=${limit}&offset=${offset}${status ? `&status=${encodeURIComponent(status)}` : ""}`;
  const state = useQuery(`${api.sessionId}:${path}:${revision}`, (signal) =>
    api.request<Page<RunView>>(path, { signal }),
  );
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h2>{compact ? "近期評測" : "評測紀錄"}</h2>
          <p>從資料庫讀取已保存的任務。</p>
        </div>
        {compact ? (
          <Link to="/runs" className="text-link">
            查看全部 →
          </Link>
        ) : (
          <Button onClick={state.refresh}>重新整理</Button>
        )}
      </div>
      {!compact && (
        <Field label="狀態篩選">
          <select
            value={status}
            onChange={(e) =>
              setParams(e.target.value ? { status: e.target.value } : {})
            }
          >
            <option value="">全部狀態</option>
            {[
              "queued",
              "running",
              "succeeded",
              "partial",
              "failed",
              "interrupted",
            ].map((value) => (
              <option value={value} key={value}>
                {statusNames[value]}
              </option>
            ))}
          </select>
        </Field>
      )}
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {state.data &&
        (state.data.items.length === 0 ? (
          <EmptyState
            title={status ? "沒有符合條件的任務" : "尚無評測紀錄"}
            action={
              <Link to="/new" className="button primary">
                新建評測
              </Link>
            }
          >
            新任務提交後將出現在這裡；已有任務可使用 ID 查詢。
          </EmptyState>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>受測模型／任務</th>
                  <th>狀態</th>
                  <th>階段與進度</th>
                  <th>更新時間</th>
                </tr>
              </thead>
              <tbody>
                {state.data.items.map((run) => (
                  <tr key={run.run_id}>
                    <td>
                      <Link className="table-title" to={`/runs/${run.run_id}`}>
                        {run.configuration.target.model}
                      </Link>
                      <small>
                        <code>{run.run_id.slice(0, 8)}</code> ·{" "}
                        {run.configuration.request.target_mock ||
                        run.configuration.request.path_a.use_mock ||
                        run.configuration.request.path_b_mock
                          ? "含 mock"
                          : "真實模型模式"}
                      </small>
                    </td>
                    <td>
                      <Badge status={run.status} />
                    </td>
                    <td>
                      {stageText(run.stage)}
                      <small>
                        {run.completed_cases} / {run.total_cases ?? "—"} 案例
                      </small>
                    </td>
                    <td className="nowrap">{dateTime(run.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      {!compact && state.data && (
        <Pagination
          offset={offset}
          count={state.data.items.length}
          change={(value) =>
            setParams({ ...(status ? { status } : {}), offset: String(value) })
          }
        />
      )}
    </section>
  );
}
export function History() {
  const { connected } = useSession();
  const [id, setId] = useState("");
  const [managerOpen, setManagerOpen] = useState(false);
  const [revision, setRevision] = useState(0);
  const navigate = useNavigate();
  function search(event: FormEvent) {
    event.preventDefault();
    navigate(`/runs/${id}`);
  }
  return (
    <>
      <PageTitle
        eyebrow="EVALUATION HISTORY"
        title="評測紀錄"
        description="接續進行中的評測，或查回已保存的任務。"
        action={
          <div className="actions">
            <Button onClick={() => setManagerOpen(true)}>管理評測紀錄</Button>
            <Link to="/new" className="button primary">
              ＋ 新建評測
            </Link>
          </div>
        }
      />
      {connected ? (
        <>
          <form onSubmit={search} className="panel inline-form">
            <Field label="以完整 run_id 查詢">
              <input
                value={id}
                onChange={(e) => setId(e.target.value.trim())}
                pattern={uuidPattern}
                required
                placeholder="輸入任務 UUID"
                spellCheck={false}
              />
            </Field>
            <Button type="submit">查詢任務</Button>
          </form>
          <RunList revision={revision} />
          <EvaluationManager
            open={managerOpen}
            revision={revision}
            onClose={() => setManagerOpen(false)}
            onChanged={() => setRevision((value) => value + 1)}
          />
        </>
      ) : (
        <AuthNotice />
      )}
    </>
  );
}
export function RunPage() {
  const { connected } = useSession();
  const { id = "" } = useParams();
  if (!connected) return <AuthNotice />;
  if (!isUUID(id))
    return (
      <EmptyState
        title="任務 ID 格式不正確"
        action={<Link to="/runs">返回評測紀錄</Link>}
      >
        請使用完整 UUID 查詢。
      </EmptyState>
    );
  return <RunDetail key={id} id={id} />;
}
function RunDetail({ id }: { id: string }) {
  const { api } = useSession();
  const [raw, setRaw] = useState(false);
  const state = useQuery(
    `${api.sessionId}:run:${id}`,
    (signal) => api.request<RunView>(`/api/v1/evaluations/${id}`, { signal }),
    (run) => !terminal(run.status),
  );
  const run = state.data;
  return (
    <>
      <Link className="back-link" to="/runs">
        ← 評測紀錄
      </Link>
      <PageTitle
        eyebrow="EVALUATION RUN"
        title={run ? run.configuration.target.model : "任務進度"}
        description="進度由 worker 保存；關閉此頁不會取消後端任務。"
        action={<Button onClick={state.refresh}>重新整理</Button>}
      />
      <CopyId value={id} />
      {state.loading && <Loading />}
      {state.error != null && (
        <>
          <ErrorState error={state.error} retry={state.refresh} />
          {run && (
            <p className="notice attention">
              目前顯示最後取得的資料，可能已過期；不代表任務失敗。系統將退避重試。
            </p>
          )}
        </>
      )}
      {run && (
        <>
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>任務進度</h2>
                <p>{stageText(run.stage)}</p>
              </div>
              <Badge status={run.status} />
            </div>
            <Progress total={run.total_cases} completed={run.completed_cases} />
            <div className="meta-row">
              <span>失敗案例 {run.failed_cases}</span>
              <span>最後更新 {dateTime(run.updated_at)}</span>
              <span>
                {terminal(run.status)
                  ? "已停止自動查詢"
                  : "每次查詢完成後約 3 秒更新"}
              </span>
            </div>
            {run.error && <ErrorState error={new ApiError(run.error)} />}
            <ol className="stage-list">
              {Object.entries(run.stages).map(([name, stage]) => (
                <li key={name}>
                  <div>
                    <strong>{stageText(name)}</strong>
                    <small>
                      {stage.updated_at
                        ? dateTime(stage.updated_at)
                        : "時間未提供"}
                    </small>
                  </div>
                  <Badge status={stage.status} />
                  {stage.error && <code>{stage.error}</code>}
                </li>
              ))}
            </ol>
          </section>
          <section className="panel result-entry">
            <div>
              <h2>已保存的結果</h2>
              <p>可查看逐輪證據、雙軌判定、統計指標與已保存報告。</p>
            </div>
            <div className="actions">
              <Link className="button primary" to={`/runs/${id}/results`}>
                開啟結果工作台
              </Link>
              <Button onClick={() => setRaw(true)}>原始結果資料</Button>
            </div>
          </section>
          <section className="panel">
            <h2>本次設定快照</h2>
            <dl className="facts">
              <div>
                <dt>Provider／模型</dt>
                <dd>
                  {run.configuration.target.provider} /{" "}
                  {run.configuration.target.model}
                </dd>
              </div>
              <div>
                <dt>資料來源</dt>
                <dd>
                  {run.configuration.request.sampling_job_id
                    ? `已保存抽樣 ${run.configuration.request.sampling_job_id}`
                    : `K-DPP · ${run.configuration.request.subcategory ?? "全部類別"}`}
                </dd>
              </div>
              <div>
                <dt>Sliding Window</dt>
                <dd>
                  {run.configuration.request.sliding_window
                    ? `開啟 · ${run.configuration.target.window_turns} 輪`
                    : "關閉"}
                </dd>
              </div>
              <div>
                <dt>模型模式</dt>
                <dd>
                  受測 {run.configuration.request.target_mock ? "mock" : "真實"}{" "}
                  · Path A{" "}
                  {run.configuration.request.path_a.use_mock ? "mock" : "真實"}{" "}
                  · Path B{" "}
                  {run.configuration.request.path_b_mock ? "mock" : "真實"}
                </dd>
              </div>
              <div>
                <dt>AffordRank 正式驗收</dt>
                <dd>
                  {run.configuration.affordrank_validation_reference ||
                    "尚無驗收紀錄，不能視為正式驗收通過"}
                </dd>
              </div>
            </dl>
            <details>
              <summary>完整公開設定快照</summary>
              <pre>{formatJSON(run.configuration)}</pre>
            </details>
          </section>
          <Dialog
            open={raw}
            title="已保存的原始結果"
            onClose={() => setRaw(false)}
          >
            {raw && <RawResults id={id} />}
            <Button onClick={() => setRaw(false)}>關閉</Button>
          </Dialog>
        </>
      )}
    </>
  );
}
function RawResults({ id }: { id: string }) {
  const { api } = useSession();
  const [offset, setOffset] = useState(0);
  const state = useQuery(`${api.sessionId}:raw:${id}:${offset}`, (signal) =>
    api.request<Page<unknown>>(
      `/api/v1/evaluations/${id}/results?limit=20&offset=${offset}`,
      { signal },
    ),
  );
  return (
    <>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {state.data && (
        <>
          <pre>{formatJSON(state.data.items)}</pre>
          <Pagination
            offset={offset}
            count={state.data.items.length}
            change={setOffset}
          />
        </>
      )}
    </>
  );
}
