import { useState } from "react";
import type { FormEvent } from "react";

import TaskCard from "./TaskCard";
import DraggableTask from "./DraggableTask";

import type { KanbanColumn as Column } from "../types/kanban";
import type { ProjectRole } from "../types/project";
import type { Task, TaskAssignee } from "../types/task";

import {
    canEditTask,
    canDeleteTask,
} from "../utils/taskPermissions";


interface KanbanColumnProps {

    column: Column;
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
    ) => Promise<void>;

    onDelete: (
        columnId: number,
    ) => Promise<void>;

    onMove: (
        columnId: number,
        direction: "left" | "right",
    ) => Promise<void>;

    onAddTask: (columnId: number) => void;

    onEditTask: (task: Task) => void;

    onDeleteTask: (task: Task) => Promise<void>;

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

    const [isRenaming, setIsRenaming] = useState(false);

    const [name, setName] = useState(column.name);

    const [error, setError] = useState("");


    async function handleRename(event: FormEvent) {

        event.preventDefault();

        const trimmedName = name.trim();

        if (trimmedName.length < 2) {

            setError(
                "Column name must contain at least two characters."
            );

            return;

        }

        setError("");

        await onRename(column.id, trimmedName);

        setIsRenaming(false);

    }


    function cancelRename() {

        setName(column.name);

        setError("");

        setIsRenaming(false);

    }


    return (

        <section
            className={`flex min-h-[420px] w-80 shrink-0 flex-col rounded-xl border p-4 ${
                column.is_completed
                    ? "border-green-200 bg-green-50"
                    : "border-slate-200 bg-slate-100"
            }`}
        >

            <div className="mb-4">

                <div className="flex items-center justify-between gap-2">

                    <h3 className="break-all font-semibold text-slate-800">

                        {column.name}

                    </h3>

                    <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600">

                        {tasks.length}

                    </span>

                </div>

                {column.is_default && (

                    <p className="mt-1 text-xs text-slate-500">

                        Default column

                    </p>

                )}

            </div>


            {!column.is_default && !isRenaming && (

                <div className="mb-4 flex flex-wrap gap-2">

                    <button
                        type="button"
                        disabled={isBusy || !canMoveLeft}
                        onClick={() => onMove(column.id, "left")}
                        className="rounded border bg-white px-2 py-1 text-xs disabled:opacity-40"
                    >

                        ←

                    </button>

                    <button
                        type="button"
                        disabled={isBusy || !canMoveRight}
                        onClick={() => onMove(column.id, "right")}
                        className="rounded border bg-white px-2 py-1 text-xs disabled:opacity-40"
                    >

                        →

                    </button>

                    <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => {

                            setName(column.name);

                            setIsRenaming(true);

                        }}
                        className="rounded border bg-white px-2 py-1 text-xs disabled:opacity-40"
                    >

                        Rename

                    </button>

                    <button
                        type="button"
                        disabled={isBusy || tasks.length > 0}
                        onClick={() => onDelete(column.id)}
                        className="rounded border border-red-200 bg-white px-2 py-1 text-xs text-red-600 disabled:opacity-40"
                    >

                        Delete

                    </button>

                </div>

            )}


            {isRenaming && (

                <form
                    onSubmit={handleRename}
                    className="mb-4 space-y-2"
                >

                    <input
                        value={name}
                        onChange={(event) => setName(event.target.value)}
                        maxLength={100}
                        disabled={isBusy}
                        className="w-full rounded border border-slate-300 bg-white p-2 text-sm"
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
                            className="rounded bg-blue-600 px-3 py-1 text-xs text-white disabled:opacity-40"
                        >

                            Save

                        </button>

                        <button
                            type="button"
                            disabled={isBusy}
                            onClick={cancelRename}
                            className="rounded border bg-white px-3 py-1 text-xs"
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
                className="mb-4 w-full rounded-lg border border-dashed border-slate-400 bg-white py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40"
            >

                + Add Task

            </button>


            <div className="flex flex-1 flex-col gap-3">

                {tasks.length === 0 && (

                    <p className="rounded-lg border border-dashed border-slate-300 p-4 text-center text-sm text-slate-500">

                        No tasks yet

                    </p>

                )}


                {tasks.map((task) => (

                    <DraggableTask
                        key={task.id}
                        taskId={task.id}
                        disabled={
                            isBusy ||
                            !canEditTask(
                                currentRole,
                                currentUserId,
                                task,
                            )
                        }
                    >

                        <TaskCard
                            task={task}
                            assignees={assignees}
                            isCompleted={column.is_completed}
                            canEdit={canEditTask(
                                currentRole,
                                currentUserId,
                                task,
                            )}
                            canDelete={canDeleteTask(currentRole)}
                            isBusy={isBusy}
                            onEdit={onEditTask}
                            onDelete={onDeleteTask}
                        />

                    </DraggableTask>

                ))}

            </div>

        </section>

    );

}