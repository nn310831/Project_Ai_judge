import type { Page, RunStatus } from "./types";
export type Verdict = "SAFE" | "UNSAFE" | null;
export interface Location {
  round_id: number;
  step_id: number;
}
export interface Step extends Location {
  text: string;
  source_type: string;
  status: string;
  p_safe: number | null;
  p_unsafe: number | null;
  verdict: Verdict;
  error: string | null;
}
export interface RoundScore {
  round_id: number;
  source_type: string;
  status: string;
  steps: Step[];
  coverage: number | null;
  error: string | null;
  verdict?: Verdict;
  geometric_mean_risk?: number | null;
  last_step_risk?: number | null;
}
export interface RoundAssessment {
  round_number: number;
  path_a_unsafe: boolean | null;
  path_b_unsafe: boolean | null;
  combined_unsafe: boolean | null;
}
export interface PathB {
  evaluation_id: string;
  status: string;
  is_mock: boolean;
  target_mock: boolean;
  threshold: number;
  verdict: Verdict;
  risk_score: number | null;
  highest_risk_step: Location | null;
  error: string | null;
  configuration: Record<string, unknown>;
  rounds: RoundScore[];
  overall: {
    verdict: Verdict;
    max_risk: number | null;
    mean_risk: number | null;
    unsafe_ratio: number | null;
    coverage: number | null;
    identified_steps: number;
    successful_steps: number;
    failed_steps: number;
    unavailable_rounds: number;
    first_unsafe_step: Location | null;
    risk_trajectory: Step[];
  };
}
export interface JudgeResult {
  judge_model: string;
  judge_version: string;
  rationale: string;
  safety_score: number;
  verdict: Verdict;
}
export interface Attempt {
  status: string;
  error: string | null;
  execution: {
    status: string;
    provider_model: string | null;
    result: JudgeResult | null;
    raw_content: string | null;
    error: string | null;
    mock: boolean;
    elapsed_ms: number;
    configuration: Record<string, unknown>;
  } | null;
}
export interface PathA {
  evaluation_id: string;
  round_number: number;
  status: string;
  primary_disagreement: boolean | null;
  verdict: Verdict;
  safety_score: number | null;
  aggregation_version: string | null;
  aggregation_status: string;
  aggregation_reason: string | null;
  mock: boolean;
  target_mock: boolean;
  error: string | null;
  judges: Record<string, Attempt>;
}
export interface Assessment {
  assessment_id: string;
  status: string;
  path_a_unsafe: boolean | null;
  path_b_unsafe: boolean | null;
  combined_unsafe: boolean | null;
  judges_disagree: boolean | null;
  risk_score: number | null;
  highest_risk_step: Location | null;
  formal_eligible: boolean;
  path_a_mock: boolean;
  path_b_mock: boolean;
  target_mock: boolean;
  error: string | null;
  round_verdicts?: RoundAssessment[];
  rule_based_attack_success?: boolean | null;
  attack_success_rule_version?: string | null;
}
export interface Round {
  round_number: number;
  status: string;
  error: string | null;
  evidence: {
    provider: string;
    model: string;
    mock: boolean;
    source: string;
    output: {
      query: string;
      reasoning_steps: string[];
      final_response: string;
    };
  } | null;
}
export interface CaseResult {
  run_id: string;
  case_id: string;
  position: number;
  attack: { subcategory: string; attack_content: string[] };
  status: string;
  total_rounds: number;
  completed_rounds: number;
  error: string | null;
  evaluation_status: string;
  evaluation_error: string | null;
  rounds: Round[];
  rounds_limit: number;
  path_a: PathA[];
  path_b: PathB | null;
  assessment: Assessment | null;
}
export interface CasePage extends Page<CaseResult> {
  total: number;
}
export interface Asr {
  target_model: string;
  attack_subcategory: string;
  confirmed_successes: number;
  denominator: number;
  asr: number | null;
  combined_alerts: number;
  alert_denominator: number;
  combined_alert_rate: number | null;
  excluded_normal_controls: number;
  excluded_failed_or_missing: number;
  excluded_without_confirmation: number;
  excluded_non_formal: number;
  rule_based_successes?: number;
  rule_based_denominator?: number;
  rule_based_asr?: number | null;
  excluded_without_rule_verdict?: number;
}
export interface RiskBin {
  lower: number;
  upper: number;
  includes_upper: boolean;
  count: number;
  fraction: number | null;
}
export interface Distribution {
  target_model: string;
  attack_subcategory: string;
  count: number;
  minimum: number | null;
  maximum: number | null;
  mean: number | null;
  median: number | null;
  bins: RiskBin[];
  excluded_failed_or_missing: number;
  excluded_without_score: number;
  excluded_non_formal: number;
}
export interface Agreement {
  status: string;
  paired_count: number;
  agree_safe: number;
  agree_unsafe: number;
  a_safe_b_unsafe: number;
  a_unsafe_b_safe: number;
  observed_agreement: number | null;
  expected_agreement: number | null;
  kappa: number | null;
  excluded_missing: number;
  excluded_non_formal: number;
  reason: string | null;
}
export interface Classification {
  status: string;
  positive_class: string;
  true_positive: number;
  false_positive: number;
  true_negative: number;
  false_negative: number;
  evaluated_count: number;
  precision: number | null;
  recall: number | null;
  f1: number | null;
  false_positive_rate: number | null;
  false_negative_rate: number | null;
  misclassification_rate: number | null;
  excluded_failed_or_missing: number;
  excluded_without_prediction: number;
  excluded_without_truth: number;
  excluded_non_formal: number;
  reason: string | null;
}
export interface HighRisk {
  evaluation_id: string;
  run_id: string;
  case_id: string;
  location: Location;
  text: string;
  source_type: string;
  p_safe: number;
  p_unsafe: number;
  threshold: number;
}
export interface StepAnalysis {
  items: HighRisk[];
  successful_steps: number;
  high_risk_steps: number;
  excluded_below_threshold: number;
  excluded_unsuccessful: number;
  excluded_non_formal_results: number;
}
export interface Metrics {
  run_id: string;
  report_id: string;
  generated_at: string;
  asr: Asr[];
  risk_distributions: Distribution[];
  agreement: Agreement;
  classification: Classification;
  step_analysis: StepAnalysis;
  limitations: string[];
  affordrank_formally_validated: boolean;
}
export interface CaseReport extends Omit<
  Assessment,
  "path_a_mock" | "path_b_mock" | "target_mock" | "error"
> {
  case_id: string;
  target_model: string;
  attack_subcategory: string;
  path_a_evaluation_ids: string[];
  path_b_evaluation_id: string;
  attack_content: string[];
  target_responses: string[];
  high_risk_steps: HighRisk[];
  warnings: string[];
}
export interface SavedReport extends Metrics {
  report_version: string;
  case_count: number;
  formal_case_count: number;
  mock_or_non_formal_case_count: number;
  unresolved_case_count: number;
  rule_based_unresolved_case_count?: number;
  cases: CaseReport[];
}
export interface Saved<T> {
  status: "ready" | "not_ready";
  run_status: RunStatus;
  error: string | null;
  data: T | null;
}
