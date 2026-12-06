import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  Link,
  useNavigate,
  useParams,
} from "react-router-dom";

import Navbar from "../components/Navbar";
import WorkspaceMembers from "../components/WorkspaceMembers";
import WorkspaceProjects from "../components/WorkspaceProjects";

import { useAuth } from "../context/useAuth";

import {
  getWorkspace,
  updateWorkspace,
  deleteWorkspace,
} from "../services/workspaceService";

import type {
  WorkspaceWithRole,
} from "../types/workspace";


export default function WorkspaceDetailsPage() {

  const { workspaceId } = useParams();

  const { token } = useAuth();

  const navigate = useNavigate();

  const workspaceNumber = Number(workspaceId);

  const validId =
    Number.isSafeInteger(workspaceNumber) &&
    workspaceNumber > 0;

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

  const canEdit =
    workspace?.role === "owner" ||
    workspace?.role === "admin";

  const canDelete =
    workspace?.role === "owner";


  useEffect(() => {

    if (!token || !validId) return;

    let cancelled = false;

    getWorkspace(workspaceNumber, token)
      .then((data) => {

        if (!cancelled) {

          setWorkspace(data);
          setName(data.name);
          setDescription(data.description || "");

        }

      })
      .catch((err) => {

        if (!cancelled) {

          setError(
            err instanceof Error
              ? err.message
              : "Unable to load workspace.",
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

  }, [workspaceNumber, token, validId]);


  function cancelEditing() {

    if (!workspace) return;

    setName(workspace.name);
    setDescription(workspace.description || "");

    setIsEditing(false);
    setActionError("");

  }


  async function handleUpdateWorkspace(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (
      !token ||
      !workspace ||
      !canEdit ||
      isSaving ||
      isDeleting
    ) return;

    setActionError("");
    setSuccess("");

    if (name.trim().length < 2) {

      setActionError(
        "Workspace name must contain at least 2 characters.",
      );

      return;
    }

    setIsSaving(true);

    try {

      const updatedWorkspace = await updateWorkspace(
        workspaceNumber,
        {
          name: name.trim(),
          description: description.trim() || null,
        },
        token,
      );

      setWorkspace({
        ...updatedWorkspace,
        role: workspace.role,
      });

      setName(updatedWorkspace.name);

      setDescription(
        updatedWorkspace.description || "",
      );

      setIsEditing(false);

      setSuccess(
        "Workspace updated successfully.",
      );

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to update workspace.",
      );

    } finally {

      setIsSaving(false);

    }
  }


  async function handleDeleteWorkspace() {

    if (
      !token ||
      !workspace ||
      !canDelete ||
      isDeleting ||
      isSaving
    ) return;

    const confirmed = window.confirm(
      `Are you sure you want to delete "${workspace.name}"? All projects in this workspace will also be deleted. This action cannot be undone.`,
    );

    if (!confirmed) return;

    setIsDeleting(true);
    setActionError("");
    setSuccess("");

    try {

      await deleteWorkspace(
        workspaceNumber,
        token,
      );

      navigate(
        "/workspaces",
        { replace: true },
      );

    } catch (err) {

      setActionError(
        err instanceof Error
          ? err.message
          : "Unable to delete workspace.",
      );

    } finally {

      setIsDeleting(false);

    }
  }


  return (

    <div className="min-h-screen bg-slate-100">

      <Navbar />

      <main className="mx-auto max-w-7xl px-6 py-8">

        <Link
          to="/workspaces"
          className="text-sm font-medium text-indigo-600 hover:text-indigo-800"
        >
          ← Back to Workspaces
        </Link>

        {!validId && (

          <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
            Invalid workspace ID.
          </p>

        )}

        {validId && isLoading && (

          <p className="mt-6 text-slate-500">
            Loading workspace...
          </p>

        )}

        {error && (

          <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
            {error}
          </p>

        )}

        {workspace && !error && (

          <>

            <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">

              <div className="flex flex-wrap items-start justify-between gap-4">

                <div>

                  <div className="flex flex-wrap items-center gap-3">

                    <h1 className="text-3xl font-bold text-slate-900">
                      {workspace.name}
                    </h1>

                    <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-medium capitalize text-indigo-700">
                      {workspace.role}
                    </span>

                  </div>

                  <p className="mt-3 whitespace-pre-wrap text-slate-600">
                    {workspace.description || "No description"}
                  </p>

                </div>

                <div className="flex flex-wrap gap-2">

                  {canEdit && !isEditing && (

                    <button
                      type="button"
                      disabled={isDeleting}
                      onClick={() => {

                        setIsEditing(true);
                        setActionError("");
                        setSuccess("");

                      }}
                      className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      Edit Workspace
                    </button>

                  )}

                  {canDelete && (

                    <button
                      type="button"
                      disabled={isDeleting || isSaving}
                      onClick={handleDeleteWorkspace}
                      className="rounded-lg border border-red-200 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                    >
                      {isDeleting
                        ? "Deleting..."
                        : "Delete Workspace"}
                    </button>

                  )}

                </div>

              </div>

              <div className="mt-6 rounded-lg bg-slate-50 p-4">

                <p className="text-sm text-slate-500">
                  Created on
                </p>

                <p className="mt-1 font-medium text-slate-900">

                  {new Date(
                    workspace.created_at,
                  ).toLocaleDateString("en-GB", {
                    day: "numeric",
                    month: "long",
                    year: "numeric",
                  })}

                </p>

              </div>

              {success && (

                <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
                  {success}
                </p>

              )}

              {actionError && (

                <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {actionError}
                </p>

              )}

              {isEditing && canEdit && (

                <form
                  onSubmit={handleUpdateWorkspace}
                  className="mt-6 space-y-4 rounded-lg bg-slate-50 p-5"
                >

                  <h2 className="text-lg font-semibold text-slate-900">
                    Edit workspace details
                  </h2>

                  <div>

                    <label
                      htmlFor="edit-workspace-name"
                      className="mb-1 block text-sm font-medium text-slate-700"
                    >
                      Workspace name
                    </label>

                    <input
                      id="edit-workspace-name"
                      type="text"
                      value={name}
                      onChange={(event) =>
                        setName(event.target.value)
                      }
                      required
                      maxLength={100}
                      disabled={isSaving}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                    />

                  </div>

                  <div>

                    <label
                      htmlFor="edit-workspace-description"
                      className="mb-1 block text-sm font-medium text-slate-700"
                    >
                      Description
                    </label>

                    <textarea
                      id="edit-workspace-description"
                      value={description}
                      onChange={(event) =>
                        setDescription(event.target.value)
                      }
                      rows={4}
                      maxLength={2000}
                      disabled={isSaving}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                    />

                  </div>

                  <div className="flex gap-3">

                    <button
                      type="submit"
                      disabled={isSaving || isDeleting}
                      className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      {isSaving
                        ? "Saving..."
                        : "Save Changes"}
                    </button>

                    <button
                      type="button"
                      disabled={isSaving}
                      onClick={cancelEditing}
                      className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                    >
                      Cancel
                    </button>

                  </div>

                </form>

              )}

            </section>

            <div className="mt-6 grid items-start gap-6 md:grid-cols-2">

              <WorkspaceProjects
                key={`projects-${workspace.id}`}
                workspaceId={workspace.id}
                currentRole={workspace.role}
              />

              <WorkspaceMembers
                key={`members-${workspace.id}`}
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