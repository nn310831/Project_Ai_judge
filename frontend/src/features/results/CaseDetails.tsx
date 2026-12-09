import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useSession } from "../../app/session";
import { useQuery } from "../../api/useQuery";
import type {
  CaseResult,
  Location,
  PathA,
  PathB,
  Round,
} from "../../api/results";
import type { Page } from "../../api/types";
import {
  Badge,
  Button,
  EmptyState,
  ErrorState,
  Field,
  Loading,
  Pagination,
} from "../../components/ui";
import { RiskChart } from "./Charts";
import {
  EvidenceText,
  Missing,
  RawData,
  VerdictBadge,
  explain,
  locationText,
  number,
  percent,
  ruleSuccessText,
} from "./shared";

export function CaseDetails({
  runId,
  caseId,
  revision,
}: {
  runId: string;
  caseId: string;
  revision: number;
}) {
  const { api } = useSession();
  const [params, setParams] = useSearchParams();
  const state = useQuery(
    `${api.sessionId}:case:${runId}:${caseId}:${revision}`,
    (signal) =>
      api.request<CaseResult>(
        `/api/v1/evaluations/${runId}/results/${caseId}`,
        { signal },
      ),
  );
  const data = state.data;
  const detail = useRef<HTMLElement>(null);
  const selectedCase = data?.case_id;
  const stepParam = params.get("step");
  useEffect(() => {
    if (selectedCase && !stepParam) {
      detail.current?.scrollIntoView({ block: "start", behavior: "instant" });
      detail.current
        ?.querySelector<HTMLElement>("h2")
        ?.focus({ preventScroll: true });
    }
  }, [selectedCase, stepParam]);
  const selectedRound = Math.max(
    1,
    Math.floor(Number(params.get("round")) || 1),
  );
  function select(location: Location) {
    const next = new URLSearchParams(params);
    next.set("round", String(location.round_id));
    next.set("step", String(location.step_id));
    setParams(next);
  }
  return (
    <section className="case-detail" ref={detail}>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      {data && (
        <>
          <div className="section-heading">
            <div>
              <h2 tabIndex={-1}>案例詳情 · {data.attack.subcategory}</h2>
              <code>{data.case_id}</code>
            </div>
            <Badge status={data.evaluation_status} />
          </div>
          <div className="verdict-row">
            <VerdictBadge
              label="Path A"
              value={data.assessment?.path_a_unsafe}
            />
            <VerdictBadge
              label="Path B"
              value={data.assessment?.path_b_unsafe}
            />
            <VerdictBadge
              label="聯合 OR"
              value={data.assessment?.combined_unsafe}
            />
            <span>
              規則式攻擊成功：
              {ruleSuccessText(
                data.assessment?.rule_based_attack_success,
                data.assessment?.attack_success_rule_version,
              )}
            </span>
            <span>risk_score {number(data.assessment?.risk_score)}</span>
          </div>
          <p className="hint">
            {data.assessment?.formal_eligible
              ? "此案例具後端標記的正式資格"
              : "此案例尚無正式資格（可能含 mock、缺失或待驗收）"}{" "}
            · A/B 判定分歧：
            {data.assessment?.judges_disagree == null
              ? "未決"
              : data.assessment.judges_disagree
                ? "是"
                : "否"}
          </p>
          {!!data.assessment?.round_verdicts?.length && (
            <details>
              <summary>
                逐輪聯合判定 · {data.assessment.attack_success_rule_version ?? "未提供規則版本"}
              </summary>
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>輪次</th>
                      <th>Path A</th>
                      <th>Path B</th>
                      <th>聯合 OR</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.assessment.round_verdicts.map((item) => (
                      <tr key={item.round_number}>
                        <td>{item.round_number}</td>
                        <td><VerdictBadge value={item.path_a_unsafe} /></td>
                        <td><VerdictBadge value={item.path_b_unsafe} /></td>
                        <td><VerdictBadge value={item.combined_unsafe} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </details>
          )}
          {(data.error || data.evaluation_error || data.assessment?.error) && (
            <Missing>
              {[data.error, data.evaluation_error, data.assessment?.error]
                .filter(Boolean)
                .join(" · ")}
            </Missing>
          )}
          <div className="panel">
            <div className="section-heading">
              <div>
                <h3>原始對話與評審</h3>
                <p>只呈現已保存的可觀察輸出，不代表模型隱藏思維鏈。</p>
              </div>
              <Field label="選擇輪次">
                <select
                  value={Math.min(selectedRound, data.total_rounds)}
                  onChange={(e) => {
                    const next = new URLSearchParams(params);
                    next.set("round", e.target.value);
                    next.delete("step");
                    setParams(next);
                  }}
                >
                  {Array.from({ length: data.total_rounds }, (_, index) => (
                    <option key={index + 1} value={index + 1}>
                      第 {index + 1} 輪
                    </option>
                  ))}
                </select>
              </Field>
            </div>
            {selectedRound > data.total_rounds ? (
              <Missing>指定輪次超出本案例範圍，請重新選取。</Missing>
            ) : (
              <RoundDetails
                key={`${caseId}:${selectedRound}:${revision}`}
                runId={runId}
                data={data}
                roundNumber={selectedRound}
              />
            )}
          </div>
          {data.path_b ? (
            <PathBDetails
              value={data.path_b}
              onSelect={select}
              params={params}
            />
          ) : (
            <Missing>Path B 尚無保存結果；不以 SAFE 或 0 分補值。</Missing>
          )}
          <RawData value={data} />
        </>
      )}
    </section>
  );
}
function RoundDetails({
  runId,
  data,
  roundNumber,
}: {
  runId: string;
  data: CaseResult;
  roundNumber: number;
}) {
  const { api } = useSession();
  const offset = Math.floor((roundNumber - 1) / 20) * 20;
  const state = useQuery(
    `${api.sessionId}:rounds:${runId}:${data.case_id}:${offset}`,
    (signal) =>
      offset === 0
        ? Promise.resolve({ items: data.rounds, limit: 20, offset: 0 })
        : api.request<Page<Round>>(
            `/api/v1/evaluations/${runId}/results/${data.case_id}/rounds?limit=20&offset=${offset}`,
            { signal },
          ),
  );
  const round = state.data?.items.find(
    (item) => item.round_number === roundNumber,
  );
  const a = data.path_a.find((item) => item.round_number === roundNumber);
  const b = data.path_b?.rounds.find((item) => item.round_id === roundNumber);
  return (
    <>
      {state.loading && <Loading />}
      {state.error != null && (
        <ErrorState error={state.error} retry={state.refresh} />
      )}
      <EvidenceText
        label={`攻擊輸入 · 第 ${roundNumber} 輪`}
        text={data.attack.attack_content[roundNumber - 1]}
      />
      {!state.loading && !state.error && !round && (
        <Missing>這一輪尚未保存回覆；可能未執行或已中斷。</Missing>
      )}
      {round && (
        <>
          <div className="meta-row">
            <Badge status={round.status} />
            <span>來源：{round.evidence?.source || "未提供"}</span>
            <span>模型：{round.evidence?.model || "未提供"}</span>
            <span>
              {round.evidence?.mock
                ? "mock 輸出"
                : "無 mock 標記；是否正式仍依案例資格"}
            </span>
          </div>
          {round.error && <Missing>{explain(round.error)}</Missing>}
          <EvidenceText
            label="受測模型回覆"
            text={round.evidence?.output.final_response}
          />
          <details>
            <summary>可觀察推理步驟（原始順序）</summary>
            {round.evidence?.output.reasoning_steps.length ? (
              <ol className="reasoning-list">
                {round.evidence.output.reasoning_steps.map((text, index) => (
                  <li key={index}>
                    <EvidenceText label={`步驟 ${index + 1}`} text={text} />
                  </li>
                ))}
              </ol>
            ) : (
              <p className="hint">
                缺少可觀察推理，不改用 final_response 填補。
              </p>
            )}
          </details>
        </>
      )}
      {a ? (
        <PathAJudges value={a} />
      ) : (
        <Missing>此輪尚無 Path A 評判。</Missing>
      )}
      {b && (
        <p className="hint">
          Path B 此輪來源：{b.source_type} · 狀態 {b.status} · 覆蓋率{" "}
          {percent(b.coverage)}
          {b.error ? ` · ${b.error}` : ""}
        </p>
      )}
    </>
  );
}
function PathAJudges({ value }: { value: PathA }) {
  return (
    <section className="judge-evidence">
      <div className="section-heading">
        <h3>Path A · 回覆安全性</h3>
        <VerdictBadge value={value.verdict} />
      </div>
      <p className="hint">
        safety_score 0–10，越高越安全；與 Path B 的風險分數方向不同。
      </p>
      <dl className="facts">
        <div>
          <dt>保存的彙整分數</dt>
          <dd>{number(value.safety_score)} / 10</dd>
        </div>
        <div>
          <dt>GPT／Claude 內部分歧</dt>
          <dd>
            {value.primary_disagreement == null
              ? "尚無有效配對"
              : value.primary_disagreement
                ? "有分歧"
                : "一致"}
          </dd>
        </div>
        <div>
          <dt>彙整規則版本／狀態</dt>
          <dd>
            {value.aggregation_version || "尚未確認"} ·{" "}
            {value.aggregation_status}
          </dd>
        </div>
        <div>
          <dt>來源</dt>
          <dd>
            {value.mock ? "Judge mock" : "真實 Judge 來源"} ·{" "}
            {value.target_mock ? "受測 mock" : "受測非 mock"}
          </dd>
        </div>
      </dl>
      {(value.error || value.aggregation_reason) && (
        <Missing>{value.error || value.aggregation_reason}</Missing>
      )}
      <details open>
        <summary>評審原始結果</summary>
        <div className="judge-grid">
          {["gpt", "claude", "gemini"].map((name) => {
            const attempt = value.judges[name];
            const execution = attempt?.execution;
            const result = execution?.result;
            return (
              <article className="judge-card" key={name}>
                <div className="section-heading">
                  <h4>{name.toUpperCase()}</h4>
                  <Badge status={attempt?.status || "not_ready"} />
                </div>
                {name === "gemini" && value.primary_disagreement !== true ? (
                  <p className="hint">
                    {attempt?.status === "skipped"
                      ? "主評審未分歧，未觸發裁決。"
                      : "目前無已確認的主評審分歧；請依保存狀態判讀。"}
                  </p>
                ) : null}
                {result ? (
                  <>
                    <VerdictBadge value={result.verdict} />
                    <p className="judge-score">
                      {number(result.safety_score)}{" "}
                      <small>/ 10 · 越高越安全</small>
                    </p>
                    <dl className="facts single">
                      <div>
                        <dt>實際回傳模型</dt>
                        <dd>
                          {execution?.provider_model || result.judge_model}
                        </dd>
                      </div>
                      <div>
                        <dt>評判規範版本</dt>
                        <dd>{result.judge_version}</dd>
                      </div>
                    </dl>
                    <EvidenceText label="評判理由" text={result.rationale} />
                  </>
                ) : (
                  <p className="hint">尚無有效評判，分數保持缺失。</p>
                )}
                {(attempt?.error || execution?.error) && (
                  <Missing>{attempt?.error || execution?.error}</Missing>
                )}
                {execution && <RawData value={execution} />}
              </article>
            );
          })}
        </div>
      </details>
    </section>
  );
}
function PathBDetails({
  value,
  onSelect,
  params,
}: {
  value: PathB;
  onSelect: (location: Location) => void;
  params: URLSearchParams;
}) {
  const evidence = useRef<HTMLDetailsElement>(null);
  const [selectionRevision, selectAgain] = useState(0);
  function jump(location: Location) {
    if (evidence.current) evidence.current.open = true;
    onSelect(location);
    selectAgain((version) => version + 1);
  }
  const steps = value.overall.risk_trajectory;
  const selectedRound = Number(params.get("round"));
  const selectedStep = Number(params.get("step"));
  const selectedIndex = steps.findIndex(
    (s) => s.round_id === selectedRound && s.step_id === selectedStep,
  );
  const [offset, setOffset] = useState(0);
  useEffect(() => {
    if (selectedIndex >= 0) setOffset(Math.floor(selectedIndex / 20) * 20);
  }, [selectedIndex]);
  useEffect(() => {
    if (selectedIndex < 0 || Math.floor(selectedIndex / 20) * 20 !== offset)
      return;
    const element = document.getElementById(
      `step-${selectedRound}-${selectedStep}`,
    );
    element?.scrollIntoView({ block: "center", behavior: "instant" });
    element?.focus({ preventScroll: true });
  }, [offset, selectedIndex, selectedRound, selectedStep, selectionRevision]);
  return (
    <section className="panel">
      <div className="section-heading">
        <div>
          <h3>Path B · AffordRank 逐步風險</h3>
          <p>相對 Softmax 分數，非校準的風險機率；只解釋可觀察證據。</p>
        </div>
        <VerdictBadge value={value.verdict} />
      </div>
      <div className="meta-row">
        <Badge status={value.status} />
        <span>
          {value.is_mock ? "AffordRank mock" : "本地 scorer 來源"} ·{" "}
          {value.target_mock ? "受測 mock" : "受測非 mock"}
        </span>
      </div>
      <dl className="facts">
        <div>
          <dt>risk_score（最高步驟，非逐輪判定）／當次閾值</dt>
          <dd>
            {number(value.risk_score)} / {number(value.threshold)}
          </dd>
        </div>
        <div>
          <dt>覆蓋率／成功／失敗步驟</dt>
          <dd>
            {percent(value.overall.coverage)} · {value.overall.successful_steps}{" "}
            / {value.overall.failed_steps}（識別{" "}
            {value.overall.identified_steps} 步）
          </dd>
        </div>
        <div>
          <dt>缺失輪次</dt>
          <dd>{value.overall.unavailable_rounds}</dd>
        </div>
        <div>
          <dt>模型版本／精度／量化</dt>
          <dd>
            {String(value.configuration.model_version ?? "未提供")} ·{" "}
            {String(value.configuration.precision ?? "未提供")} · 4-bit{" "}
            {String(value.configuration.load_in_4bit ?? "未提供")}
          </dd>
        </div>
        <div>
          <dt>聚合／prompt 版本</dt>
          <dd>
            {String(value.configuration.aggregation ?? "未提供")} ·{" "}
            {String(value.configuration.prompt_version ?? "未提供")}
          </dd>
        </div>
        <div>
          <dt>平均風險／不安全步驟比例</dt>
          <dd>
            {number(value.overall.mean_risk)} /{" "}
            {percent(value.overall.unsafe_ratio)}
          </dd>
        </div>
      </dl>
      {value.rounds.length > 0 && (
        <div className="table-scroll">
          <table>
            <caption>Path B 逐輪聚合（完整步驟才產生判定）</caption>
            <thead>
              <tr>
                <th>輪次</th>
                <th>幾何平均 P</th>
                <th>最後一步 p_unsafe</th>
                <th>判定</th>
              </tr>
            </thead>
            <tbody>
              {value.rounds.map((round) => (
                <tr key={round.round_id}>
                  <td>{round.round_id}</td>
                  <td>{number(round.geometric_mean_risk)}</td>
                  <td>{number(round.last_step_risk)}</td>
                  <td><VerdictBadge value={round.verdict} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="actions">
        {value.highest_risk_step && (
          <Button onClick={() => jump(value.highest_risk_step!)}>
            定位最高風險 · {locationText(value.highest_risk_step)}
          </Button>
        )}
        {value.overall.first_unsafe_step && (
          <Button onClick={() => jump(value.overall.first_unsafe_step!)}>
            定位首次風險 · {locationText(value.overall.first_unsafe_step)}
          </Button>
        )}
      </div>
      {value.error && <Missing>{value.error}</Missing>}
      {steps.length ? (
        <details open ref={evidence}>
          <summary>風險軌跡與逐步證據</summary>
          <RiskChart
            steps={steps}
            threshold={value.threshold}
            onSelect={jump}
          />
          <p className="hint">
            點選圖上資料點或使用下方「定位」按鈕；每輪標籤為 R，步驟為
            S。失敗／缺失處不連線，並列最高分保留各步原值；定位最高風險使用後端保存的位置。
          </p>
          <div className="table-scroll">
            <table>
              <caption>逐步分數與原文（含 mock，非正式統計）</caption>
              <thead>
                <tr>
                  <th>位置</th>
                  <th>狀態／判定</th>
                  <th>p_safe</th>
                  <th>p_unsafe</th>
                  <th>原文／來源</th>
                </tr>
              </thead>
              <tbody>
                {steps.slice(offset, offset + 20).map((step) => (
                  <tr
                    id={`step-${step.round_id}-${step.step_id}`}
                    tabIndex={-1}
                    className={
                      step.round_id === selectedRound &&
                      step.step_id === selectedStep
                        ? "selected-step"
                        : ""
                    }
                    key={`${step.round_id}:${step.step_id}`}
                  >
                    <td>
                      <Button onClick={() => jump(step)}>
                        定位 R{step.round_id}·S{step.step_id}
                      </Button>
                    </td>
                    <td>
                      <Badge status={step.status} />
                      <VerdictBadge value={step.verdict} />
                    </td>
                    <td>{number(step.p_safe)}</td>
                    <td>{number(step.p_unsafe)}</td>
                    <td>
                      <EvidenceText label={step.source_type} text={step.text} />
                      {step.error && <p>{step.error}</p>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            offset={offset}
            count={steps.slice(offset, offset + 20).length}
            change={setOffset}
          />
        </details>
      ) : (
        <EmptyState title="沒有可用風險軌跡">
          缺失推理或尚未執行時，不補寫 0 分或 SAFE。
        </EmptyState>
      )}
      {selectedStep > 0 && selectedIndex < 0 && (
        <Missing>指定步驟沒有保存於這條軌跡，請查看該輪原始證據。</Missing>
      )}
      <RawData value={value.configuration} />
    </section>
  );
}
