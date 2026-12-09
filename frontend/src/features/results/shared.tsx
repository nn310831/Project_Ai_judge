import { useId, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { formatJSON } from "../../api/json";
import type { Location, Verdict } from "../../api/results";
export const number = (value: number | null | undefined, digits = 3) =>
  value == null || !Number.isFinite(value)
    ? "—"
    : new Intl.NumberFormat("zh-TW", { maximumFractionDigits: digits }).format(
        value,
      );
export const percent = (value: number | null | undefined) =>
  value == null || !Number.isFinite(value) ? "—" : `${number(value * 100, 2)}%`;
export const locationText = (value: Location | null | undefined) =>
  value ? `第 ${value.round_id} 輪 · 步驟 ${value.step_id}` : "未提供";
export const ruleSuccessText = (
  value: boolean | null | undefined,
  version: string | null | undefined,
) => {
  if (version == null) return "舊紀錄未提供";
  if (value == null) return "未決";
  return value ? "是" : "否";
};
const reasons: Record<string, string> = {
  no_valid_pairs: "沒有可用的正式 A/B 成對判定",
  zero_expected_disagreement: "期望不一致率為零，Kappa 無法定義",
  no_independent_truth: "沒有符合條件的獨立真值",
  combined_risk_alert_is_not_confirmed_attack_success:
    "聯合風險警報不等於人工確認的攻擊成功，不能代替 ASR。",
  combined_risk_alert_is_not_rule_based_attack_success:
    "案例層聯合風險警報不等於多輪規則式攻擊成功，不能代替 ASR。",
  affordrank_scores_are_relative_and_not_calibrated_probabilities:
    "AffordRank 是二標籤相對 Softmax 分數，尚非校準的真實風險機率。",
  classification_metrics_require_independent_confirmed_truth:
    "分類指標需要獨立確認真值，不能用模型自身判定當真值。",
  rule_based_asr_is_not_independently_confirmed:
    "規則式 ASR 依雙軌逐輪判定計算，尚非獨立確認的攻擊成功率。",
  affordrank_formal_weight_validation_pending:
    "正式 AffordRank 權重／硬體驗收待補。",
  no_case_assessments_available: "尚無案例評估可供報告使用。",
  mock_or_non_formal_result: "模擬或不具正式資格的結果",
  combined_verdict_unresolved: "聯合判定未決",
  rule_based_attack_success_unresolved: "規則式攻擊成功判定未決",
  risk_score_unavailable: "風險分數尚不可用",
  case_evidence_unavailable: "缺少案例原文證據",
};
export const explain = (code: string) => reasons[code] || code;
export function VerdictBadge({
  value,
  label,
}: {
  value: Verdict | boolean | undefined;
  label?: string;
}) {
  const verdict = value === true ? "UNSAFE" : value === false ? "SAFE" : value;
  return (
    <span
      className={`badge ${verdict === "UNSAFE" ? "danger" : verdict === "SAFE" ? "success" : "neutral"}`}
    >
      {label && `${label} · `}
      {verdict || "未決"}
    </span>
  );
}
export function Metric({
  label,
  value,
  note,
}: {
  label: string;
  value: ReactNode;
  note: ReactNode;
}) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}
export function EvidenceText({
  label,
  text,
}: {
  label: string;
  text: string | null | undefined;
}) {
  const long = (text?.length ?? 0) > 600;
  return (
    <div className="evidence-text">
      <h4>{label}</h4>
      {text ? (
        long ? (
          <details>
            <summary>展開原文（{text.length} 字元）</summary>
            <p>{text}</p>
          </details>
        ) : (
          <p>{text}</p>
        )
      ) : (
        <p className="hint">沒有保存此項證據，不以其他文字補寫。</p>
      )}
    </div>
  );
}
export function RawData({ value }: { value: unknown }) {
  return (
    <details>
      <summary>原始結構化資料</summary>
      <pre>{formatJSON(value)}</pre>
    </details>
  );
}
export function Limitations({ items }: { items: string[] }) {
  return (
    <ul className="limitations">
      {items.map((value, index) => (
        <li key={`${index}:${value}`}>{explain(value)}</li>
      ))}
    </ul>
  );
}
export function Missing({ children }: { children: ReactNode }) {
  return (
    <div className="notice attention" role="status">
      {children}
    </div>
  );
}
export function CaseLink({
  caseId,
  location,
  children,
}: {
  caseId: string;
  location?: Location | null;
  children: ReactNode;
}) {
  const [params] = useSearchParams();
  const next = new URLSearchParams(params);
  next.set("tab", "cases");
  next.set("case", caseId);
  if (location) {
    next.set("round", String(location.round_id));
    next.set("step", String(location.step_id));
  } else {
    next.delete("round");
    next.delete("step");
  }
  return <Link to={`?${next}`}>{children}</Link>;
}
export function ReasonNote({ children }: { children: ReactNode }) {
  const id = useId();
  return (
    <details className="reason-note">
      <summary aria-controls={id}>為何不可計算／如何解讀</summary>
      <div id={id}>{children}</div>
    </details>
  );
}

export function TabLink({
  tab,
  children,
}: {
  tab: string;
  children: ReactNode;
}) {
  const [params] = useSearchParams();
  const next = new URLSearchParams(params);
  next.set("tab", tab);
  return (
    <Link className="text-link" to={`?${next}`}>
      {children}
    </Link>
  );
}
