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

import type { DragStartEvent, DragEndEvent } from "@dnd-kit/core";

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

import type { KanbanColumn as Column } from "../types/kanban";
import type { ProjectRole } from "../types/project";
import type { Task, TaskCreate, TaskAssignee } from "../types/task";

interface KanbanBoardProps {
  workspaceId: number;
  projectId: number;
  currentRole: ProjectRole;
}

interface TaskFormState {
  columnId: number;
  task?: Task;
}

const errorClass =
  "mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700";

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
  const [taskForm, setTaskForm] = useState<TaskFormState | null>(null);
  const [activeTask, setActiveTask] = useState<Task | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [success, setSuccess] = useState("");

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 8 },
    }),
    useSensor(KeyboardSensor),
  );

  useEffect(() => {
    if (!token) return;

    let cancelled = false;

    Promise.all([
      getColumns(workspaceId, projectId, token),
      getTasks(workspaceId, projectId, token),
      getTaskAssignees(workspaceId, projectId, token),
    ])
      .then(([projectColumns, projectTasks, projectAssignees]) => {
        if (!cancelled) {
          setColumns(projectColumns);
          setTasks(projectTasks);
          setAssignees(projectAssignees);
          setError("");
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load Kanban board.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [workspaceId, projectId, token]);

  function clearMessages() {
    setActionError("");
    setSuccess("");
  }

  async function runAction(
    action: () => Promise<void>,
    successMessage?: string,
  ): Promise<boolean> {
    clearMessages();
    setIsBusy(true);

    try {
      await action();

      if (successMessage) setSuccess(successMessage);

      return true;
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Something went wrong.",
      );
      return false;
    } finally {
      setIsBusy(false);
    }
  }

  async function refreshColumns() {
    if (!token) return;

    setColumns(await getColumns(workspaceId, projectId, token));
  }

  function replaceTask(updatedTask: Task) {
    setTasks((previous) =>
      previous.map((task) =>
        task.id === updatedTask.id ? updatedTask : task,
      ),
    );
  }

  function closeTaskForm() {
    setTaskForm(null);
  }

  async function handleCreateColumn(event: FormEvent) {
    event.preventDefault();

    if (!token || isBusy) return;

    clearMessages();

    const name = columnName.trim();

    if (name.length < 2) {
      setActionError("Column name must contain at least two characters.");
      return;
    }

    await runAction(async () => {
      await createColumn(workspaceId, projectId, { name }, token);
      await refreshColumns();

      setColumnName("");
      setShowColumnForm(false);
    }, "Column created successfully.");
  }

  async function handleRenameColumn(columnId: number, name: string) {
    if (!token || isBusy) return;

    await runAction(async () => {
      const updatedColumn = await renameColumn(
        workspaceId,
        projectId,
        columnId,
        { name },
        token,
      );

      setColumns((previous) =>
        previous.map((column) =>
          column.id === updatedColumn.id ? updatedColumn : column,
        ),
      );
    }, "Column renamed successfully.");
  }

  async function handleDeleteColumn(columnId: number) {
    if (!token || isBusy) return;

    const column = columns.find((item) => item.id === columnId);

    if (!column || column.is_default) return;

    clearMessages();

    if (tasks.some((task) => task.column_id === columnId)) {
      setActionError("Move or delete all tasks before deleting this column.");
      return;
    }

    if (!window.confirm(`Delete "${column.name}"?`)) return;

    await runAction(async () => {
      await deleteColumn(workspaceId, projectId, columnId, token);
      await refreshColumns();

      if (taskForm?.columnId === columnId) closeTaskForm();
    }, "Column deleted successfully.");
  }

  async function handleMoveColumn(
    columnId: number,
    direction: "left" | "right",
  ) {
    if (!token || isBusy) return;

    const index = columns.findIndex((column) => column.id === columnId);

    if (index === -1 || columns[index].is_default) return;

    const targetIndex = direction === "left" ? index - 1 : index + 1;

    if (targetIndex < 1 || targetIndex >= columns.length - 1) return;

    const updatedColumns = [...columns];

    [updatedColumns[index], updatedColumns[targetIndex]] = [
      updatedColumns[targetIndex],
      updatedColumns[index],
    ];

    await runAction(async () => {
      await reorderColumns(
        workspaceId,
        projectId,
        { column_ids: updatedColumns.map((column) => column.id) },
        token,
      );

      await refreshColumns();
    }, "Column order updated.");
  }

  async function openTaskForm(columnId: number, task?: Task) {
    if (!token || isBusy) return;

    await runAction(async () => {
      const updatedAssignees = await getTaskAssignees(
        workspaceId,
        projectId,
        token,
      );

      setAssignees(updatedAssignees);
      setShowColumnForm(false);
      setTaskForm({ columnId, task });
    });
  }

  async function openCreateTask(columnId: number) {
    await openTaskForm(columnId);
  }

  async function openEditTask(task: Task) {
    if (!user || !canEditTask(currentRole, user.id, task)) return;

    await openTaskForm(task.column_id, task);
  }

  async function handleSaveTask(data: TaskCreate): Promise<boolean> {
    if (!token || isBusy || !taskForm) return false;

    const editingTask = taskForm.task;

    return runAction(async () => {
      if (editingTask) {
        const updatedTask = await updateTask(
          workspaceId,
          projectId,
          editingTask.id,
          data,
          token,
        );

        replaceTask(updatedTask);
      } else {
        const newTask = await createTask(
          workspaceId,
          projectId,
          data,
          token,
        );

        setTasks((previous) => [newTask, ...previous]);
      }

      closeTaskForm();
    }, editingTask ? "Task updated successfully." : "Task created successfully.");
  }

  async function handleDeleteTask(task: Task) {
    if (!token || isBusy || !canDeleteTask(currentRole)) return;

    if (!window.confirm(`Delete "${task.title}"?`)) return;

    await runAction(async () => {
      await deleteTask(workspaceId, projectId, task.id, token);

      setTasks((previous) =>
        previous.filter((item) => item.id !== task.id),
      );

      if (taskForm?.task?.id === task.id) closeTaskForm();
    }, "Task deleted successfully.");
  }

  function handleDragStart(event: DragStartEvent) {
    if (!user || isBusy) return;

    const taskId = event.active.data.current?.taskId;
    const task = tasks.find((item) => item.id === taskId);

    if (task && canEditTask(currentRole, user.id, task)) {
      setActiveTask(task);
    }
  }

  async function handleDragEnd(event: DragEndEvent) {
    setActiveTask(null);

    const { active, over } = event;

    if (!over || !token || !user || isBusy) return;

    const taskId = active.data.current?.taskId;
    const columnId = over.data.current?.columnId;

    if (typeof taskId !== "number" || typeof columnId !== "number") {
      return;
    }

    const task = tasks.find((item) => item.id === taskId);
    const targetColumn = columns.find((column) => column.id === columnId);

    if (!task || !targetColumn || task.column_id === columnId) return;

    if (!canEditTask(currentRole, user.id, task)) return;

    const previousTasks = tasks;

    await runAction(async () => {
      setTasks(moveTaskToColumn(tasks, taskId, columnId));

      try {
        const updatedTask = await updateTask(
          workspaceId,
          projectId,
          taskId,
          { column_id: columnId },
          token,
        );

        replaceTask(updatedTask);

        if (taskForm?.task?.id === taskId) closeTaskForm();
      } catch (err) {
        setTasks(previousTasks);
        throw err;
      }
    }, "Task moved successfully.");
  }

  if (!user) return null;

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
            {columns.length} columns &middot; {tasks.length} tasks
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
            setShowColumnForm((previous) => !previous);
          }}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {showColumnForm ? "Cancel" : "+ Add Column"}
        </button>
      </div>

      {isLoading && (
        <p className="text-sm text-slate-500">Loading Kanban board...</p>
      )}

      {error && <div className={errorClass}>{error}</div>}
      {actionError && <div className={errorClass}>{actionError}</div>}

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
          <label
            htmlFor="column-name"
            className="mb-2 block text-sm font-medium text-slate-700"
          >
            Column name
          </label>

          <div className="flex flex-wrap gap-3">
            <input
              id="column-name"
              value={columnName}
              onChange={(event) => setColumnName(event.target.value)}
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

      {taskForm && (
        <div className="mb-6 rounded-xl border border-slate-200 bg-slate-50 p-4">
          <h3 className="mb-4 font-semibold text-slate-800">
            {taskForm.task ? "Edit Task" : "Create Task"}
          </h3>

          <TaskForm
            key={
              taskForm.task
                ? `edit-${taskForm.task.id}`
                : `create-${taskForm.columnId}`
            }
            task={taskForm.task}
            columns={columns}
            assignees={assignableUsers}
            defaultColumnId={taskForm.columnId}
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
          onDragCancel={() => setActiveTask(null)}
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
                    tasks.filter((task) => task.column_id === column.id),
                  )}
                  assignees={assignees}
                  currentRole={currentRole}
                  currentUserId={user.id}
                  isBusy={isBusy}
                  canMoveLeft={index > 1}
                  canMoveRight={index < columns.length - 2}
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
                  isCompleted={columns.some(
                    (column) =>
                      column.id === activeTask.column_id &&
                      column.is_completed,
                  )}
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