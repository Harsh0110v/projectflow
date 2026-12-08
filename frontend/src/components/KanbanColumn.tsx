import { useState } from "react";
import type { FormEvent } from "react";

import TaskCard from "./TaskCard";

import type {
    KanbanColumn as KanbanColumnType,
} from "../types/kanban";

import type {
    Task,
    TaskAssignee,
} from "../types/task";

import type {
    ProjectRole,
} from "../types/project";

import {
    canEditTask,
    canDeleteTask,
} from "../utils/taskPermissions";


interface KanbanColumnProps {

    column: KanbanColumnType;

    tasks: Task[];

    assignees: TaskAssignee[];

    currentRole: ProjectRole;

    currentUserId: number;

    isBusy: boolean;

    canMoveLeft: boolean;

    canMoveRight: boolean;

    onRename: (
        columnId: number,
        name: string,
    ) => Promise<boolean>;

    onDelete: (
        columnId: number,
    ) => Promise<void>;

    onMove: (
        columnId: number,
        direction: "left" | "right",
    ) => Promise<void>;

    onAddTask: (
        columnId: number,
    ) => void;

    onEditTask: (
        task: Task,
    ) => void;

    onDeleteTask: (
        task: Task,
    ) => Promise<void>;

}


function getColumnColor(
    column: KanbanColumnType,
) {

    if (column.is_completed) {
        return "bg-green-500";
    }

    switch (column.name) {

        case "To Do":
            return "bg-slate-400";

        case "In Progress":
            return "bg-blue-500";

        case "Review":
            return "bg-amber-500";

        default:
            return "bg-purple-500";

    }

}


export default function KanbanColumn({
    column,
    tasks,
    assignees,
    currentRole,
    currentUserId,
    isBusy,
    canMoveLeft,
    canMoveRight,
    onRename,
    onDelete,
    onMove,
    onAddTask,
    onEditTask,
    onDeleteTask,
}: KanbanColumnProps) {

    const [isEditing, setIsEditing] = useState(false);

    const [name, setName] = useState(column.name);

    const [error, setError] = useState("");


    async function handleRename(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (isBusy || column.is_default) {
            return;
        }

        if (name.trim().length < 2) {

            setError(
                "Column name must contain at least 2 characters."
            );

            return;

        }

        setError("");

        const renamed = await onRename(
            column.id,
            name.trim(),
        );

        if (renamed) {
            setIsEditing(false);
        }

    }


    function cancelEditing() {

        setName(column.name);

        setError("");

        setIsEditing(false);

    }


    return (

        <article className="w-72 shrink-0 overflow-hidden rounded-xl border border-slate-200 bg-slate-50">

            <div
                className={`h-1.5 ${getColumnColor(column)}`}
            />

            <div className="p-4">

                <div className="flex items-center justify-between gap-2">

                    <h3 className="break-all font-semibold text-slate-900">

                        {column.name}

                    </h3>

                    <span className="rounded-full bg-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700">

                        {tasks.length}

                    </span>

                </div>

                <p className="mt-1 text-xs text-slate-500">

                    {column.is_default
                        ? "Default column"
                        : "Custom column"}

                </p>

                {!column.is_default && !isEditing && (

                    <div className="mt-3 flex flex-wrap gap-2">

                        <button
                            type="button"
                            disabled={isBusy || !canMoveLeft}
                            onClick={() =>
                                void onMove(column.id, "left")
                            }
                            className="rounded bg-white px-2 py-1 text-xs disabled:opacity-40"
                        >

                            ←

                        </button>

                        <button
                            type="button"
                            disabled={isBusy || !canMoveRight}
                            onClick={() =>
                                void onMove(column.id, "right")
                            }
                            className="rounded bg-white px-2 py-1 text-xs disabled:opacity-40"
                        >

                            →

                        </button>

                        <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => {

                                setName(column.name);

                                setIsEditing(true);

                            }}
                            className="rounded bg-white px-2 py-1 text-xs text-slate-700"
                        >

                            Rename

                        </button>

                        <button
                            type="button"
                            disabled={isBusy || tasks.length > 0}
                            title={
                                tasks.length > 0
                                    ? "Move or delete tasks first"
                                    : "Delete column"
                            }
                            onClick={() =>
                                void onDelete(column.id)
                            }
                            className="rounded bg-red-50 px-2 py-1 text-xs text-red-600 disabled:opacity-40"
                        >

                            Delete

                        </button>

                    </div>

                )}

                {isEditing && (

                    <form
                        onSubmit={handleRename}
                        className="mt-3 space-y-2"
                    >

                        <input
                            value={name}
                            onChange={(event) =>
                                setName(event.target.value)
                            }
                            maxLength={100}
                            required
                            disabled={isBusy}
                            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                        />

                        {error && (

                            <p className="text-xs text-red-600">

                                {error}

                            </p>

                        )}

                        <div className="flex gap-2">

                            <button
                                type="submit"
                                disabled={isBusy}
                                className="rounded bg-indigo-600 px-3 py-1.5 text-xs text-white"
                            >

                                Save

                            </button>

                            <button
                                type="button"
                                disabled={isBusy}
                                onClick={cancelEditing}
                                className="rounded bg-slate-200 px-3 py-1.5 text-xs"
                            >

                                Cancel

                            </button>

                        </div>

                    </form>

                )}

                <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => onAddTask(column.id)}
                    className="mt-4 w-full rounded-lg border border-dashed border-slate-300 py-2 text-sm font-medium text-slate-600 hover:bg-white disabled:opacity-50"
                >

                    + Add Task

                </button>

                <div className="mt-4 space-y-3">

                    {tasks.length === 0 && (

                        <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400">

                            No tasks yet

                        </div>

                    )}

                    {tasks.map((task) => (

                        <TaskCard
                            key={task.id}
                            task={task}
                            assignees={assignees}
                            isCompleted={column.is_completed}
                            canEdit={canEditTask(
                                currentRole,
                                currentUserId,
                                task,
                            )}
                            canDelete={canDeleteTask(
                                currentRole,
                            )}
                            isBusy={isBusy}
                            onEdit={onEditTask}
                            onDelete={onDeleteTask}
                        />

                    ))}

                </div>

            </div>

        </article>

    );

}