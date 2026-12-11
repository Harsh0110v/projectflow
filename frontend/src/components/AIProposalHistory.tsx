import type {
    AIProposal,
    AIProposalStatus,
} from "../types/aiPlanner";


interface AIProposalHistoryProps {
    proposals: AIProposal[];
    selectedProposalId: number | null;
    isLoading: boolean;
    isBusy: boolean;
    onSelect: (proposal: AIProposal) => void;
    onRefresh: () => void;
}


const statusStyles: Record<AIProposalStatus, string> = {
    pending: "bg-amber-100 text-amber-700",
    approved: "bg-green-100 text-green-700",
    rejected: "bg-red-100 text-red-700",
};


export default function AIProposalHistory({
    proposals,
    selectedProposalId,
    isLoading,
    isBusy,
    onSelect,
    onRefresh,
}: AIProposalHistoryProps) {

    return (

        <section className="space-y-3">

            <div className="flex items-center justify-between gap-2">

                <h3 className="font-semibold text-slate-900">
                    Proposal history
                </h3>

                <button
                    type="button"
                    disabled={isLoading || isBusy}
                    onClick={onRefresh}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                    Refresh
                </button>

            </div>

            {isLoading && (

                <p className="text-sm text-slate-500">
                    Loading proposals...
                </p>

            )}

            {!isLoading && proposals.length === 0 && (

                <div className="rounded-lg border border-dashed border-slate-300 p-4 text-sm text-slate-500">
                    No AI proposals yet.
                    Generate your first project plan.
                </div>

            )}

            {proposals.map((proposal) => (

                <button
                    key={proposal.id}
                    type="button"
                    disabled={isBusy}
                    onClick={() => onSelect(proposal)}
                    aria-pressed={
                        selectedProposalId === proposal.id
                    }
                    className={`w-full rounded-lg border p-3 text-left transition-colors disabled:opacity-50 ${
                        selectedProposalId === proposal.id
                            ? "border-indigo-500 bg-indigo-50"
                            : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                >

                    <div className="flex flex-wrap items-center justify-between gap-2">

                        <span className="text-sm font-semibold text-slate-800">
                            Proposal #{proposal.id}
                        </span>

                        <span
                            className={`rounded-full px-2 py-1 text-xs capitalize ${statusStyles[proposal.status]}`}
                        >
                            {proposal.status}
                        </span>

                    </div>

                    <p className="mt-2 line-clamp-2 text-xs text-slate-600">
                        {proposal.project_description}
                    </p>

                    <div className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-slate-500">

                        <span>
                            {proposal.generated_plan.tasks.length} tasks
                        </span>

                        <span>
                            {new Date(
                                proposal.created_at
                            ).toLocaleDateString("en-GB")}
                        </span>

                    </div>

                </button>

            ))}

        </section>

    );
}