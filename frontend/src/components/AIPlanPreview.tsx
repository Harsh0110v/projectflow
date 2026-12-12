import type { AIProposal, AIProposalStatus } from "../types/aiPlanner";
import type { TaskPriority } from "../types/task";

const priorityStyles: Record<TaskPriority, string> = {
  high: "bg-red-100 text-red-700",
  medium: "bg-amber-100 text-amber-700",
  low: "bg-green-100 text-green-700",
};

const statusStyles: Record<AIProposalStatus, string> = {
  pending: "bg-amber-100 text-amber-700",
  approved: "bg-green-100 text-green-700",
  rejected: "bg-red-100 text-red-700",
};

const badgeClass = "rounded-full text-xs font-medium capitalize";

export default function AIPlanPreview({ proposal }: { proposal: AIProposal }) {
  const plan = proposal.generated_plan;
  const isApproved = proposal.status === "approved";
  const tasks = [...(proposal.approved_plan?.tasks ?? plan.tasks)]
    .sort((a, b) => a.suggested_order - b.suggested_order);

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-semibold text-slate-900">
            AI Proposal #{proposal.id}
          </h3>
          <p className="text-xs text-slate-500">
            {proposal.model_name} &middot; {tasks.length} {isApproved ? "approved" : "proposed"} tasks
          </p>
        </div>
        <span className={`${badgeClass} px-3 py-1 ${statusStyles[proposal.status]}`}>
          {proposal.status}
        </span>
      </div>

      <div className="rounded-lg bg-slate-50 p-4">
        <h4 className="font-medium text-slate-900">Project summary</h4>
        <p className="mt-2 text-sm text-slate-600">{plan.project_summary}</p>
      </div>

      <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-4">
        <h4 className="font-medium text-indigo-900">Recommended first step</h4>
        <p className="mt-2 text-sm text-indigo-800">{plan.recommended_first_step}</p>
      </div>

      <div className="space-y-3">
        <h4 className="font-semibold text-slate-900">
          {isApproved ? "Approved tasks" : "Generated tasks"}
        </h4>

        {tasks.map((task) => (
          <article key={task.suggested_order} className="rounded-lg border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h5 className="font-semibold text-slate-900">
                {task.suggested_order}. {task.title}
              </h5>
              <span className={`${badgeClass} px-2 py-1 ${priorityStyles[task.priority]}`}>
                {task.priority}
              </span>
            </div>

            <p className="mt-1 text-xs font-medium text-indigo-600">{task.phase}</p>
            <p className="mt-3 text-sm text-slate-600">{task.description}</p>

            <div className="mt-3 rounded-md bg-slate-50 p-3">
              <p className="text-xs font-semibold text-slate-700">Priority reasoning</p>
              <p className="mt-1 text-xs text-slate-600">{task.priority_reason}</p>
            </div>
          </article>
        ))}
      </div>

      {proposal.status === "pending" && (
        <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
          Awaiting review. No tasks have been added to the Kanban board.
        </p>
      )}

      {isApproved && (
        <p className="rounded-lg bg-green-50 p-3 text-sm text-green-700">
          This proposal was approved and its tasks were added to the Kanban board.
        </p>
      )}

      {proposal.status === "rejected" && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          This proposal was rejected. No tasks were created.
        </p>
      )}
    </section>
  );
}