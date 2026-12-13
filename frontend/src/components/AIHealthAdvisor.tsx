import { useRef, useState } from "react";
import { useAuth } from "../context/useAuth";
import { analyzeProjectHealth } from "../services/aiHealthService";
import type { AIHealthResponse } from "../types/aiHealth";

const riskStyles = {
  low: "bg-green-100 text-green-700",
  medium: "bg-amber-100 text-amber-700",
  high: "bg-red-100 text-red-700",
};

export default function AIHealthAdvisor({ workspaceId, projectId }: {
  workspaceId: number;
  projectId: number;
}) {
  const { token } = useAuth();
  const [result, setResult] = useState<AIHealthResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const running = useRef(false);

  async function handleAnalyze() {
    if (!token || running.current) return;

    running.current = true;
    setLoading(true);
    setError("");

    try {
      setResult(await analyzeProjectHealth(workspaceId, projectId, token));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to analyze project.");
    } finally {
      running.current = false;
      setLoading(false);
    }
  }

  const metrics = result?.metrics;

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">AI Health Advisor</h2>
          <p className="mt-1 text-sm text-slate-600">
            Analyze project progress, risks and recommended actions.
          </p>
        </div>

        <button type="button" onClick={handleAnalyze} disabled={loading}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white hover:bg-indigo-700 disabled:opacity-50">
          {loading ? "Analyzing..." : result ? "Analyze Again" : "Analyze Project"}
        </button>
      </div>

      {error && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">{error}</p>}

      {result && metrics && (
        <div className="mt-6 space-y-5">
          <div className="flex items-center gap-3">
            <h3 className="font-semibold">Project Risk</h3>
            <span className={`rounded-full px-3 py-1 text-sm capitalize ${riskStyles[result.risk_level]}`}>
              {result.risk_level}
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Total tasks", metrics.total_tasks],
              ["Completed", metrics.completed_tasks],
              ["Pending", metrics.pending_tasks],
              ["Overdue", metrics.overdue_tasks],
              ["High priority pending", metrics.high_priority_pending],
              ["Unassigned", metrics.unassigned_tasks],
              ["Completion", `${metrics.completion_percentage}%`],
              ["Days until deadline", metrics.days_until_deadline ?? "Not set"],
            ].map(([label, value]) => (
              <div key={label} className="rounded-lg bg-slate-50 p-4">
                <p className="text-sm text-slate-500">{label}</p>
                <p className="mt-1 text-xl font-semibold">{value}</p>
              </div>
            ))}
          </div>

          <div className="rounded-lg bg-slate-50 p-4">
            <h3 className="font-semibold">Pending Task Workload</h3>
            {Object.entries(metrics.workload).map(([id, count]) => (
              <p key={id} className="mt-1 text-sm text-slate-600">
                User #{id}: {count} pending tasks
              </p>
            ))}
            {!Object.keys(metrics.workload).length && (
              <p className="text-sm text-slate-500">No assigned pending tasks.</p>
            )}
          </div>

          <div className="rounded-lg bg-amber-50 p-4">
            <h3 className="font-semibold text-amber-800">Risk Indicators</h3>
            {result.risk_indicators.length ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-amber-800">
                {result.risk_indicators.map((item, index) => <li key={index}>{item}</li>)}
              </ul>
            ) : <p className="mt-2 text-sm">No risk indicators detected.</p>}
          </div>

          <div className="rounded-lg bg-indigo-50 p-4">
            <h3 className="font-semibold text-indigo-900">AI Summary</h3>
            <p className="mt-2 text-sm text-indigo-800">{result.advice.summary}</p>
          </div>

          {[
            { title: "Concerns", items: result.advice.concerns },
            { title: "Recommendations", items: result.advice.recommendations },
          ].map(({ title, items }) => (
            <div key={title}>
              <h3 className="font-semibold">{title}</h3>
              <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-slate-600">
                {items.map((item, index) => <li key={index}>{item}</li>)}
              </ul>
              {!items.length && <p className="text-sm text-slate-500">None reported.</p>}
            </div>
          ))}

          <p className="text-xs text-slate-500">
            Metrics reflect the last analysis. Risk is rule-based, while advice is AI-generated.
          </p>
        </div>
      )}
    </section>
  );
}