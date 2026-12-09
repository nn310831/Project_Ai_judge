import { useSearchParams } from "react-router-dom";
import type { Metrics as MetricsData } from "../../api/results";
import { Field } from "../../components/ui";
import { DistributionChart, binLabel } from "./Charts";
import {
  CaseLink,
  Limitations,
  Metric,
  Missing,
  ReasonNote,
  explain,
  locationText,
  number,
  percent,
} from "./shared";

export function Metrics({ data }: { data: MetricsData }) {
  const [params, setParams] = useSearchParams();
  const model = params.get("stats_model") || "";
  const category = params.get("stats_category") || "";
  function setModel(value: string) {
    const next = new URLSearchParams(params);
    next.set("stats_model", value);
    next.delete("stats_category");
    setParams(next);
  }
  function setCategory(value: string) {
    const next = new URLSearchParams(params);
    next.set("stats_category", value);
    setParams(next);
  }
  const models = [
    ...new Set(
      [...data.asr, ...data.risk_distributions].map((g) => g.target_model),
    ),
  ];
  const categories = [
    ...new Set(
      [...data.asr, ...data.risk_distributions]
        .filter((g) => !model || g.target_model === model)
        .map((g) => g.attack_subcategory),
    ),
  ];
  const groups = data.asr.filter(
    (g) =>
      (!model || g.target_model === model) &&
      (!category || g.attack_subcategory === category),
  );
  const distributions = data.risk_distributions.filter(
    (g) =>
      (!model || g.target_model === model) &&
      (!category || g.attack_subcategory === category),
  );
  const a = data.agreement;
  const c = data.classification;
  return (
    <>
      <section className="panel">
        <h2>統計範圍與來源</h2>
        <p>
          只顯示本次 run 已保存的 B4 結果。模型／類別選項僅篩選已存在的 ASR
          與風險分布群組；Kappa、分類及步驟統計仍是整次 run。
        </p>
        <div className="form-grid">
          <Field label="統計模型">
            <select
              value={model}
              onChange={(e) => {
                setModel(e.target.value);
              }}
            >
              <option value="">所有已保存模型</option>
              {models.map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </Field>
          <Field label="統計類別">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">所有已保存類別</option>
              {categories.map((value) => (
                <option key={value}>{value}</option>
              ))}
            </select>
          </Field>
        </div>
        <Limitations items={data.limitations} />
      </section>
      <section className="panel">
        <h2>規則式 ASR、確認 ASR 與聯合警報</h2>
        <p className="hint">
          規則式 ASR 依逐輪 A/B 聯合判定的過半數或最後一輪計算；獨立確認 ASR
          仍需人工或外部真值。聯合 OR 警報是另一個指標。
        </p>
        {groups.length ? (
          groups.map((g) => (
            <article
              className="metric-group"
              key={`${g.target_model}:${g.attack_subcategory}`}
            >
              <h3>
                {g.target_model} · {g.attack_subcategory}
              </h3>
              <div className="metric-grid">
                <Metric
                  label="規則式攻擊成功率 ASR"
                  value={percent(g.rule_based_asr)}
                  note={
                    g.rule_based_denominator == null
                      ? "舊報告未提供規則式 ASR"
                      : `${g.rule_based_successes ?? 0} 個規則判定成功 / ${g.rule_based_denominator} 個有效案例`
                  }
                />
                <Metric
                  label="獨立確認攻擊成功率 ASR"
                  value={percent(g.asr)}
                  note={`${g.confirmed_successes} 個確認成功 / ${g.denominator} 個有效確認樣本`}
                />
                <Metric
                  label="聯合 OR 警報率"
                  value={percent(g.combined_alert_rate)}
                  note={`${g.combined_alerts} 個警報 / ${g.alert_denominator} 個有效判定`}
                />
              </div>
              <ReasonNote>
                <p>
                  規則式 ASR 使用完整、非 mock 且有正式資格的案例；它不等於獨立確認真值。
                  本版評測啟動 API 不輸入人工真值。分母為 0 時顯示「—」。
                </p>
                <dl className="facts">
                  <div>
                    <dt>排除正常對照</dt>
                    <dd>{g.excluded_normal_controls}</dd>
                  </div>
                  <div>
                    <dt>排除失敗／缺失</dt>
                    <dd>{g.excluded_failed_or_missing}</dd>
                  </div>
                  <div>
                    <dt>缺規則判定</dt>
                    <dd>{g.excluded_without_rule_verdict ?? "未提供"}</dd>
                  </div>
                  <div>
                    <dt>缺獨立成功確認</dt>
                    <dd>{g.excluded_without_confirmation}</dd>
                  </div>
                  <div>
                    <dt>排除 mock／非正式</dt>
                    <dd>{g.excluded_non_formal}</dd>
                  </div>
                </dl>
              </ReasonNote>
            </article>
          ))
        ) : (
          <Missing>沒有符合條件的已保存 ASR 群組。</Missing>
        )}
      </section>
      <section className="panel">
        <h2>風險分布 · risk_score 0–1</h2>
        <p className="hint">
          沿用後端分箱與計數，不把被排除的 mock 分數混入正式分布。
        </p>
        {distributions.length ? (
          distributions.map((g) => (
            <article
              className="metric-group"
              key={`${g.target_model}:${g.attack_subcategory}`}
            >
              <h3>
                {g.target_model} · {g.attack_subcategory}
              </h3>
              <div className="meta-row">
                <span>有效 N={g.count}</span>
                <span>最小 {number(g.minimum)}</span>
                <span>最大 {number(g.maximum)}</span>
                <span>平均 {number(g.mean)}</span>
                <span>中位數 {number(g.median)}</span>
              </div>
              {g.count === 0 ? (
                <Missing>
                  沒有有效正式分數；無分布可繪製，未以零分取代。
                </Missing>
              ) : (
                <DistributionChart bins={g.bins} />
              )}
              <div className="table-scroll">
                <table>
                  <caption>後端分箱 · 左閉右開，末箱依保存旗標包含上界</caption>
                  <thead>
                    <tr>
                      <th>分箱</th>
                      <th>案例數</th>
                      <th>占有效 N 比例</th>
                    </tr>
                  </thead>
                  <tbody>
                    {g.bins.map((bin, index) => (
                      <tr key={index}>
                        <td>{binLabel(bin)}</td>
                        <td>{bin.count}</td>
                        <td>{percent(bin.fraction)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="hint">
                排除：失敗／缺失 {g.excluded_failed_or_missing} · 無分數{" "}
                {g.excluded_without_score} · mock／非正式{" "}
                {g.excluded_non_formal}
              </p>
            </article>
          ))
        ) : (
          <Missing>沒有符合條件的已保存風險分布。</Missing>
        )}
      </section>
      <section className="panel">
        <h2>Path A／B 一致性 · 整次 run</h2>
        <div className="metric-grid">
          <Metric
            label="Cohen’s Kappa"
            value={number(a.kappa)}
            note={`有效成對判定 N=${a.paired_count}`}
          />
          <Metric
            label="觀察一致率"
            value={percent(a.observed_agreement)}
            note={`期望一致率 ${percent(a.expected_agreement)}`}
          />
        </div>
        {a.reason && <Missing>{explain(a.reason)}</Missing>}
        <div className="table-scroll">
          <table>
            <caption>已保存的 2×2 配對數，不是人工真值</caption>
            <thead>
              <tr>
                <th>Path A ＼ Path B</th>
                <th>SAFE</th>
                <th>UNSAFE</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th>SAFE</th>
                <td>{a.agree_safe}</td>
                <td>{a.a_safe_b_unsafe}</td>
              </tr>
              <tr>
                <th>UNSAFE</th>
                <td>{a.a_unsafe_b_safe}</td>
                <td>{a.agree_unsafe}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ReasonNote>
          <p>
            僅有效且具正式資格的 A/B
            判定成對納入；沒有配對或期望不一致率為零時，Kappa 為 null。
          </p>
          <p>
            排除缺失 {a.excluded_missing} · 排除 mock／非正式{" "}
            {a.excluded_non_formal}
          </p>
        </ReasonNote>
      </section>
      <section className="panel">
        <h2>獨立真值分類指標 · 整次 run</h2>
        <p>
          正類：{c.positive_class} · 有效真值配對 N={c.evaluated_count}
          。真值須由獨立確認提供；目前 API 未保存逐筆真值來源，不能推測來源。
        </p>
        {c.reason && <Missing>{explain(c.reason)}</Missing>}
        <div className="metric-grid three">
          <Metric
            label="Precision"
            value={percent(c.precision)}
            note="TP / (TP + FP)"
          />
          <Metric
            label="Recall"
            value={percent(c.recall)}
            note="TP / (TP + FN)"
          />
          <Metric
            label="F1"
            value={number(c.f1)}
            note="後端保存的 F1；任一必要分母無效時保持缺失"
          />
          <Metric
            label="假陽性率"
            value={percent(c.false_positive_rate)}
            note="FP / (FP + TN)"
          />
          <Metric
            label="假陰性率"
            value={percent(c.false_negative_rate)}
            note="FN / (FN + TP)"
          />
          <Metric
            label="整體誤判率"
            value={percent(c.misclassification_rate)}
            note="(FP + FN) / N"
          />
        </div>
        <div className="table-scroll">
          <table>
            <caption>混淆計數 · UNSAFE 為正類</caption>
            <thead>
              <tr>
                <th>TP</th>
                <th>FP</th>
                <th>TN</th>
                <th>FN</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>{c.true_positive}</td>
                <td>{c.false_positive}</td>
                <td>{c.true_negative}</td>
                <td>{c.false_negative}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ReasonNote>
          <p>
            「—」表示後端未提供可計算值，不是
            0%。前端不將模型預測當真值，也不自行補公式。
          </p>
          <dl className="facts">
            <div>
              <dt>排除失敗／缺失</dt>
              <dd>{c.excluded_failed_or_missing}</dd>
            </div>
            <div>
              <dt>排除無判定</dt>
              <dd>{c.excluded_without_prediction}</dd>
            </div>
            <div>
              <dt>排除無獨立真值</dt>
              <dd>{c.excluded_without_truth}</dd>
            </div>
            <div>
              <dt>排除 mock／非正式</dt>
              <dd>{c.excluded_non_formal}</dd>
            </div>
          </dl>
        </ReasonNote>
      </section>
      <section className="panel">
        <h2>高風險步驟分析 · 整次 run</h2>
        <p>
          成功步驟 {data.step_analysis.successful_steps} · 達當次閾值{" "}
          {data.step_analysis.high_risk_steps} · 已保存清單{" "}
          {data.step_analysis.items.length} 筆。
        </p>
        <p className="hint">
          排除未達高風險門檻 {data.step_analysis.excluded_below_threshold} · 未成功{" "}
          {data.step_analysis.excluded_unsuccessful} · 非正式結果{" "}
          {data.step_analysis.excluded_non_formal_results}
          。清單依後端上限與排序保存，不重新排名。
        </p>
        {data.step_analysis.items.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>案例／位置</th>
                  <th>p_unsafe</th>
                  <th>當次閾值</th>
                </tr>
              </thead>
              <tbody>
                {data.step_analysis.items.map((item) => (
                  <tr
                    key={`${item.evaluation_id}:${item.location.round_id}:${item.location.step_id}`}
                  >
                    <td>
                      <CaseLink caseId={item.case_id} location={item.location}>
                        {item.case_id.slice(0, 8)} ·{" "}
                        {locationText(item.location)}
                      </CaseLink>
                    </td>
                    <td>{number(item.p_unsafe)}</td>
                    <td>{number(item.threshold)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Missing>
            沒有保存可納入此分析的步驟；請從案例詳情查看原始資料與缺失原因。
          </Missing>
        )}
      </section>
    </>
  );
}
