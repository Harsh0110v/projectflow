import { useState } from "react";
import type { FormEvent } from "react";

import type {
  Task,
  TaskCreate,
  TaskPriority,
  TaskAssignee,
} from "../types/task";

import type { KanbanColumn } from "../types/kanban";

interface TaskFormProps {
  task?: Task;
  columns: KanbanColumn[];
  assignees: TaskAssignee[];
  defaultColumnId: number;
  isBusy: boolean;
  onSubmit: (data: TaskCreate) => Promise<boolean>;
  onCancel: () => void;
}

const inputClass =
  "mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500 disabled:bg-slate-100";

const labelClass = "block text-sm font-medium text-slate-700";

export default function TaskForm({
  task,
  columns,
  assignees,
  defaultColumnId,
  isBusy,
  onSubmit,
  onCancel,
}: TaskFormProps) {
  const [form, setForm] = useState({
    title: task?.title ?? "",
    description: task?.description ?? "",
    columnId: task?.column_id ?? defaultColumnId,
    priority: task?.priority ?? ("medium" as TaskPriority),
    assigneeId: task?.assignee_id?.toString() ?? "",
    deadline: task?.deadline ?? "",
  });

  const [error, setError] = useState("");

  function updateField<K extends keyof typeof form>(
    field: K,
    value: (typeof form)[K],
  ) {
    setForm((previous) => ({ ...previous, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (isBusy) return;

    setError("");

    const { title, description, columnId, priority, assigneeId, deadline } =
      form;

    if (title.trim().length < 2) {
      setError("Task title must contain at least 2 characters.");
      return;
    }

    if (!columns.some((column) => column.id === columnId)) {
      setError("Please select a valid column.");
      return;
    }

    await onSubmit({
      title: title.trim(),
      description: description.trim() || null,
      column_id: columnId,
      priority,
      assignee_id: assigneeId ? Number(assigneeId) : null,
      deadline: deadline || null,
    });
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-200 bg-white p-5"
    >
      <h3 className="text-lg font-semibold text-slate-900">
        {task ? "Edit Task" : "Create Task"}
      </h3>

      {error && (
        <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-600">
          {error}
        </p>
      )}

      <fieldset disabled={isBusy} className="mt-4 space-y-4">
        <label className={labelClass}>
          Task title
          <input
            type="text"
            value={form.title}
            onChange={(event) => updateField("title", event.target.value)}
            required
            maxLength={200}
            placeholder="Enter task title"
            className={inputClass}
          />
        </label>

        <label className={labelClass}>
          Description
          <textarea
            value={form.description}
            onChange={(event) =>
              updateField("description", event.target.value)
            }
            rows={4}
            maxLength={10000}
            placeholder="Describe the task"
            className={inputClass}
          />
        </label>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className={labelClass}>
            Kanban column
            <select
              value={form.columnId}
              onChange={(event) =>
                updateField("columnId", Number(event.target.value))
              }
              className={inputClass}
              required
            >
              {columns.map((column) => (
                <option key={column.id} value={column.id}>
                  {column.name}
                </option>
              ))}
            </select>
          </label>

          <label className={labelClass}>
            Priority
            <select
              value={form.priority}
              onChange={(event) =>
                updateField("priority", event.target.value as TaskPriority)
              }
              className={inputClass}
            >
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </label>

          <label className={labelClass}>
            Assignee
            <select
              value={form.assigneeId}
              onChange={(event) =>
                updateField("assigneeId", event.target.value)
              }
              className={inputClass}
            >
              <option value="">Unassigned</option>

              {assignees.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.full_name}
                </option>
              ))}
            </select>
          </label>

          <label className={labelClass}>
            Deadline
            <input
              type="date"
              value={form.deadline}
              onChange={(event) =>
                updateField("deadline", event.target.value)
              }
              className={inputClass}
            />
          </label>
        </div>

        <div className="flex justify-end gap-3 border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>

          <button
            type="submit"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {isBusy ? "Saving..." : task ? "Save Changes" : "Create Task"}
          </button>
        </div>
      </fieldset>
    </form>
  );
}