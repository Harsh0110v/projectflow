import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../context/useAuth";

import {
  getProjects,
  createProject,
} from "../services/projectService";

import type { Project } from "../types/project";
import type { WorkspaceRole } from "../types/workspace";


interface WorkspaceProjectsProps {
  workspaceId: number;
  currentRole: WorkspaceRole;
}


function formatDate(value: string | null) {
  if (!value) {
    return "Not set";
  }

  return new Date(`${value}T00:00:00`).toLocaleDateString(
    "en-GB",
    {
      day: "numeric",
      month: "short",
      year: "numeric",
    },
  );
}


function WorkspaceProjects({
  workspaceId,
  currentRole,
}: WorkspaceProjectsProps) {

  const { token } = useAuth();

  const [projects, setProjects] = useState<Project[]>([]);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [startDate, setStartDate] = useState("");
  const [deadline, setDeadline] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);

  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  const canManageProjects =
    currentRole === "owner" ||
    currentRole === "admin";


  useEffect(() => {

    if (!token || !canManageProjects) {
      return;
    }

    let cancelled = false;

    getProjects(workspaceId, token)
      .then((data) => {
        if (!cancelled) {
          setProjects(data);
        }
      })
      .catch((err: Error) => {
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

  }, [workspaceId, token, canManageProjects]);


  function resetForm() {
    setName("");
    setDescription("");
    setStartDate("");
    setDeadline("");
    setFormError("");
  }


  async function handleCreateProject(
    event: FormEvent<HTMLFormElement>,
  ) {

    event.preventDefault();

    if (!token || isCreating || !canManageProjects) {
      return;
    }

    setFormError("");
    setSuccess("");

    if (name.trim().length < 2) {
      setFormError(
        "Project name must contain at least 2 characters.",
      );
      return;
    }

    if (startDate && deadline && deadline < startDate) {
      setFormError(
        "Deadline cannot be earlier than start date.",
      );
      return;
    }

    setIsCreating(true);

    try {

      const project = await createProject(
        workspaceId,
        {
          name: name.trim(),
          description: description.trim() || null,
          start_date: startDate || null,
          deadline: deadline || null,
        },
        token,
      );

      setProjects((previous) => [
        project,
        ...previous,
      ]);

      resetForm();
      setShowForm(false);
      setSuccess("Project created successfully.");

    } catch (err) {

      setFormError(
        err instanceof Error
          ? err.message
          : "Unable to create project.",
      );

    } finally {

      setIsCreating(false);

    }
  }


  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            Projects
          </h2>

          <p className="mt-1 text-sm text-slate-600">
            Manage your workspace projects.
          </p>
        </div>

        {canManageProjects && (
          <button
            type="button"
            disabled={isLoading || isCreating || !!error}
            onClick={() => {
              resetForm();
              setSuccess("");
              setShowForm(!showForm);
            }}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {showForm ? "Cancel" : "+ Create Project"}
          </button>
        )}

      </div>


      {!canManageProjects && (
        <p className="mt-4 rounded-lg bg-slate-100 p-4 text-sm text-slate-600">
          Project access is currently restricted to workspace
          owners and administrators.
        </p>
      )}


      {canManageProjects && isLoading && (
        <p className="mt-4 text-slate-600">
          Loading projects...
        </p>
      )}


      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}


      {success && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {success}
        </p>
      )}


      {showForm && canManageProjects && (

        <form
          onSubmit={handleCreateProject}
          className="mt-5 space-y-4 rounded-lg border border-slate-200 bg-slate-50 p-4"
        >

          <h3 className="font-semibold text-slate-900">
            Create a new project
          </h3>

          {formError && (
            <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {formError}
            </p>
          )}

          <div>
            <label
              htmlFor="project-name"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Project name
            </label>

            <input
              id="project-name"
              type="text"
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={150}
              required
              disabled={isCreating}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              placeholder="Enter project name"
            />
          </div>


          <div>
            <label
              htmlFor="project-description"
              className="mb-1 block text-sm font-medium text-slate-700"
            >
              Description
            </label>

            <textarea
              id="project-description"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={5000}
              rows={4}
              disabled={isCreating}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              placeholder="Describe your project"
            />
          </div>


          <div className="grid gap-4 sm:grid-cols-2">

            <div>
              <label
                htmlFor="project-start-date"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Start date
              </label>

              <input
                id="project-start-date"
                type="date"
                value={startDate}
                onChange={(event) => setStartDate(event.target.value)}
                disabled={isCreating}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              />
            </div>

            <div>
              <label
                htmlFor="project-deadline"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Deadline
              </label>

              <input
                id="project-deadline"
                type="date"
                value={deadline}
                onChange={(event) => setDeadline(event.target.value)}
                disabled={isCreating}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              />
            </div>

          </div>


          <button
            type="submit"
            disabled={isCreating}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {isCreating ? "Creating..." : "Create Project"}
          </button>

        </form>

      )}


      {canManageProjects &&
        !isLoading &&
        !error &&
        projects.length === 0 && (

          <div className="mt-5 rounded-lg border border-dashed border-slate-300 p-6 text-center">
            <p className="font-medium text-slate-700">
              No projects yet
            </p>

            <p className="mt-1 text-sm text-slate-500">
              Create your first project to get started.
            </p>
          </div>

        )}


      {canManageProjects && !isLoading && !error && (

        <div className="mt-5 space-y-4">

          {projects.map((project) => (

            <Link
              key={project.id}
              to={`/workspaces/${workspaceId}/projects/${project.id}`}
              className="block rounded-lg border border-slate-200 p-4 transition-colors hover:border-indigo-400 hover:bg-indigo-50/30"
            >

              <div className="flex items-start gap-3">

                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-indigo-100 font-bold text-indigo-600">
                  {project.name.charAt(0).toUpperCase()}
                </div>

                <div className="min-w-0 flex-1">

                  <h3 className="break-words font-semibold text-slate-900">
                    {project.name}
                  </h3>

                  <p className="mt-1 whitespace-pre-wrap break-words text-sm text-slate-600">
                    {project.description || "No description provided."}
                  </p>

                </div>

              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 border-t border-slate-100 pt-3">

                <div>
                  <p className="text-xs text-slate-500">
                    Start date
                  </p>

                  <p className="mt-1 text-sm font-medium text-slate-700">
                    {formatDate(project.start_date)}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500">
                    Deadline
                  </p>

                  <p className="mt-1 text-sm font-medium text-slate-700">
                    {formatDate(project.deadline)}
                  </p>
                </div>

              </div>

              <p className="mt-4 text-sm font-semibold text-indigo-600">
                Open Project &rarr;
              </p>

            </Link>

          ))}

        </div>

      )}

    </section>
  );
}


export default WorkspaceProjects;