import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { sortTasks } from "../utils/taskSorting";
import KanbanColumn from "./KanbanColumn";
import TaskForm from "./TaskForm";

import { useAuth } from "../context/useAuth";

import {
    getColumns,
    createColumn,
    renameColumn,
    reorderColumns,
    deleteColumn,
} from "../services/kanbanService";

import {
    getTasks,
    getTaskAssignees,
    createTask,
    updateTask,
    deleteTask,
} from "../services/taskService";

import {
    canEditTask,
    canDeleteTask,
    getAssignableUsers,
} from "../utils/taskPermissions";

import type {
    KanbanColumn as KanbanColumnType,
} from "../types/kanban";

import type {
    Task,
    TaskCreate,
    TaskAssignee,
} from "../types/task";

import type {
    ProjectRole,
} from "../types/project";


interface KanbanBoardProps {

    workspaceId: number;

    projectId: number;

    currentRole: ProjectRole;

}


export default function KanbanBoard({
    workspaceId,
    projectId,
    currentRole,
}: KanbanBoardProps) {

    const { token, user } = useAuth();

    const [columns, setColumns] = useState<
        KanbanColumnType[]
    >([]);

    const [tasks, setTasks] = useState<Task[]>([]);

    const [assignees, setAssignees] = useState<
        TaskAssignee[]
    >([]);

    const [columnName, setColumnName] = useState("");

    const [showColumnForm, setShowColumnForm] =
        useState(false);

    const [showTaskForm, setShowTaskForm] =
        useState(false);

    const [selectedColumnId, setSelectedColumnId] =
        useState<number | null>(null);

    const [editingTask, setEditingTask] =
        useState<Task | undefined>(undefined);

    const [isLoading, setIsLoading] = useState(true);

    const [isBusy, setIsBusy] = useState(false);

    const [error, setError] = useState("");

    const [actionError, setActionError] = useState("");

    const [success, setSuccess] = useState("");


    useEffect(() => {

        if (!token) {
            return;
        }

        let cancelled = false;

        async function loadBoard() {

            try {

                const [
                    columnData,
                    taskData,
                    assigneeData,
                ] = await Promise.all([

                    getColumns(
                        workspaceId,
                        projectId,
                        token!,
                    ),

                    getTasks(
                        workspaceId,
                        projectId,
                        token!,
                    ),

                    getTaskAssignees(
                        workspaceId,
                        projectId,
                        token!,
                    ),

                ]);

                if (!cancelled) {

                    setColumns(columnData);

                    setTasks(taskData);

                    setAssignees(assigneeData);

                }

            } catch (error) {

                if (!cancelled) {

                    setError(
                        error instanceof Error
                            ? error.message
                            : "Unable to load Kanban board."
                    );

                }

            } finally {

                if (!cancelled) {
                    setIsLoading(false);
                }

            }

        }

        void loadBoard();

        return () => {
            cancelled = true;
        };

    }, [workspaceId, projectId, token]);


    function clearMessages() {

        setActionError("");

        setSuccess("");

    }


    function showError(
        error: unknown,
        fallback: string,
    ) {

        setActionError(
            error instanceof Error
                ? error.message
                : fallback
        );

    }


    async function refreshColumns() {

        if (!token) {
            return;
        }

        const data = await getColumns(
            workspaceId,
            projectId,
            token,
        );

        setColumns(data);

    }


    async function handleCreateColumn(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (!token || isBusy) {
            return;
        }

        clearMessages();

        if (columnName.trim().length < 2) {

            setActionError(
                "Column name must contain at least 2 characters."
            );

            return;

        }

        setIsBusy(true);

        try {

            await createColumn(
                workspaceId,
                projectId,
                { name: columnName.trim() },
                token,
            );

            setColumnName("");

            setShowColumnForm(false);

            await refreshColumns();

            setSuccess("Column created successfully.");

        } catch (error) {

            showError(
                error,
                "Unable to create column.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    async function handleRenameColumn(
        columnId: number,
        name: string,
    ): Promise<boolean> {

        if (!token || isBusy) {
            return false;
        }

        clearMessages();

        setIsBusy(true);

        try {

            const updated = await renameColumn(
                workspaceId,
                projectId,
                columnId,
                { name },
                token,
            );

            setColumns((previous) =>
                previous.map((column) =>
                    column.id === columnId
                        ? updated
                        : column
                )
            );

            setSuccess("Column renamed successfully.");

            return true;

        } catch (error) {

            showError(
                error,
                "Unable to rename column.",
            );

            return false;

        } finally {

            setIsBusy(false);

        }

    }


    async function handleDeleteColumn(
        columnId: number,
    ) {

        if (!token || isBusy) {
            return;
        }

        const column = columns.find(
            (item) => item.id === columnId
        );

        if (!column || column.is_default) {
            return;
        }

        clearMessages();

        if (tasks.some(
            (task) => task.column_id === columnId
        )) {

            setActionError(
                "Move or delete the tasks in this column first."
            );

            return;

        }

        if (!window.confirm(
            `Delete "${column.name}"?`
        )) {
            return;
        }

        setIsBusy(true);

        try {

            await deleteColumn(
                workspaceId,
                projectId,
                columnId,
                token,
            );

            if (selectedColumnId === columnId) {
                closeTaskForm();
            }

            await refreshColumns();

            setSuccess("Column deleted successfully.");

        } catch (error) {

            showError(
                error,
                "Unable to delete column.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    async function handleMoveColumn(
        columnId: number,
        direction: "left" | "right",
    ) {

        if (!token || isBusy) {
            return;
        }

        const index = columns.findIndex(
            (column) => column.id === columnId
        );

        if (index < 0 || columns[index].is_default) {
            return;
        }

        const targetIndex = direction === "left"
            ? index - 1
            : index + 1;

        if (
            targetIndex < 1 ||
            targetIndex >= columns.length - 1
        ) {
            return;
        }

        const reordered = [...columns];

        [
            reordered[index],
            reordered[targetIndex],
        ] = [
            reordered[targetIndex],
            reordered[index],
        ];

        clearMessages();

        setIsBusy(true);

        try {

            const updated = await reorderColumns(
                workspaceId,
                projectId,
                {
                    column_ids: reordered.map(
                        (column) => column.id
                    ),
                },
                token,
            );

            setColumns(updated);

            setSuccess("Column order updated.");

        } catch (error) {

            showError(
                error,
                "Unable to reorder columns.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    async function openCreateTask(
        columnId: number,
    ) {

        if (!token || isBusy) {
            return;
        }

        clearMessages();

        setIsBusy(true);

        try {

            const users = await getTaskAssignees(
                workspaceId,
                projectId,
                token,
            );

            setAssignees(users);

            setEditingTask(undefined);

            setSelectedColumnId(columnId);

            setShowColumnForm(false);

            setShowTaskForm(true);

        } catch (error) {

            showError(
                error,
                "Unable to load task assignees.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    async function openEditTask(task: Task) {

        if (
            !token ||
            !user ||
            isBusy ||
            !canEditTask(
                currentRole,
                user.id,
                task,
            )
        ) {
            return;
        }

        clearMessages();

        setIsBusy(true);

        try {

            const users = await getTaskAssignees(
                workspaceId,
                projectId,
                token,
            );

            setAssignees(users);

            setEditingTask(task);

            setSelectedColumnId(task.column_id);

            setShowColumnForm(false);

            setShowTaskForm(true);

        } catch (error) {

            showError(
                error,
                "Unable to load task assignees.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    function closeTaskForm() {

        setShowTaskForm(false);

        setEditingTask(undefined);

        setSelectedColumnId(null);

    }


    async function handleSaveTask(
        data: TaskCreate,
    ): Promise<boolean> {

        if (!token || !user || isBusy) {
            return false;
        }

        clearMessages();

        setIsBusy(true);

        try {

            if (editingTask) {

                const updated = await updateTask(
                    workspaceId,
                    projectId,
                    editingTask.id,
                    data,
                    token,
                );

                setTasks((previous) =>
                    previous.map((task) =>
                        task.id === updated.id
                            ? updated
                            : task
                    )
                );

                setSuccess("Task updated successfully.");

            } else {

                const created = await createTask(
                    workspaceId,
                    projectId,
                    data,
                    token,
                );

                setTasks((previous) => [
                    created,
                    ...previous,
                ]);

                setSuccess("Task created successfully.");

            }

            closeTaskForm();

            return true;

        } catch (error) {

            showError(
                error,
                "Unable to save task.",
            );

            return false;

        } finally {

            setIsBusy(false);

        }

    }


    async function handleDeleteTask(task: Task) {

        if (
            !token ||
            isBusy ||
            !canDeleteTask(currentRole)
        ) {
            return;
        }

        if (!window.confirm(
            `Delete "${task.title}"? This cannot be undone.`
        )) {
            return;
        }

        clearMessages();

        setIsBusy(true);

        try {

            await deleteTask(
                workspaceId,
                projectId,
                task.id,
                token,
            );

            setTasks((previous) =>
                previous.filter(
                    (item) => item.id !== task.id
                )
            );

            if (editingTask?.id === task.id) {
                closeTaskForm();
            }

            setSuccess("Task deleted successfully.");

        } catch (error) {

            showError(
                error,
                "Unable to delete task.",
            );

        } finally {

            setIsBusy(false);

        }

    }


    if (!user) {
        return null;
    }


    const assignableUsers = getAssignableUsers(
        currentRole,
        user.id,
        assignees,
    );


    return (

        <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">

            <div className="flex flex-wrap items-center justify-between gap-3">

                <div>

                    <h2 className="text-xl font-semibold text-slate-900">

                        Kanban Board

                    </h2>

                    <p className="mt-1 text-sm text-slate-500">

                        {columns.length} columns Â· {tasks.length} tasks

                    </p>

                </div>

                <button
                    type="button"
                    disabled={isBusy || isLoading || !!error}
                    onClick={() => {

                        closeTaskForm();

                        clearMessages();

                        setShowColumnForm(
                            !showColumnForm
                        );

                    }}
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                >

                    + Add Column

                </button>

            </div>

            {isLoading && (

                <p className="mt-6 text-sm text-slate-500">

                    Loading Kanban board...

                </p>

            )}

            {error && (

                <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-600">

                    {error}

                </p>

            )}

            {actionError && (

                <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-600">

                    {actionError}

                </p>

            )}

            {success && (

                <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">

                    {success}

                </p>

            )}

            {showColumnForm && (

                <form
                    onSubmit={handleCreateColumn}
                    className="mt-4 rounded-lg border border-slate-200 p-4"
                >

                    <label className="block text-sm font-medium text-slate-700">

                        Column name

                        <input
                            value={columnName}
                            onChange={(event) =>
                                setColumnName(
                                    event.target.value
                                )
                            }
                            maxLength={100}
                            required
                            disabled={isBusy}
                            className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                        />

                    </label>

                    <div className="mt-3 flex gap-2">

                        <button
                            type="submit"
                            disabled={isBusy}
                            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white"
                        >

                            Create Column

                        </button>

                        <button
                            type="button"
                            disabled={isBusy}
                            onClick={() =>
                                setShowColumnForm(false)
                            }
                            className="rounded-lg bg-slate-100 px-4 py-2 text-sm"
                        >

                            Cancel

                        </button>

                    </div>

                </form>

            )}

            {showTaskForm && selectedColumnId !== null && (

                <div className="mt-6">

                    <TaskForm
                        key={
                            editingTask
                                ? `edit-${editingTask.id}`
                                : `create-${selectedColumnId}`
                        }
                        task={editingTask}
                        columns={columns}
                        assignees={assignableUsers}
                        defaultColumnId={selectedColumnId}
                        isBusy={isBusy}
                        onSubmit={handleSaveTask}
                        onCancel={closeTaskForm}
                    />

                </div>

            )}

            {!isLoading && !error && (

                <div className="mt-6 flex items-start gap-4 overflow-x-auto pb-4">

                    {columns.map((column, index) => (

                        <KanbanColumn
                            key={column.id}
                            column={column}
                            tasks={sortTasks(
                            tasks.filter(
                                 (task) =>
                                     task.column_id === column.id
)
                            )}

                            assignees={assignees}
                            currentRole={currentRole}
                            currentUserId={user.id}
                            isBusy={isBusy}
                            canMoveLeft={
                                !column.is_default &&
                                index > 1
                            }
                            canMoveRight={
                                !column.is_default &&
                                index < columns.length - 2
                            }
                            onRename={handleRenameColumn}
                            onDelete={handleDeleteColumn}
                            onMove={handleMoveColumn}
                            onAddTask={(columnId) =>
                                void openCreateTask(columnId)
                            }
                            onEditTask={(task) =>
                                void openEditTask(task)
                            }
                            onDeleteTask={handleDeleteTask}
                        />

                    ))}

                </div>

            )}

        </section>

    );

}