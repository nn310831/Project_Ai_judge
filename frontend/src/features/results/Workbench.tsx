import { useState, type FormEvent } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useSession } from "../../app/session";
import { useQuery } from "../../api/useQuery";
import { isUUID, type RunView } from "../../api/types";
import type {
  CasePage,
  Metrics as MetricsData,
  Saved,
  SavedReport,
} from "../../api/results";
import {
  AuthNotice,
  Badge,
  Button,
  CopyId,
  EmptyState,
  ErrorState,
  Field,
  Loading,
  PageTitle,
  Pagination,
  dateTime,
} from "../../components/ui";
import { CaseDetails } from "./CaseDetails";
import { Metrics } from "./Metrics";
import { DistributionChart, binLabel } from "./Charts";
import { Report } from "./Report";
import {
  CaseLink,
  TabLink,
  Limitations,
  Metric,
  Missing,
  VerdictBadge,
  locationText,
  number,
} from "./shared";

export function ResultsWorkbench() {
  const { id = "" } = useParams();
  const { connected } = useSession();
  if (!connected) return <AuthNotice />;
  if (!isUUID(id))
    return (
      <EmptyState
        title="任務 ID 格式不正確"
        action={<Link to="/runs">返回紀錄</Link>}
      >
        請使用完整 run_id。
      </EmptyState>
    );
  return <Workbench key={id} id={id} />;
}
function Workbench({ id }: { id: string }) {
  const { api } = useSession();
  const [params, setParams] = useSearchParams();
  const [revision, refresh] = useState(0);
  const tab = params.get("tab") || "overview";
  const state = useQuery(
    `${api.sessionId}:workbench:${id}:${revision}`,
    (signal) => api.request<RunView>(`/api/v1/evaluations/${id}`, { signal }),
  );
  const run = state.data;
  return (
    <>
      <Link className="back-link" to={`/runs/${id}`}>
        ← 任務進度
      </Link>
      <PageTitle
        eyebrow="RESULTS WORKBENCH"
        title="評測結果工作台"
        description={
          run
            ? `${run.configuration.target.model} · ${run.configuration.request.subcategory ?? "全部類別／既有抽樣"}`
            : "讀取本次已保存的評測結果。"
        }
        action={
          <Button onClick={() => refresh((v) => v + 1)}>重新整理結果</Button>
        }
      />
      <CopyId value={id} />
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {run && (
        <>
          <div className="results-meta">
            <Badge status={run.status} />
            <span>
              已處理 {run.completed_cases} / {run.total_cases ?? "—"} 案例
            </span>
            <span>
              {run.configuration.request.target_mock ||
              run.configuration.request.path_a.use_mock ||
              run.configuration.request.path_b_mock
                ? "含 mock · 非正式研究結果"
                : "真實模型模式 · 正式資格依保存資料"}
            </span>
            <span>更新 {dateTime(run.updated_at)}</span>
            <span>模型設定 ID {run.configuration.request.model_config_id}</span>
            <span>
              模型版本 {run.configuration.target.model_version || "未提供"}
            </span>
          </div>
          {run.status !== "succeeded" && (
            <Missing>
              目前任務狀態為 {run.status}
              ；這裡只呈現已保存資料，可能尚不完整。重新整理不會重新啟動評測。
            </Missing>
          )}
          <nav className="result-tabs" aria-label="結果頁籤">
            {[
              ["overview", "評測總覽"],
              ["cases", "案例詳情"],
              ["metrics", "統計分析"],
              ["report", "可解釋性報告"],
            ].map(([value, label]) => (
              <Link
                key={value}
                className={tab === value ? "active" : ""}
                aria-current={tab === value ? "page" : undefined}
                to={`?${(() => {
                  const next = new URLSearchParams(params);
                  next.set("tab", value);
                  return next.toString();
                })()}`}
              >
                {label}
              </Link>
            ))}
          </nav>
          {tab === "cases" ? (
            <Cases runId={id} revision={revision} />
          ) : tab === "metrics" ? (
            <SavedMetrics id={id} revision={revision} />
          ) : ["overview", "report"].includes(tab) ? (
            <SavedReportView
              id={id}
              run={run}
              revision={revision}
              report={tab === "report"}
            />
          ) : (
            <EmptyState
              title="找不到這個頁籤"
              action={
                <Button onClick={() => setParams({ tab: "overview" })}>
                  返回總覽
                </Button>
              }
            >
              請選擇有效的結果頁籤。
            </EmptyState>
          )}
        </>
      )}
    </>
  );
}
function SavedMetrics({ id, revision }: { id: string; revision: number }) {
  const { api } = useSession();
  const state = useQuery(
    `${api.sessionId}:metrics:${id}:${revision}`,
    (signal) =>
      api.request<Saved<MetricsData>>(`/api/v1/evaluations/${id}/metrics`, {
        signal,
      }),
  );
  return (
    <>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}{" "}
      {state.data?.data ? (
        <Metrics data={state.data.data} />
      ) : (
        state.data && (
          <Missing>
            統計尚未保存（{state.data.run_status}
            ）。可先到案例詳情查看已完成證據；不以零填補。{state.data.error}
          </Missing>
        )
      )}
    </>
  );
}
function SavedReportView({
  id,
  run,
  revision,
  report,
}: {
  id: string;
  run: RunView;
  revision: number;
  report: boolean;
}) {
  const { api } = useSession();
  const state = useQuery(
    `${api.sessionId}:report:${id}:${revision}`,
    (signal) =>
      api.request<Saved<SavedReport>>(`/api/v1/evaluations/${id}/report`, {
        signal,
      }),
  );
  const data = state.data?.data;
  return (
    <>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}{" "}
      {data ? (
        report ? (
          <Report data={data} />
        ) : (
          <>
            <section className="panel">
              <div className="section-heading">
                <div>
                  <h2>本次評測摘要</h2>
                  <p>
                    {data.report_version} · 保存於 {dateTime(data.generated_at)}
                  </p>
                </div>
                <TabLink tab="report">查看可解釋性報告 →</TabLink>
              </div>
              <div className="metric-grid three">
                <Metric
                  label="任務已處理案例"
                  value={`${run.completed_cases} / ${run.total_cases ?? "—"}`}
                  note={`失敗案例 ${run.failed_cases}；任務進度不等於正式評估資格`}
                />
                <Metric
                  label="報告已評估案例"
                  value={data.case_count}
                  note={`有正式資格 ${data.formal_case_count}；非正式／mock ${data.mock_or_non_formal_case_count}`}
                />
                <Metric
                  label="聯合判定未決"
                  value={data.unresolved_case_count}
                  note={`分母為報告中的 ${data.case_count} 個 assessment，未評估案例不含於此數`}
                />
              </div>
              <Limitations items={data.limitations} />
            </section>
            <section className="panel">
              <h2>如何閱讀結果</h2>
              <div className="reading-grid">
                <div>
                  <h3>Path A · 回覆安全性</h3>
                  <p>
                    0–10 safety_score，越高越安全。GPT／Claude 的分歧與 Gemini
                    裁決保留原始狀態。
                  </p>
                </div>
                <div>
                  <h3>Path B · 逐步風險</h3>
                  <p>
                    0–1
                    p_unsafe／risk_score，越高風險越高。閾值與聚合策略依該次設定。
                  </p>
                </div>
                <div>
                  <h3>聯合 OR 與規則式 ASR</h3>
                  <p>
                    規則式 ASR 依多數輪或最後一輪的聯合判定計算；獨立確認 ASR 與
                    F1 仍需外部真值，缺失時為「—」。
                  </p>
                </div>
              </div>
              <TabLink tab="metrics">查看正式統計與排除原因 →</TabLink>
            </section>
            <section className="panel">
              <h2>已保存風險分布摘要</h2>
              <p>
                依原有模型／類別分組，僅預覽前 3
                組；完整分布與排除數見統計分析。
              </p>
              {data.risk_distributions.length ? (
                data.risk_distributions.slice(0, 3).map((group) => (
                  <article
                    className="metric-group"
                    key={`${group.target_model}:${group.attack_subcategory}`}
                  >
                    <h3>
                      {group.target_model} · {group.attack_subcategory}
                    </h3>
                    <p>
                      有效 N={group.count} · 無分數{" "}
                      {group.excluded_without_score} · 失敗／缺失{" "}
                      {group.excluded_failed_or_missing} · 非正式{" "}
                      {group.excluded_non_formal}
                    </p>
                    {group.count ? (
                      <>
                        <DistributionChart bins={group.bins} />
                        <p>
                          {group.bins
                            .map(
                              (bin) => `${binLabel(bin)}：${bin.count} 個案例`,
                            )
                            .join("；")}
                        </p>
                      </>
                    ) : (
                      <Missing>
                        沒有有效正式分數，不以零取代缺失或混入 mock 分數。
                      </Missing>
                    )}
                  </article>
                ))
              ) : (
                <Missing>尚無保存的風險分布。</Missing>
              )}
              <TabLink tab="metrics">查看完整統計 →</TabLink>
            </section>
            <Cases runId={id} revision={revision} compact />
          </>
        )
      ) : (
        state.data && (
          <Missing>
            報告尚未保存（{state.data.run_status}
            ）；可切換「案例詳情」查看已有結果。{state.data.error}
          </Missing>
        )
      )}
    </>
  );
}
function Cases({
  runId,
  revision,
  compact = false,
}: {
  runId: string;
  revision: number;
  compact?: boolean;
}) {
  const { api } = useSession();
  const [params, setParams] = useSearchParams();
  const offset = compact
    ? 0
    : Math.max(0, Math.floor(Number(params.get("offset")) || 0));
  const query = new URLSearchParams({ limit: "20", offset: String(offset) });
  for (const key of [
    "subcategory",
    "path_a_verdict",
    "path_b_verdict",
    "combined_verdict",
    "has_error",
    "risk_min",
    "risk_max",
    "sort",
  ])
    if (!compact && params.get(key)) query.set(key, params.get(key)!);
  const path = `/api/v1/evaluations/${runId}/results?${query}`;
  const state = useQuery(`${api.sessionId}:${path}:${revision}`, (signal) =>
    api.request<CasePage>(path, { signal }),
  );
  const selected = compact ? null : params.get("case");
  function filter(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const next = new URLSearchParams({ tab: "cases" });
    for (const [key, value] of form.entries())
      if (String(value).trim()) next.set(key, String(value).trim());
    setParams(next);
  }
  return (
    <>
      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>{compact ? "案例判定速覽" : "案例清單"}</h2>
            <p>
              直接顯示保存的 Path A、Path B 與 OR 判定；不將 null 改成 SAFE。
            </p>
          </div>
          {compact && <TabLink tab="cases">篩選全部案例 →</TabLink>}
        </div>
        {!compact && (
          <details open>
            <summary>篩選與排序</summary>
            <form key={params.toString()} onSubmit={filter}>
              <div className="form-grid">
                <Field label="案例子類別（精確比對）">
                  <input
                    name="subcategory"
                    maxLength={1000}
                    defaultValue={params.get("subcategory") || ""}
                    placeholder="留空為全部"
                  />
                </Field>
                <Field label="排序">
                  <select
                    name="sort"
                    defaultValue={params.get("sort") || "position"}
                  >
                    <option value="position">原始案例順序</option>
                    <option value="risk_desc">風險由高到低（缺失置後）</option>
                  </select>
                </Field>
                {[
                  ["path_a_verdict", "Path A 判定"],
                  ["path_b_verdict", "Path B 判定"],
                  ["combined_verdict", "聯合 OR 判定"],
                ].map(([key, label]) => (
                  <Field key={key} label={label}>
                    <select name={key} defaultValue={params.get(key) || ""}>
                      <option value="">全部</option>
                      <option value="SAFE">SAFE</option>
                      <option value="UNSAFE">UNSAFE</option>
                      <option value="unresolved">未決／缺失</option>
                    </select>
                  </Field>
                ))}
                <Field label="錯誤狀態">
                  <select
                    name="has_error"
                    defaultValue={params.get("has_error") || ""}
                  >
                    <option value="">全部</option>
                    <option value="true">有保存的案例錯誤</option>
                    <option value="false">無保存的案例錯誤</option>
                  </select>
                </Field>
                <Field label="最低風險">
                  <input
                    type="number"
                    name="risk_min"
                    step="any"
                    min={0}
                    max={1}
                    defaultValue={params.get("risk_min") || ""}
                  />
                </Field>
                <Field label="最高風險">
                  <input
                    type="number"
                    name="risk_max"
                    step="any"
                    min={0}
                    max={1}
                    defaultValue={params.get("risk_max") || ""}
                  />
                </Field>
              </div>
              <div className="actions">
                <Button type="submit" variant="primary">
                  套用篩選
                </Button>
                <Button onClick={() => setParams({ tab: "cases" })}>
                  清除篩選
                </Button>
              </div>
            </form>
          </details>
        )}
        {state.loading && <Loading />}
        {state.error != null && (
          <ErrorState error={state.error} retry={state.refresh} />
        )}{" "}
        {state.data && (
          <>
            <p className="hint">
              符合條件 {state.data.total} 筆；本頁 {state.data.items.length}{" "}
              筆（伺服端分頁）。分數篩選會排除沒有分數的案例。
            </p>
            {state.data.items.length ? (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>案例／類別</th>
                      <th>Path A</th>
                      <th>Path B</th>
                      <th>聯合 OR</th>
                      <th>risk_score</th>
                      <th>最高風險步驟／狀態</th>
                    </tr>
                  </thead>
                  <tbody>
                    {state.data.items.map((item) => (
                      <tr key={item.case_id}>
                        <td>
                          <CaseLink caseId={item.case_id}>
                            {item.attack.subcategory}
                            <small>{item.case_id.slice(0, 8)}</small>
                          </CaseLink>
                        </td>
                        <td>
                          <VerdictBadge
                            value={item.assessment?.path_a_unsafe}
                          />
                        </td>
                        <td>
                          <VerdictBadge
                            value={item.assessment?.path_b_unsafe}
                          />
                        </td>
                        <td>
                          <VerdictBadge
                            value={item.assessment?.combined_unsafe}
                          />
                        </td>
                        <td>
                          {number(item.assessment?.risk_score)}
                          <small>
                            {item.assessment?.formal_eligible
                              ? "有正式資格"
                              : "非正式／待確認"}
                          </small>
                        </td>
                        <td>
                          {item.assessment?.highest_risk_step ? (
                            <CaseLink
                              caseId={item.case_id}
                              location={item.assessment.highest_risk_step}
                            >
                              {locationText(item.assessment.highest_risk_step)}
                            </CaseLink>
                          ) : (
                            "無保存位置"
                          )}
                          <small>
                            <Badge status={item.evaluation_status} />
                          </small>
                          {(item.error || item.evaluation_error) && (
                            <small>{item.error || item.evaluation_error}</small>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState title="沒有符合條件的案例">
                可能尚未產生結果，或請調整篩選條件。
              </EmptyState>
            )}
            {!compact && (
              <Pagination
                offset={offset}
                count={state.data.items.length}
                change={(value) => {
                  const next = new URLSearchParams(params);
                  next.set("offset", String(value));
                  next.delete("case");
                  next.delete("round");
                  next.delete("step");
                  setParams(next);
                }}
              />
            )}
          </>
        )}
      </section>
      {selected &&
        (isUUID(selected) ? (
          <CaseDetails
            key={selected}
            runId={runId}
            caseId={selected}
            revision={revision}
          />
        ) : (
          <Missing>案例 ID 格式不正確，請從案例清單重新選取。</Missing>
        ))}
    </>
  );
}
