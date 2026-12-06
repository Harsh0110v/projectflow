import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import KanbanColumn from "./KanbanColumn";

import { useAuth } from "../context/useAuth";

import {
  getColumns,
  createColumn,
  renameColumn,
  reorderColumns,
  deleteColumn,
} from "../services/kanbanService";

import type {
  KanbanColumn as KanbanColumnType,
} from "../types/kanban";


interface KanbanBoardProps {

  workspaceId: number;

  projectId: number;

}


export default function KanbanBoard({
  workspaceId,
  projectId,
}: KanbanBoardProps) {

  const { token } = useAuth();

  const [columns, setColumns] =
    useState<KanbanColumnType[]>([]);

  const [columnName, setColumnName] = useState("");

  const [showForm, setShowForm] = useState(false);

  const [isLoading, setIsLoading] = useState(true);

  const [isBusy, setIsBusy] = useState(false);

  const [error, setError] = useState("");

  const [actionError, setActionError] = useState("");

  const [success, setSuccess] = useState("");


  useEffect(() => {

    if (!token) return;

    let cancelled = false;

    getColumns(
      workspaceId,
      projectId,
      token,
    )
      .then((data) => {

        if (!cancelled) {
          setColumns(data);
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

        if (!cancelled) {
          setIsLoading(false);
        }

      });

    return () => {
      cancelled = true;
    };

  }, [workspaceId, projectId, token]);


  async function refreshColumns() {

    if (!token) return;

    const data = await getColumns(
      workspaceId,
      projectId,
      token,
    );

    setColumns(data);

  }


  function clearMessages() {

    setActionError("");
    setSuccess("");

  }


  async function handleCreateColumn(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (!token || isBusy) return;

    clearMessages();

    const name = columnName.trim();

    if (name.length < 2) {

      setActionError(
        "Column name must contain at least 2 characters.",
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

      setColumnName("");
      setShowForm(false);

      await refreshColumns();

      setSuccess(
        "Column created successfully.",
      );

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to create column.",
      );

    } finally {

      setIsBusy(false);

    }

  }


  async function handleRenameColumn(
    columnId: number,
    name: string,
  ): Promise<boolean> {

    if (!token || isBusy) return false;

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

      setColumns((previous) =>
        previous.map((column) =>
          column.id === columnId
            ? updatedColumn
            : column,
        ),
      );

      setSuccess(
        "Column renamed successfully.",
      );

      return true;

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to rename column.",
      );

      return false;

    } finally {

      setIsBusy(false);

    }

  }


  async function handleDeleteColumn(
    columnId: number,
  ) {

    if (!token || isBusy) return;

    const column = columns.find(
      (item) => item.id === columnId,
    );

    if (!column || column.is_default) return;

    const confirmed = window.confirm(
      `Are you sure you want to delete "${column.name}"?`,
    );

    if (!confirmed) return;

    clearMessages();

    setIsBusy(true);

    try {

      await deleteColumn(
        workspaceId,
        projectId,
        columnId,
        token,
      );

      await refreshColumns();

      setSuccess(
        "Column deleted successfully.",
      );

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to delete column.",
      );

    } finally {

      setIsBusy(false);

    }

  }


  async function handleMoveColumn(
    columnId: number,
    direction: "left" | "right",
  ) {

    if (!token || isBusy) return;

    const currentIndex = columns.findIndex(
      (column) => column.id === columnId,
    );

    if (currentIndex === -1) return;

    if (columns[currentIndex].is_default) return;

    const targetIndex =
      direction === "left"
        ? currentIndex - 1
        : currentIndex + 1;

    // To Do and Done must remain at the board edges.
    if (
      targetIndex < 1 ||
      targetIndex >= columns.length - 1
    ) return;

    clearMessages();

    const reordered = [...columns];

    [
      reordered[currentIndex],
      reordered[targetIndex],
    ] = [
      reordered[targetIndex],
      reordered[currentIndex],
    ];

    setIsBusy(true);

    try {

      const updatedColumns = await reorderColumns(
        workspaceId,
        projectId,
        {
          column_ids: reordered.map(
            (column) => column.id,
          ),
        },
        token,
      );

      setColumns(updatedColumns);

      setSuccess(
        "Column order updated successfully.",
      );

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to reorder columns.",
      );

    } finally {

      setIsBusy(false);

    }

  }


  return (

    <section className="min-w-0 rounded-xl border border-slate-200 bg-white p-6">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <h2 className="text-xl font-semibold text-slate-900">
            Kanban Board
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            {columns.length} columns
          </p>

        </div>

        {!isLoading && !error && (

          <button
            type="button"
            disabled={isBusy}
            onClick={() => {

              setShowForm(!showForm);
              setColumnName("");
              clearMessages();

            }}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {showForm
              ? "Cancel"
              : "+ Add Column"}
          </button>

        )}

      </div>

      {isLoading && (

        <p className="mt-6 text-sm text-slate-500">
          Loading Kanban board...
        </p>

      )}

      {error && (

        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>

      )}

      {actionError && (

        <p
          role="alert"
          className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
        >
          {actionError}
        </p>

      )}

      {success && (

        <p
          role="status"
          className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700"
        >
          {success}
        </p>

      )}

      {showForm && (

        <form
          onSubmit={handleCreateColumn}
          className="mt-5 space-y-3 rounded-lg bg-slate-50 p-4"
        >

          <label
            htmlFor="column-name"
            className="block text-sm font-medium text-slate-700"
          >
            Column name
          </label>

          <div className="flex flex-wrap gap-3">

            <input
              id="column-name"
              type="text"
              value={columnName}
              onChange={(event) =>
                setColumnName(event.target.value)
              }
              placeholder="e.g. Testing"
              required
              maxLength={100}
              disabled={isBusy}
              className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            />

            <button
              type="submit"
              disabled={isBusy}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {isBusy
                ? "Saving..."
                : "Create Column"}
            </button>

          </div>

        </form>

      )}

      {!isLoading && !error && (

        <div className="mt-6 flex gap-4 overflow-x-auto pb-4">

          {columns.map((column, index) => (

            <KanbanColumn
              key={column.id}
              column={column}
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
            />

          ))}

        </div>

      )}

    </section>

  );

}