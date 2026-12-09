import type {
    DashboardSummary,
} from "../types/dashboard";


interface DashboardSummaryCardsProps {

    summary: DashboardSummary;

}


export default function DashboardSummaryCards({

    summary,

}: DashboardSummaryCardsProps) {

    const cards = [

        {
            label: "Workspaces",
            value: summary.total_workspaces,
            color: "text-slate-800",
        },

        {
            label: "Projects",
            value: summary.total_projects,
            color: "text-blue-600",
        },

        {
            label: "Total Tasks",
            value: summary.total_tasks,
            color: "text-slate-800",
        },

        {
            label: "Completed Tasks",
            value: summary.completed_tasks,
            color: "text-green-600",
        },

        {
            label: "Pending Tasks",
            value: summary.pending_tasks,
            color: "text-amber-600",
        },

        {
            label: "Overdue Tasks",
            value: summary.overdue_tasks,
            color: "text-red-600",
        },

    ];


    return (

        <div className="space-y-4">

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">

                {cards.map((card) => (

                    <div
                        key={card.label}
                        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                    >

                        <p className="text-sm font-medium text-slate-500">

                            {card.label}

                        </p>

                        <p
                            className={`mt-3 text-3xl font-bold ${card.color}`}
                        >

                            {card.value}

                        </p>

                    </div>

                ))}

            </div>


            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

                <div className="mb-3 flex items-center justify-between">

                    <h3 className="font-semibold text-slate-800">

                        Overall Completion

                    </h3>

                    <span className="text-lg font-bold text-green-600">

                        {summary.completion_percentage}%

                    </span>

                </div>

                <div
                    role="progressbar"
                    aria-label="Overall task completion"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={summary.completion_percentage}
                    className="h-3 overflow-hidden rounded-full bg-slate-200"
                >

                    <div
                        className="h-full rounded-full bg-green-500 transition-all duration-300"
                        style={{
                            width: `${summary.completion_percentage}%`,
                        }}
                    />

                </div>

                <p className="mt-3 text-sm text-slate-500">

                    {summary.completed_tasks} of {summary.total_tasks} tasks completed

                </p>

            </div>

        </div>

    );

}