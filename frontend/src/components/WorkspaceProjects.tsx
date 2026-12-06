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

  if (!value) return "Not set";

  return new Date(`${value}T00:00:00`).toLocaleDateString(
    "en-GB",
    {
      day: "numeric",
      month: "short",
      year: "numeric",
    },
  );
}


export default function WorkspaceProjects({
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

  const canCreateProjects =
    currentRole === "owner" ||
    currentRole === "admin";


  useEffect(() => {

    if (!token) return;

    let cancelled = false;

    getProjects(workspaceId, token)
      .then((data) => {

        if (!cancelled) {
          setProjects(data);
        }

      })
      .catch((err) => {

        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load projects.",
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

  }, [workspaceId, token]);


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

    if (!token || isCreating || !canCreateProjects) return;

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

          <p className="mt-1 text-sm text-slate-500">
            {canCreateProjects
              ? "Manage your workspace projects."
              : "View projects assigned to you."}
          </p>

        </div>

        {canCreateProjects && (

          <button
            type="button"
            disabled={isLoading || isCreating || !!error}
            onClick={() => {
              resetForm();
              setShowForm(!showForm);
            }}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {showForm ? "Cancel" : "+ Create Project"}
          </button>

        )}

      </div>

      {isLoading && (
        <p className="mt-5 text-slate-500">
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

      {showForm && canCreateProjects && (

        <form
          onSubmit={handleCreateProject}
          className="mt-5 space-y-4 rounded-lg bg-slate-50 p-4"
        >

          <h3 className="font-medium text-slate-900">
            Create a new project
          </h3>

          {formError && (
            <p className="text-sm text-red-600">
              {formError}
            </p>
          )}

          <div>

            <label
              htmlFor="project-name"
              className="mb-1 block text-sm font-medium"
            >
              Project name
            </label>

            <input
              id="project-name"
              value={name}
              onChange={(event) =>
                setName(event.target.value)
              }
              required
              maxLength={150}
              disabled={isCreating}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
            />

          </div>

          <div>

            <label
              htmlFor="project-description"
              className="mb-1 block text-sm font-medium"
            >
              Description
            </label>

            <textarea
              id="project-description"
              value={description}
              onChange={(event) =>
                setDescription(event.target.value)
              }
              maxLength={5000}
              rows={4}
              disabled={isCreating}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
            />

          </div>

          <div className="grid gap-3 sm:grid-cols-2">

            <div>

              <label
                htmlFor="project-start-date"
                className="mb-1 block text-sm font-medium"
              >
                Start date
              </label>

              <input
                id="project-start-date"
                type="date"
                value={startDate}
                onChange={(event) =>
                  setStartDate(event.target.value)
                }
                disabled={isCreating}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              />

            </div>

            <div>

              <label
                htmlFor="project-deadline"
                className="mb-1 block text-sm font-medium"
              >
                Deadline
              </label>

              <input
                id="project-deadline"
                type="date"
                value={deadline}
                onChange={(event) =>
                  setDeadline(event.target.value)
                }
                disabled={isCreating}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
              />

            </div>

          </div>

          <button
            type="submit"
            disabled={isCreating}
            className="w-full rounded-lg bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {isCreating ? "Creating..." : "Create Project"}
          </button>

        </form>

      )}

      {!isLoading && !error && projects.length === 0 && (

        <p className="mt-5 rounded-lg border border-dashed border-slate-300 p-5 text-center text-sm text-slate-500">

          {canCreateProjects
            ? "No projects yet."
            : "No projects have been assigned to you."}

        </p>

      )}

      <div className="mt-5 space-y-3">

        {projects.map((project) => (

          <Link
            key={project.id}
            to={`/workspaces/${workspaceId}/projects/${project.id}`}
            className="block rounded-lg border border-slate-200 p-4 transition-colors hover:border-indigo-400 hover:bg-indigo-50/30"
          >

            <div className="flex items-start gap-3">

              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-indigo-100 font-semibold text-indigo-700">
                {project.name.charAt(0).toUpperCase()}
              </div>

              <div className="min-w-0 flex-1">

                <div className="flex flex-wrap items-center justify-between gap-2">

                  <h3 className="font-semibold text-slate-900">
                    {project.name}
                  </h3>

                  <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium capitalize text-indigo-700">
                    {project.role === "manager"
                      ? "Project Manager"
                      : project.role}
                  </span>

                </div>

                <p className="mt-1 text-sm text-slate-500">
                  {project.description || "No description"}
                </p>

              </div>

            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">

              <div>

                <p className="text-slate-500">Start date</p>

                <p className="font-medium">
                  {formatDate(project.start_date)}
                </p>

              </div>

              <div>

                <p className="text-slate-500">Deadline</p>

                <p className="font-medium">
                  {formatDate(project.deadline)}
                </p>

              </div>

            </div>

            <p className="mt-4 text-sm font-medium text-indigo-600">
              Open Project →
            </p>

          </Link>

        ))}

      </div>

    </section>

  );
}