import { useState } from "react";
import type { FormEvent } from "react";

import type {
  KanbanColumn as KanbanColumnType,
} from "../types/kanban";


interface KanbanColumnProps {

  column: KanbanColumnType;

  isBusy: boolean;

  canMoveLeft: boolean;

  canMoveRight: boolean;

  onRename: (
    columnId: number,
    name: string,
  ) => Promise<boolean>;

  onDelete: (columnId: number) => Promise<void>;

  onMove: (
    columnId: number,
    direction: "left" | "right",
  ) => Promise<void>;

}


function getColumnColor(
  column: KanbanColumnType,
): string {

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
  isBusy,
  canMoveLeft,
  canMoveRight,
  onRename,
  onDelete,
  onMove,
}: KanbanColumnProps) {

  const [isEditing, setIsEditing] = useState(false);

  const [name, setName] = useState(column.name);

  const [error, setError] = useState("");


  async function handleRename(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (isBusy || column.is_default) return;

    setError("");

    if (name.trim().length < 2) {

      setError(
        "Column name must contain at least 2 characters.",
      );

      return;

    }

    const updated = await onRename(
      column.id,
      name.trim(),
    );

    if (updated) {
      setIsEditing(false);
    }

  }


  function cancelEditing() {

    setName(column.name);
    setError("");
    setIsEditing(false);

  }


  return (

    <article className="w-72 shrink-0 rounded-xl border border-slate-200 bg-slate-50">

      <div
        className={`h-1.5 rounded-t-xl ${getColumnColor(column)}`}
      />

      <div className="p-4">

        <div className="flex items-start justify-between gap-2">

          <h3 className="break-all font-semibold text-slate-900">
            {column.name}
          </h3>

          <span className="rounded-full bg-slate-200 px-2 py-1 text-xs text-slate-600">
            0
          </span>

        </div>

        <p className="mt-1 text-xs text-slate-500">

          {column.is_default
            ? "Default column"
            : "Custom column"}

        </p>

        {!column.is_default && !isEditing && (

          <div className="mt-4 flex flex-wrap gap-2">

            <button
              type="button"
              disabled={isBusy || !canMoveLeft}
              onClick={() =>
                void onMove(column.id, "left")
              }
              aria-label={`Move ${column.name} left`}
              className="rounded border border-slate-300 px-2 py-1 text-sm hover:bg-white disabled:opacity-30"
            >
              ←
            </button>

            <button
              type="button"
              disabled={isBusy || !canMoveRight}
              onClick={() =>
                void onMove(column.id, "right")
              }
              aria-label={`Move ${column.name} right`}
              className="rounded border border-slate-300 px-2 py-1 text-sm hover:bg-white disabled:opacity-30"
            >
              →
            </button>

            <button
              type="button"
              disabled={isBusy}
              onClick={() => {

                setName(column.name);
                setError("");
                setIsEditing(true);

              }}
              className="rounded border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-white disabled:opacity-50"
            >
              Rename
            </button>

            <button
              type="button"
              disabled={isBusy}
              onClick={() =>
                void onDelete(column.id)
              }
              className="rounded border border-red-200 px-2 py-1 text-xs text-red-600 hover:bg-red-50 disabled:opacity-50"
            >
              Delete
            </button>

          </div>

        )}

        {isEditing && (

          <form
            onSubmit={handleRename}
            className="mt-4 space-y-3"
          >

            <input
              type="text"
              aria-label="Column name"
              value={name}
              onChange={(event) =>
                setName(event.target.value)
              }
              required
              maxLength={100}
              disabled={isBusy}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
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
                className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                Save
              </button>

              <button
                type="button"
                disabled={isBusy}
                onClick={cancelEditing}
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-700"
              >
                Cancel
              </button>

            </div>

          </form>

        )}

        <div className="mt-5 flex min-h-32 items-center justify-center rounded-lg border border-dashed border-slate-300 bg-white">

          <p className="text-sm text-slate-400">
            No tasks yet
          </p>

        </div>

      </div>

    </article>

  );

}