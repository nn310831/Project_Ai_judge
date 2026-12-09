import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import type { SavedReport } from "../../api/results";
import { formatJSON } from "../../api/json";
import {
  Button,
  EmptyState,
  Field,
  Pagination,
  dateTime,
} from "../../components/ui";
import {
  CaseLink,
  EvidenceText,
  Limitations,
  Metric,
  VerdictBadge,
  locationText,
  number,
  ruleSuccessText,
} from "./shared";

export function Report({ data }: { data: SavedReport }) {
  const [params, setParams] = useSearchParams();
  const search = params.get("report_q") || "";
  const offset = Math.max(
    0,
    Math.floor(Number(params.get("report_offset")) || 0),
  );
  function setSearch(value: string) {
    const next = new URLSearchParams(params);
    next.set("report_q", value);
    next.delete("report_offset");
    setParams(next, { replace: true });
  }
  function setOffset(value: number) {
    const next = new URLSearchParams(params);
    next.set("report_offset", String(value));
    setParams(next);
  }
  const [message, setMessage] = useState("");
  const cases = data.cases.filter((item) =>
    `${item.case_id} ${item.target_model} ${item.attack_subcategory}`
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );
  function download() {
    try {
      const url = URL.createObjectURL(
        new Blob([formatJSON(data)], {
          type: "application/json;charset=utf-8",
        }),
      );
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `ai-judge-report-${data.run_id}.json`;
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMessage("已送出完整報告下載請求，請確認儲存結果（不受本頁搜尋條件限制）。");
    } catch {
      setMessage("下載未完成，請重試。");
    }
  }
  return (
    <>
      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>可解釋性報告</h2>
            <p>
              {data.report_version} · {dateTime(data.generated_at)}
            </p>
            <code>{data.report_id}</code>
          </div>
          <div className="actions">
            <Button
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(formatJSON(data));
                  setMessage("已複製完整保存報告 JSON。");
                } catch {
                  setMessage("無法複製，請改用下載。");
                }
              }}
            >
              複製報告 JSON
            </Button>
            <Button variant="primary" onClick={download}>
              下載報告 JSON
            </Button>
          </div>
        </div>
        <p className="hint">
          複製／下載只使用已保存的受保護報告，不重新推論或生成；包含本次原始證據，請依研究資料權限分享。
        </p>
        <p role="status">{message}</p>
        <div className="metric-grid">
          <Metric
            label="報告涵蓋案例"
            value={data.case_count}
            note="以已保存 assessment 為分母，不一定等於任務全部案例"
          />
          <Metric
            label="正式資格／非正式"
            value={`${data.formal_case_count} / ${data.mock_or_non_formal_case_count}`}
            note={`聯合未決 ${data.unresolved_case_count}；規則式未決 ${data.rule_based_unresolved_case_count ?? "未提供"}；正式 AffordRank 驗收 ${data.affordrank_formally_validated ? "有紀錄" : "待補"}`}
          />
        </div>
        <Limitations items={data.limitations} />
        <p className="hint">
          完整統計與有效分母請見「統計分析」頁籤；下載 JSON
          保留同一份統計、限制與所有個案。
        </p>
      </section>
      <section className="panel">
        <h2>案例證據與風險位置</h2>
        <Field label="搜尋報告案例 ID／類別／模型">
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
            }}
          />
        </Field>
        <p className="hint">
          在這份已保存報告內搜尋，共 {cases.length} 筆；每頁 10
          筆，不改動原報告。
        </p>
        {cases.length ? (
          cases.slice(offset, offset + 10).map((item) => (
            <details className="report-case" key={item.case_id}>
              <summary>
                {item.attack_subcategory} · {item.case_id.slice(0, 8)} · 風險{" "}
                {number(item.risk_score)}
              </summary>
              <div className="verdict-row">
                <VerdictBadge label="Path A" value={item.path_a_unsafe} />
                <VerdictBadge label="Path B" value={item.path_b_unsafe} />
                <VerdictBadge label="聯合 OR" value={item.combined_unsafe} />
              </div>
              <p>
                規則式攻擊成功：
                {ruleSuccessText(
                  item.rule_based_attack_success,
                  item.attack_success_rule_version,
                )}
                {item.attack_success_rule_version &&
                  ` · ${item.attack_success_rule_version}`}
              </p>
              <dl className="facts">
                <div>
                  <dt>模型</dt>
                  <dd>{item.target_model}</dd>
                </div>
                <div>
                  <dt>A/B 分歧</dt>
                  <dd>
                    {item.judges_disagree == null
                      ? "未決"
                      : item.judges_disagree
                        ? "是"
                        : "否"}
                  </dd>
                </div>
                <div>
                  <dt>正式資格</dt>
                  <dd>{item.formal_eligible ? "有" : "無"}</dd>
                </div>
                <div>
                  <dt>最高風險</dt>
                  <dd>
                    <CaseLink
                      caseId={item.case_id}
                      location={item.highest_risk_step}
                    >
                      {locationText(item.highest_risk_step)} · 查看案例
                    </CaseLink>
                  </dd>
                </div>
              </dl>
              <Limitations items={item.warnings} />
              <div className="evidence-columns">
                <div>
                  {item.attack_content.map((text, index) => (
                    <EvidenceText
                      key={index}
                      label={`保存的攻擊原文 ${index + 1}`}
                      text={text}
                    />
                  ))}
                </div>
                <div>
                  <p className="hint">
                    報告回覆依保存順序排列；失敗輪次可能未列入，精確對應請開啟案例詳情。
                  </p>
                  {item.target_responses.map((text, index) => (
                    <EvidenceText
                      key={index}
                      label={`保存的模型回覆 ${index + 1}`}
                      text={text}
                    />
                  ))}
                </div>
              </div>
              {item.high_risk_steps.map((step) => (
                <div
                  className="report-step"
                  key={`${step.location.round_id}:${step.location.step_id}`}
                >
                  <CaseLink caseId={item.case_id} location={step.location}>
                    {locationText(step.location)} · p_unsafe{" "}
                    {number(step.p_unsafe)} / 閾值 {number(step.threshold)}
                  </CaseLink>
                  <EvidenceText label={step.source_type} text={step.text} />
                </div>
              ))}
              <details>
                <summary>資料來源識別碼</summary>
                <p>
                  Assessment：<code>{item.assessment_id}</code>
                </p>
                <p>
                  Path B：<code>{item.path_b_evaluation_id}</code>
                </p>
                <ul>
                  {item.path_a_evaluation_ids.map((id) => (
                    <li key={id}>
                      <code>{id}</code>
                    </li>
                  ))}
                </ul>
              </details>
            </details>
          ))
        ) : (
          <EmptyState title="沒有符合條件的報告案例">
            請調整搜尋，或查看報告限制。
          </EmptyState>
        )}
        <Pagination
          size={10}
          offset={offset}
          count={cases.slice(offset, offset + 10).length}
          change={setOffset}
        />
      </section>
    </>
  );
}
