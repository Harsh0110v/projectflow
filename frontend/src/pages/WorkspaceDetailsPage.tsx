import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import WorkspaceMembers from "../components/WorkspaceMembers";
import { useAuth } from "../context/useAuth";
import {
  getWorkspace,
  updateWorkspace,
  deleteWorkspace,
} from "../services/workspaceService";
import type { WorkspaceWithRole } from "../types/workspace";

function WorkspaceDetailsPage() {
  const { workspaceId } = useParams();
  const { token } = useAuth();
  const navigate = useNavigate();

  const id = Number(workspaceId);

  const [workspace, setWorkspace] =
    useState<WorkspaceWithRole | null>(null);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    if (!token || !Number.isSafeInteger(id) || id <= 0) {
      return;
    }

    let cancelled = false;

    getWorkspace(id, token)
      .then((data) => {
        if (!cancelled) {
          setWorkspace(data);
          setName(data.name);
          setDescription(data.description || "");
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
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
  }, [id, token]);

  const canEdit =
    workspace?.role === "owner" ||
    workspace?.role === "admin";

  const canDelete = workspace?.role === "owner";

  async function handleUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!token || !workspace || !canEdit || isSaving || isDeleting) {
      return;
    }

    setActionError("");
    setSuccess("");

    if (name.trim().length < 2) {
      setActionError(
        "Workspace name must contain at least 2 characters."
      );
      return;
    }

    setIsSaving(true);

    try {
      const updatedWorkspace = await updateWorkspace(
        id,
        {
          name: name.trim(),
          description: description.trim() || null,
        },
        token
      );

      setWorkspace({
        ...updatedWorkspace,
        role: workspace.role,
      });

      setName(updatedWorkspace.name);
      setDescription(updatedWorkspace.description || "");
      setIsEditing(false);
      setSuccess("Workspace updated successfully.");
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to update workspace."
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function handleDelete() {
    if (!token || !workspace || !canDelete || isDeleting || isSaving) {
      return;
    }

    const confirmed = window.confirm(
      `Are you sure you want to delete "${workspace.name}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    setActionError("");
    setSuccess("");
    setIsDeleting(true);

    try {
      await deleteWorkspace(id, token);
      navigate("/workspaces", { replace: true });
    } catch (err) {
      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to delete workspace."
      );
    } finally {
      setIsDeleting(false);
    }
  }

  function cancelEditing() {
    if (!workspace) return;

    setName(workspace.name);
    setDescription(workspace.description || "");
    setIsEditing(false);
    setActionError("");
  }

  return (
    <div className="min-h-screen bg-slate-100">
      <Navbar />

      <main className="mx-auto max-w-7xl px-6 py-8">
        <Link
          to="/workspaces"
          className="font-medium text-indigo-600 hover:text-indigo-800"
        >
          ← Back to Workspaces
        </Link>

        {(!Number.isSafeInteger(id) || id <= 0) && (
          <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
            Invalid workspace ID.
          </p>
        )}

        {isLoading && Number.isSafeInteger(id) && id > 0 && (
          <p className="mt-6 text-slate-600">
            Loading workspace...
          </p>
        )}

        {error && (
          <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
            {error}
          </p>
        )}

        {!isLoading && !error && workspace && (
          <>
            <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-3">
                    <h1 className="break-words text-3xl font-bold text-slate-900">
                      {workspace.name}
                    </h1>

                    <span className="rounded-full bg-indigo-100 px-3 py-1 text-sm font-medium capitalize text-indigo-700">
                      {workspace.role}
                    </span>
                  </div>

                  <p className="mt-3 whitespace-pre-wrap break-words text-slate-600">
                    {workspace.description || "No description provided."}
                  </p>
                </div>

                <div className="flex flex-wrap gap-3">
                  {canEdit && !isEditing && (
                    <button
                      onClick={() => {
                        setIsEditing(true);
                        setActionError("");
                        setSuccess("");
                      }}
                      disabled={isDeleting}
                      className="rounded-lg border border-slate-300 px-4 py-2 font-medium hover:bg-slate-100 disabled:opacity-50"
                    >
                      Edit Workspace
                    </button>
                  )}

                  {canDelete && (
                    <button
                      onClick={handleDelete}
                      disabled={isDeleting || isSaving}
                      className="rounded-lg bg-red-600 px-4 py-2 font-medium text-white hover:bg-red-700 disabled:opacity-50"
                    >
                      {isDeleting ? "Deleting..." : "Delete Workspace"}
                    </button>
                  )}
                </div>
              </div>

              <p className="mt-5 text-sm text-slate-500">
                Created on{" "}
                {new Date(workspace.created_at).toLocaleDateString(
                  "en-GB"
                )}
              </p>

              {success && (
                <p className="mt-4 rounded-lg bg-green-50 p-3 text-green-700">
                  {success}
                </p>
              )}

              {actionError && (
                <p className="mt-4 rounded-lg bg-red-50 p-3 text-red-700">
                  {actionError}
                </p>
              )}

              {isEditing && canEdit && (
                <form
                  onSubmit={handleUpdate}
                  className="mt-6 border-t border-slate-200 pt-6"
                >
                  <h2 className="text-xl font-semibold">
                    Edit workspace details
                  </h2>

                  <div className="mt-4">
                    <label
                      htmlFor="editName"
                      className="block font-medium text-slate-700"
                    >
                      Workspace name
                    </label>

                    <input
                      id="editName"
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      required
                      maxLength={100}
                      disabled={isSaving || isDeleting}
                      className="mt-2 w-full rounded-lg border border-slate-300 px-4 py-3"
                    />
                  </div>

                  <div className="mt-4">
                    <label
                      htmlFor="editDescription"
                      className="block font-medium text-slate-700"
                    >
                      Description
                    </label>

                    <textarea
                      id="editDescription"
                      value={description}
                      onChange={(event) =>
                        setDescription(event.target.value)
                      }
                      maxLength={2000}
                      rows={4}
                      disabled={isSaving || isDeleting}
                      className="mt-2 w-full rounded-lg border border-slate-300 px-4 py-3"
                    />
                  </div>

                  <div className="mt-5 flex gap-3">
                    <button
                      type="submit"
                      disabled={isSaving || isDeleting}
                      className="rounded-lg bg-indigo-600 px-5 py-3 text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      {isSaving ? "Saving..." : "Save Changes"}
                    </button>

                    <button
                      type="button"
                      onClick={cancelEditing}
                      disabled={isSaving || isDeleting}
                      className="rounded-lg border border-slate-300 px-5 py-3 hover:bg-slate-100 disabled:opacity-50"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}
            </section>

            <div className="mt-6 grid items-start gap-6 md:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-6">
                <h2 className="text-xl font-semibold text-slate-900">
                  Projects
                </h2>

                <p className="mt-2 text-slate-600">
                  Workspace projects will appear here.
                </p>
              </section>

              <WorkspaceMembers
                key={workspace.id}
                workspaceId={workspace.id}
                currentRole={workspace.role}
              />
            </div>
          </>
        )}
      </main>
    </div>
  );
}

export default WorkspaceDetailsPage;