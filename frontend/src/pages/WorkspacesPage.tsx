import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import Navbar from "../components/Navbar";
import { useAuth } from "../context/useAuth";
import { getWorkspaces, createWorkspace } from "../services/workspaceService";
import type { WorkspaceWithRole } from "../types/workspace";

const emptyForm = { name: "", description: "" };

const inputClass =
  "mt-2 w-full rounded-lg border border-slate-300 px-4 py-3";

const labelClass = "block font-medium text-slate-700";

const buttonClass =
  "rounded-lg bg-indigo-600 px-5 py-3 text-white hover:bg-indigo-700 disabled:opacity-50";

export default function WorkspacesPage() {
  const { token } = useAuth();

  const [workspaces, setWorkspaces] = useState<WorkspaceWithRole[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");

  useEffect(() => {
    if (!token) return;

    let cancelled = false;

    getWorkspaces(token)
      .then((data) => {
        if (!cancelled) setWorkspaces(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Unable to load workspaces.",
          );
        }
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [token]);

  function updateField(field: keyof typeof emptyForm, value: string) {
    setForm((previous) => ({ ...previous, [field]: value }));
  }

  async function handleCreateWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!token || isCreating) return;

    setFormError("");

    if (form.name.trim().length < 2) {
      setFormError("Workspace name must contain at least 2 characters.");
      return;
    }

    setIsCreating(true);

    try {
      const workspace = await createWorkspace(
        {
          name: form.name.trim(),
          description: form.description.trim() || null,
        },
        token,
      );

      const newWorkspace: WorkspaceWithRole = {
        ...workspace,
        role: "owner",
      };

      setWorkspaces((previous) => [newWorkspace, ...previous]);
      setForm(emptyForm);
      setShowForm(false);
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to create workspace.",
      );
    } finally {
      setIsCreating(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-100">
      <Navbar />

      <main className="mx-auto max-w-7xl px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">
              My Workspaces
            </h1>
            <p className="mt-2 text-slate-600">
              Manage your teams, workspaces and projects.
            </p>
          </div>

          <button
            onClick={() => {
              setShowForm((previous) => !previous);
              setFormError("");
            }}
            disabled={isCreating || isLoading || !!error}
            className={`${buttonClass} font-medium`}
          >
            {showForm ? "Cancel" : "+ Create Workspace"}
          </button>
        </div>

        {showForm && (
          <form
            onSubmit={handleCreateWorkspace}
            className="mt-6 rounded-xl border border-slate-200 bg-white p-6"
          >
            <h2 className="text-xl font-semibold text-slate-900">
              Create a workspace
            </h2>

            {formError && (
              <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">
                {formError}
              </p>
            )}

            <div className="mt-4">
              <label htmlFor="workspaceName" className={labelClass}>
                Workspace name
              </label>
              <input
                id="workspaceName"
                type="text"
                value={form.name}
                onChange={(event) => updateField("name", event.target.value)}
                required
                maxLength={100}
                disabled={isCreating}
                placeholder="Enter workspace name"
                className={inputClass}
              />
            </div>

            <div className="mt-4">
              <label htmlFor="workspaceDescription" className={labelClass}>
                Description (optional)
              </label>
              <textarea
                id="workspaceDescription"
                value={form.description}
                onChange={(event) =>
                  updateField("description", event.target.value)
                }
                maxLength={2000}
                rows={4}
                disabled={isCreating}
                placeholder="Describe your workspace"
                className={inputClass}
              />
            </div>

            <button
              type="submit"
              disabled={isCreating}
              className={`${buttonClass} mt-5`}
            >
              {isCreating ? "Creating..." : "Create Workspace"}
            </button>
          </form>
        )}

        {error && (
          <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
            {error}
          </p>
        )}

        {isLoading && (
          <p className="mt-8 text-slate-600">Loading workspaces...</p>
        )}

        {!isLoading && !error && (
          workspaces.length === 0 ? (
            <div className="mt-8 rounded-xl border border-slate-200 bg-white p-10 text-center">
              <h2 className="text-xl font-semibold">No workspaces yet</h2>
              <p className="mt-2 text-slate-600">
                Create your first workspace to get started.
              </p>
            </div>
          ) : (
            <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {workspaces.map((workspace) => (
                <Link
                  key={workspace.id}
                  to={`/workspaces/${workspace.id}`}
                  className="rounded-xl border border-slate-200 bg-white p-6 transition hover:border-indigo-400 hover:shadow-md"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-xl font-bold text-indigo-600">
                      {workspace.name.charAt(0).toUpperCase()}
                    </div>

                    <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium capitalize text-slate-700">
                      {workspace.role}
                    </span>
                  </div>

                  <h2 className="mt-4 break-words text-xl font-semibold text-slate-900">
                    {workspace.name}
                  </h2>

                  <p className="mt-2 line-clamp-3 break-words text-sm text-slate-600">
                    {workspace.description || "No description provided."}
                  </p>

                  <p className="mt-5 text-sm font-medium text-indigo-600">
                    Open workspace &rarr;
                  </p>
                </Link>
              ))}
            </div>
          )
        )}
      </main>
    </div>
  );
}