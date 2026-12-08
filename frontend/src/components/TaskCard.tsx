import type {
    Task,
    TaskAssignee,
    TaskPriority,
} from "../types/task";


interface TaskCardProps {

    task: Task;

    assignees: TaskAssignee[];

    isCompleted: boolean;

    canEdit: boolean;

    canDelete: boolean;

    isBusy: boolean;

    onEdit: (task: Task) => void;

    onDelete: (task: Task) => Promise<void>;

}


const priorityStyles: Record<TaskPriority, string> = {

    high: "bg-red-100 text-red-700",

    medium: "bg-amber-100 text-amber-700",

    low: "bg-green-100 text-green-700",

};


function formatDeadline(deadline: string) {

    return new Date(
        `${deadline}T00:00:00`
    ).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
    });

}


function isTaskOverdue(
    deadline: string | null,
    isCompleted: boolean,
) {

    if (!deadline || isCompleted) {
        return false;
    }

    const today = new Date();

    today.setHours(0, 0, 0, 0);

    const dueDate = new Date(
        `${deadline}T00:00:00`
    );

    return dueDate < today;

}


export default function TaskCard({
    task,
    assignees,
    isCompleted,
    canEdit,
    canDelete,
    isBusy,
    onEdit,
    onDelete,
}: TaskCardProps) {

    const assignee = assignees.find(
        (user) => user.id === task.assignee_id
    );

    const overdue = isTaskOverdue(
        task.deadline,
        isCompleted,
    );

    const assigneeName = task.assignee_id === null
        ? "Unassigned"
        : assignee?.full_name ?? "Unavailable user";

    return (

        <article className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">

            <div className="flex items-start justify-between gap-2">

                <h4 className="break-all text-sm font-semibold text-slate-900">

                    {task.title}

                </h4>

                <span
                    className={`shrink-0 rounded-full px-2 py-1 text-xs font-medium capitalize ${priorityStyles[task.priority]}`}
                >

                    {task.priority}

                </span>

            </div>

            {task.description && (

                <p className="mt-2 line-clamp-3 break-words text-sm text-slate-600">

                    {task.description}

                </p>

            )}

            <div className="mt-4 space-y-2 text-xs">

                <div className="flex items-center justify-between gap-2">

                    <span className="text-slate-500">
                        Assignee
                    </span>

                    <span className="break-all font-medium text-slate-700">

                        {assigneeName}

                    </span>

                </div>

                <div className="flex items-center justify-between gap-2">

                    <span className="text-slate-500">
                        Deadline
                    </span>

                    <span
                        className={
                            overdue
                                ? "font-medium text-red-600"
                                : "text-slate-700"
                        }
                    >

                        {task.deadline
                            ? formatDeadline(task.deadline)
                            : "Not set"}

                    </span>

                </div>

                {overdue && (

                    <p className="font-medium text-red-600">

                        Overdue

                    </p>

                )}

                {isCompleted && (

                    <p className="font-medium text-green-600">

                        Completed

                    </p>

                )}

            </div>

            {(canEdit || canDelete) && (

                <div className="mt-4 flex gap-2 border-t border-slate-100 pt-3">

                    {canEdit && (

                        <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => onEdit(task)}
                            className="rounded-md bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-200 disabled:opacity-50"
                        >

                            Edit

                        </button>

                    )}

                    {canDelete && (

                        <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => void onDelete(task)}
                            className="rounded-md bg-red-50 px-3 py-1.5 text-xs font-medium text-red-600 hover:bg-red-100 disabled:opacity-50"
                        >

                            Delete

                        </button>

                    )}

                </div>

            )}

        </article>

    );

}