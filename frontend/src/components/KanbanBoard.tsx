import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
    DndContext,
    DragOverlay,
    PointerSensor,
    KeyboardSensor,
    useSensor,
    useSensors,
    closestCenter,
} from "@dnd-kit/core";

import type {
    DragStartEvent,
    DragEndEvent,
} from "@dnd-kit/core";

import KanbanColumn from "./KanbanColumn";
import DroppableColumn from "./DroppableColumn";
import TaskCard from "./TaskCard";
import TaskForm from "./TaskForm";

import { useAuth } from "../context/useAuth";

import {
    getColumns,
    createColumn,
    renameColumn,
    deleteColumn,
    reorderColumns,
} from "../services/kanbanService";

import {
    getTasks,
    createTask,
    updateTask,
    deleteTask,
    getTaskAssignees,
} from "../services/taskService";

import {
    canEditTask,
    canDeleteTask,
    getAssignableUsers,
} from "../utils/taskPermissions";

import { sortTasks } from "../utils/taskSorting";

import { moveTaskToColumn } from "../utils/taskMovement";

import type {
    KanbanColumn as Column,
} from "../types/kanban";

import type { ProjectRole } from "../types/project";

import type {
    Task,
    TaskCreate,
    TaskAssignee,
} from "../types/task";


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

    const [columns, setColumns] = useState<Column[]>([]);

    const [tasks, setTasks] = useState<Task[]>([]);

    const [assignees, setAssignees] = useState<TaskAssignee[]>([]);

    const [columnName, setColumnName] = useState("");

    const [showColumnForm, setShowColumnForm] = useState(false);

    const [showTaskForm, setShowTaskForm] = useState(false);

    const [selectedColumnId, setSelectedColumnId] =
        useState<number | null>(null);

    const [editingTask, setEditingTask] =
        useState<Task | undefined>(undefined);

    const [activeTask, setActiveTask] =
        useState<Task | null>(null);

    const [isLoading, setIsLoading] = useState(true);

    const [isBusy, setIsBusy] = useState(false);

    const [error, setError] = useState("");

    const [actionError, setActionError] = useState("");

    const [success, setSuccess] = useState("");


    const sensors = useSensors(

        useSensor(PointerSensor, {

            activationConstraint: {
                distance: 8,
            },

        }),

        useSensor(KeyboardSensor),

    );


    useEffect(() => {

        if (!token) {

            return;

        }

        let cancelled = false;

        async function loadBoard() {

            setIsLoading(true);

            setError("");

            try {

                const [
                    projectColumns,
                    projectTasks,
                    projectAssignees,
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

                    setColumns(projectColumns);

                    setTasks(projectTasks);

                    setAssignees(projectAssignees);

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


    function showError(error: unknown) {

        setActionError(
            error instanceof Error
                ? error.message
                : "Something went wrong."
        );

    }


    async function refreshColumns() {

        if (!token) {

            return;

        }

        const updatedColumns = await getColumns(
            workspaceId,
            projectId,
            token,
        );

        setColumns(updatedColumns);

    }


    async function handleCreateColumn(event: FormEvent) {

        event.preventDefault();

        if (!token || isBusy) {

            return;

        }

        clearMessages();

        const name = columnName.trim();

        if (name.length < 2) {

            setActionError(
                "Column name must contain at least two characters."
            );

            return;

        }

        setIsBusy(true);

        try {

            await createColumn(
                workspaceId,
                projectId,
                { name },
                token,
            );

            await refreshColumns();

            setColumnName("");

            setShowColumnForm(false);

            setSuccess("Column created successfully.");

        } catch (error) {

            showError(error);

        } finally {

            setIsBusy(false);

        }

    }


    async function handleRenameColumn(
        columnId: number,
        name: string,
    ) {

        if (!token || isBusy) {

            return;

        }

        clearMessages();

        setIsBusy(true);

        try {

            const updatedColumn = await renameColumn(
                workspaceId,
                projectId,
                columnId,
                { name },
                token,
            );

            setColumns((currentColumns) =>

                currentColumns.map((column) =>

                    column.id === updatedColumn.id
                        ? updatedColumn
                        : column

                )

            );

            setSuccess("Column renamed successfully.");

        } catch (error) {

            showError(error);

        } finally {

            setIsBusy(false);

        }

    }


    async function handleDeleteColumn(columnId: number) {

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

        if (tasks.some((task) => task.column_id === columnId)) {

            setActionError(
                "Move or delete all tasks before deleting this column."
            );

            return;

        }

        if (!window.confirm(`Delete "${column.name}"?`)) {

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

            await refreshColumns();

            if (selectedColumnId === columnId) {

                closeTaskForm();

            }

            setSuccess("Column deleted successfully.");

        } catch (error) {

            showError(error);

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

        if (index === -1 || columns[index].is_default) {

            return;

        }

        const targetIndex =
            direction === "left"
                ? index - 1
                : index + 1;

        if (
            targetIndex < 1 ||
            targetIndex >= columns.length - 1
        ) {

            return;

        }

        const updatedColumns = [...columns];

        [
            updatedColumns[index],
            updatedColumns[targetIndex],
        ] = [
            updatedColumns[targetIndex],
            updatedColumns[index],
        ];

        clearMessages();

        setIsBusy(true);

        try {

            await reorderColumns(
                workspaceId,
                projectId,
                {
                    column_ids: updatedColumns.map(
                        (column) => column.id
                    ),
                },
                token,
            );

            await refreshColumns();

            setSuccess("Column order updated.");

        } catch (error) {

            showError(error);

        } finally {

            setIsBusy(false);

        }

    }


    async function openCreateTask(columnId: number) {

        if (!token || isBusy) {

            return;

        }

        clearMessages();

        setIsBusy(true);

        try {

            const updatedAssignees = await getTaskAssignees(
                workspaceId,
                projectId,
                token,
            );

            setAssignees(updatedAssignees);

            setEditingTask(undefined);

            setSelectedColumnId(columnId);

            setShowColumnForm(false);

            setShowTaskForm(true);

        } catch (error) {

            showError(error);

        } finally {

            setIsBusy(false);

        }

    }


    async function openEditTask(task: Task) {

        if (!token || !user || isBusy) {

            return;

        }

        if (!canEditTask(currentRole, user.id, task)) {

            return;

        }

        clearMessages();

        setIsBusy(true);

        try {

            const updatedAssignees = await getTaskAssignees(
                workspaceId,
                projectId,
                token,
            );

            setAssignees(updatedAssignees);

            setEditingTask(task);

            setSelectedColumnId(task.column_id);

            setShowColumnForm(false);

            setShowTaskForm(true);

        } catch (error) {

            showError(error);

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

        if (!token || isBusy) {

            return false;

        }

        clearMessages();

        setIsBusy(true);

        try {

            if (editingTask) {

                const updatedTask = await updateTask(
                    workspaceId,
                    projectId,
                    editingTask.id,
                    data,
                    token,
                );

                setTasks((currentTasks) =>

                    currentTasks.map((task) =>

                        task.id === updatedTask.id
                            ? updatedTask
                            : task

                    )

                );

                setSuccess("Task updated successfully.");

            } else {

                const newTask = await createTask(
                    workspaceId,
                    projectId,
                    data,
                    token,
                );

                setTasks((currentTasks) => [

                    newTask,

                    ...currentTasks,

                ]);

                setSuccess("Task created successfully.");

            }

            closeTaskForm();

            return true;

        } catch (error) {

            showError(error);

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

        if (!window.confirm(`Delete "${task.title}"?`)) {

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

            setTasks((currentTasks) =>

                currentTasks.filter(
                    (item) => item.id !== task.id
                )

            );

            if (editingTask?.id === task.id) {

                closeTaskForm();

            }

            setSuccess("Task deleted successfully.");

        } catch (error) {

            showError(error);

        } finally {

            setIsBusy(false);

        }

    }


    function handleDragStart(event: DragStartEvent) {

        if (!user || isBusy) {

            return;

        }

        const taskId = event.active.data.current?.taskId;

        const task = tasks.find(
            (item) => item.id === taskId
        );

        if (
            task &&
            canEditTask(currentRole, user.id, task)
        ) {

            setActiveTask(task);

        }

    }


    function handleDragCancel() {

        setActiveTask(null);

    }


    async function handleDragEnd(event: DragEndEvent) {

        setActiveTask(null);

        const { active, over } = event;

        if (!over || !token || !user || isBusy) {

            return;

        }

        const taskId = active.data.current?.taskId;

        const columnId = over.data.current?.columnId;

        if (
            typeof taskId !== "number" ||
            typeof columnId !== "number"
        ) {

            return;

        }

        const task = tasks.find(
            (item) => item.id === taskId
        );

        const targetColumn = columns.find(
            (column) => column.id === columnId
        );

        if (
            !task ||
            !targetColumn ||
            task.column_id === columnId
        ) {

            return;

        }

        if (!canEditTask(currentRole, user.id, task)) {

            return;

        }

        const previousTasks = tasks;

        clearMessages();

        setIsBusy(true);

        setTasks(
            moveTaskToColumn(
                tasks,
                taskId,
                columnId,
            )
        );

        try {

            const updatedTask = await updateTask(
                workspaceId,
                projectId,
                taskId,
                {
                    column_id: columnId,
                },
                token,
            );

            setTasks((currentTasks) =>

                currentTasks.map((item) =>

                    item.id === updatedTask.id
                        ? updatedTask
                        : item

                )

            );

            if (editingTask?.id === taskId) {

                closeTaskForm();

            }

            setSuccess("Task moved successfully.");

        } catch (error) {

            setTasks(previousTasks);

            showError(error);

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

        <section className="rounded-xl border border-slate-200 bg-white p-6">

            <div className="mb-6 flex flex-wrap items-center justify-between gap-4">

                <div>

                    <h2 className="text-xl font-semibold text-slate-800">

                        Kanban Board

                    </h2>

                    <p className="mt-1 text-sm text-slate-500">

                        {columns.length} columns · {tasks.length} tasks

                    </p>

                    <p className="mt-1 text-xs text-slate-500">

                        Drag tasks between columns. Tasks are automatically sorted by priority.

                    </p>

                </div>

                <button
                    type="button"
                    disabled={isBusy || isLoading || Boolean(error)}
                    onClick={() => {

                        clearMessages();

                        closeTaskForm();

                        setShowColumnForm(!showColumnForm);

                    }}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                >

                    {showColumnForm
                        ? "Cancel"
                        : "+ Add Column"}

                </button>

            </div>


            {isLoading && (

                <p className="text-sm text-slate-500">

                    Loading Kanban board...

                </p>

            )}


            {error && (

                <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">

                    {error}

                </div>

            )}


            {actionError && (

                <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">

                    {actionError}

                </div>

            )}


            {success && (

                <div className="mb-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">

                    {success}

                </div>

            )}


            {showColumnForm && (

                <form
                    onSubmit={handleCreateColumn}
                    className="mb-6 rounded-lg border border-slate-200 bg-slate-50 p-4"
                >

                    <label className="mb-2 block text-sm font-medium text-slate-700">

                        Column name

                    </label>

                    <div className="flex flex-wrap gap-3">

                        <input
                            value={columnName}
                            onChange={(event) =>
                                setColumnName(event.target.value)
                            }
                            maxLength={100}
                            disabled={isBusy}
                            placeholder="Enter column name"
                            className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                        />

                        <button
                            type="submit"
                            disabled={isBusy}
                            className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-50"
                        >

                            Create Column

                        </button>

                    </div>

                </form>

            )}


            {showTaskForm && selectedColumnId !== null && (

                <div className="mb-6 rounded-xl border border-slate-200 bg-slate-50 p-4">

                    <h3 className="mb-4 font-semibold text-slate-800">

                        {editingTask ? "Edit Task" : "Create Task"}

                    </h3>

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

                <DndContext
                    sensors={sensors}
                    collisionDetection={closestCenter}
                    onDragStart={handleDragStart}
                    onDragEnd={handleDragEnd}
                    onDragCancel={handleDragCancel}
                >

                    <div className="flex items-stretch gap-4 overflow-x-auto pb-4">

                        {columns.map((column, index) => (

                            <DroppableColumn
                                key={column.id}
                                columnId={column.id}
                                disabled={isBusy}
                            >

                                <KanbanColumn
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
                                    canMoveLeft={index > 1}
                                    canMoveRight={
                                        index < columns.length - 2
                                    }
                                    onRename={handleRenameColumn}
                                    onDelete={handleDeleteColumn}
                                    onMove={handleMoveColumn}
                                    onAddTask={openCreateTask}
                                    onEditTask={openEditTask}
                                    onDeleteTask={handleDeleteTask}
                                />

                            </DroppableColumn>

                        ))}

                    </div>


                    <DragOverlay dropAnimation={null}>

                        {activeTask && (

                            <div className="w-72 cursor-grabbing shadow-xl">

                                <TaskCard
                                    task={activeTask}
                                    assignees={assignees}
                                    isCompleted={
                                        columns.some(
                                            (column) =>
                                                column.id === activeTask.column_id &&
                                                column.is_completed
                                        )
                                    }
                                    canEdit={false}
                                    canDelete={false}
                                    isBusy={true}
                                    onEdit={() => {}}
                                    onDelete={async () => {}}
                                />

                            </div>

                        )}

                    </DragOverlay>

                </DndContext>

            )}

        </section>

    );

}   