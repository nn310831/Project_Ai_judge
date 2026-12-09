import { useEffect, useRef } from "react";
import {
  Chart,
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  BarController,
  BarElement,
  Tooltip,
  Legend,
} from "chart.js";
import type { Location, RiskBin, Step } from "../../api/results";
Chart.register(
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  BarController,
  BarElement,
  Tooltip,
  Legend,
);
const color = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim();
export const binLabel = (bin: RiskBin) =>
  `[${bin.lower}, ${bin.upper}${bin.includes_upper ? "]" : ")"}`;
export function RiskChart({
  steps,
  threshold,
  onSelect,
}: {
  steps: Step[];
  threshold: number;
  onSelect: (location: Location) => void;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const select = useRef(onSelect);
  select.current = onSelect;
  useEffect(() => {
    if (!canvas.current) return;
    const points: (Step | null)[] = [];
    steps.forEach((step, index) => {
      if (index && steps[index - 1].round_id !== step.round_id)
        points.push(null);
      points.push(step);
    });
    const chart = new Chart(canvas.current, {
      type: "line",
      plugins: [
        {
          id: "singlePointThreshold",
          afterDraw(chart) {
            // A one-point line dataset has no segment; keep the saved threshold visible.
            if (points.length !== 1) return;
            const { left, right } = chart.chartArea;
            const y = chart.scales.y.getPixelForValue(threshold);
            const ctx = chart.ctx;
            ctx.save();
            ctx.strokeStyle = color("--chart-threshold");
            ctx.lineWidth = 1;
            ctx.setLineDash([6, 4]);
            ctx.beginPath();
            ctx.moveTo(left, y);
            ctx.lineTo(right, y);
            ctx.stroke();
            ctx.restore();
          },
        },
      ],
      data: {
        labels: points.map((p) =>
          p ? `R${p.round_id}·S${p.step_id}` : "輪次分界",
        ),
        datasets: [
          {
            label: "p_unsafe（越高風險越高）",
            data: points.map((p) => (p?.status === "ok" ? p.p_unsafe : null)),
            borderColor: color("--chart-risk"),
            backgroundColor: color("--chart-risk"),
            pointRadius: 4,
            pointHoverRadius: 6,
            spanGaps: false,
            tension: 0,
          },
          {
            label: `本次閾值 ${threshold}`,
            data: points.map(() => threshold),
            borderColor: color("--chart-threshold"),
            pointRadius: 0,
            borderDash: [6, 4],
            borderWidth: 1,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: {
          y: {
            min: 0,
            max: 1,
            ticks: { color: color("--color-muted") },
            title: { display: true, text: "相對風險分數 0–1" },
          },
          x: { ticks: { maxTicksLimit: 12, color: color("--color-muted") } },
        },
        plugins: { legend: { labels: { color: color("--color-text") } } },
        onClick: (_event, elements) => {
          const point = elements.find((e) => e.datasetIndex === 0);
          const step = point && points[point.index];
          if (step) select.current(step);
        },
      },
    });
    return () => chart.destroy();
  }, [steps, threshold]);
  return (
    <div className="chart-frame">
      <canvas
        ref={canvas}
        role="img"
        aria-label="各輪逐步風險軌跡，Y 軸 0 到 1；缺失點斷開。可用下方表格定位同一步驟。"
      />
    </div>
  );
}
export function DistributionChart({ bins }: { bins: RiskBin[] }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    if (!canvas.current) return;
    const chart = new Chart(canvas.current, {
      type: "bar",
      data: {
        labels: bins.map(binLabel),
        datasets: [
          {
            label: "有效案例數",
            data: bins.map((b) => b.count),
            backgroundColor: color("--chart-distribution"),
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        scales: {
          y: {
            beginAtZero: true,
            suggestedMax: 1,
            ticks: { precision: 0 },
            title: { display: true, text: "案例數" },
          },
          x: { title: { display: true, text: "後端保存的 risk_score 分箱" } },
        },
        plugins: { legend: { display: false } },
      },
    });
    return () => chart.destroy();
  }, [bins]);
  return (
    <div className="chart-frame compact-chart">
      <canvas
        ref={canvas}
        role="img"
        aria-label="後端保存的風險分布；各分箱計數另列於下方表格。"
      />
    </div>
  );
}
