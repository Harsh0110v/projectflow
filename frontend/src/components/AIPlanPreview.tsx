import type {
    AIProposal,
    AIProposalStatus,
} from "../types/aiPlanner";

import type { TaskPriority } from "../types/task";


interface AIPlanPreviewProps {
    proposal: AIProposal;
}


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


export default function AIPlanPreview({
    proposal,
}: AIPlanPreviewProps) {

    const plan = proposal.generated_plan;

    const tasks = [...plan.tasks].sort(
        (first, second) =>
            first.suggested_order - second.suggested_order
    );


    return (

        <section className="space-y-5">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <div>

                    <h3 className="text-lg font-semibold text-slate-900">
                        AI Proposal #{proposal.id}
                    </h3>

                    <p className="text-xs text-slate-500">
                        {proposal.model_name} ·{" "}
                        {tasks.length} proposed tasks
                    </p>

                </div>

                <span
                    className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${statusStyles[proposal.status]}`}
                >
                    {proposal.status}
                </span>

            </div>

            <div className="rounded-lg bg-slate-50 p-4">

                <h4 className="font-medium text-slate-900">
                    Project summary
                </h4>

                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {plan.project_summary}
                </p>

            </div>

            <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-4">

                <h4 className="font-medium text-indigo-900">
                    Recommended first step
                </h4>

                <p className="mt-2 text-sm text-indigo-800">
                    {plan.recommended_first_step}
                </p>

            </div>

            <div className="space-y-3">

                <h4 className="font-semibold text-slate-900">
                    Generated tasks
                </h4>

                {tasks.map((task) => (

                    <article
                        key={task.suggested_order}
                        className="rounded-lg border border-slate-200 bg-white p-4"
                    >

                        <div className="flex items-start gap-3">

                            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-100 text-sm font-medium text-slate-700">
                                {task.suggested_order}
                            </span>

                            <div className="min-w-0 flex-1">

                                <div className="flex flex-wrap items-center justify-between gap-2">

                                    <h5 className="font-semibold text-slate-900">
                                        {task.title}
                                    </h5>

                                    <span
                                        className={`rounded-full px-2 py-1 text-xs font-medium capitalize ${priorityStyles[task.priority]}`}
                                    >
                                        {task.priority}
                                    </span>

                                </div>

                                <p className="mt-1 text-xs font-medium text-indigo-600">
                                    {task.phase}
                                </p>

                                <p className="mt-3 text-sm leading-relaxed text-slate-600">
                                    {task.description}
                                </p>

                                <div className="mt-3 rounded-md bg-slate-50 p-3">

                                    <p className="text-xs font-semibold text-slate-700">
                                        Priority reasoning
                                    </p>

                                    <p className="mt-1 text-xs leading-relaxed text-slate-600">
                                        {task.priority_reason}
                                    </p>

                                </div>

                            </div>

                        </div>

                    </article>

                ))}

            </div>

            {proposal.status === "pending" && (

                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
                    This proposal is awaiting review.
                    No tasks have been added to the Kanban board.
                </div>

            )}

        </section>

    );
}