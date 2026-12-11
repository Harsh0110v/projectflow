import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
    Link,
    useNavigate,
    useParams,
} from "react-router-dom";

import Navbar from "../components/Navbar";
import ProjectMembers from "../components/ProjectMembers";
import KanbanBoard from "../components/KanbanBoard";
import AIProjectPlanner from "../components/AIProjectPlanner";

import { useAuth } from "../context/useAuth";

import {
    getProject,
    updateProject,
    deleteProject,
} from "../services/projectService";

import type { Project } from "../types/project";


function formatDate(value: string | null): string {

    if (!value) {
        return "Not set";
    }

    return new Date(
        `${value.slice(0, 10)}T00:00:00`,
    ).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "long",
        year: "numeric",
    });
}


export default function ProjectDetailsPage() {

    const { workspaceId, projectId } = useParams();

    const { token } = useAuth();

    const navigate = useNavigate();

    const workspaceNumber = Number(workspaceId);
    const projectNumber = Number(projectId);

    const validIds =
        Number.isSafeInteger(workspaceNumber) &&
        workspaceNumber > 0 &&
        Number.isSafeInteger(projectNumber) &&
        projectNumber > 0;

    const [project, setProject] =
        useState<Project | null>(null);

    const [name, setName] = useState("");
    const [description, setDescription] = useState("");
    const [startDate, setStartDate] = useState("");
    const [deadline, setDeadline] = useState("");

    const [isLoading, setIsLoading] = useState(true);
    const [isEditing, setIsEditing] = useState(false);
    const [isSaving, setIsSaving] = useState(false);
    const [isDeleting, setIsDeleting] = useState(false);

    const [error, setError] = useState("");
    const [actionError, setActionError] = useState("");
    const [success, setSuccess] = useState("");

    const canDelete =
        project?.role === "owner" ||
        project?.role === "admin";

    const canEdit =
        canDelete ||
        project?.role === "manager";


    useEffect(() => {

        if (!token || !validIds) return;

        let cancelled = false;

        getProject(
            workspaceNumber,
            projectNumber,
            token,
        )
            .then((data) => {

                if (!cancelled) {

                    setProject(data);
                    setName(data.name);
                    setDescription(data.description || "");
                    setStartDate(data.start_date || "");
                    setDeadline(data.deadline || "");
                }

            })
            .catch((err) => {

                if (!cancelled) {

                    setError(
                        err instanceof Error
                            ? err.message
                            : "Unable to load project.",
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

    }, [
        workspaceNumber,
        projectNumber,
        token,
        validIds,
    ]);


    function cancelEditing() {

        if (!project) return;

        setName(project.name);
        setDescription(project.description || "");
        setStartDate(project.start_date || "");
        setDeadline(project.deadline || "");

        setIsEditing(false);
        setActionError("");
    }


    async function handleUpdateProject(
        event: FormEvent<HTMLFormElement>,
    ) {

        event.preventDefault();

        if (
            !token ||
            !project ||
            !canEdit ||
            isSaving ||
            isDeleting
        ) return;

        setActionError("");
        setSuccess("");

        if (name.trim().length < 2) {

            setActionError(
                "Project name must contain at least 2 characters.",
            );

            return;
        }

        if (
            startDate &&
            deadline &&
            deadline < startDate
        ) {

            setActionError(
                "Deadline cannot be earlier than start date.",
            );

            return;
        }

        setIsSaving(true);

        try {

            const updatedProject = await updateProject(
                workspaceNumber,
                projectNumber,
                {
                    name: name.trim(),
                    description: description.trim() || null,
                    start_date: startDate || null,
                    deadline: deadline || null,
                },
                token,
            );

            setProject(updatedProject);

            setName(updatedProject.name);

            setDescription(
                updatedProject.description || "",
            );

            setStartDate(
                updatedProject.start_date || "",
            );

            setDeadline(
                updatedProject.deadline || "",
            );

            setIsEditing(false);

            setSuccess(
                "Project updated successfully.",
            );

        } catch (err) {

            setActionError(
                err instanceof Error
                    ? err.message
                    : "Unable to update project.",
            );

        } finally {

            setIsSaving(false);
        }
    }


    async function handleDeleteProject() {

        if (
            !token ||
            !project ||
            !canDelete ||
            isDeleting ||
            isSaving
        ) return;

        const confirmed = window.confirm(
            `Are you sure you want to delete "${project.name}"? This action cannot be undone.`,
        );

        if (!confirmed) return;

        setIsDeleting(true);
        setActionError("");
        setSuccess("");

        try {

            await deleteProject(
                workspaceNumber,
                projectNumber,
                token,
            );

            navigate(
                `/workspaces/${workspaceNumber}`,
                { replace: true },
            );

        } catch (err) {

            setActionError(
                err instanceof Error
                    ? err.message
                    : "Unable to delete project.",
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
                    to={
                        validIds
                            ? `/workspaces/${workspaceNumber}`
                            : "/workspaces"
                    }
                    className="text-sm font-medium text-indigo-600 hover:text-indigo-800"
                >
                    &larr; Back to Workspace
                </Link>

                {!validIds && (

                    <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
                        Invalid project or workspace ID.
                    </p>

                )}

                {validIds && isLoading && (

                    <p className="mt-6 text-slate-500">
                        Loading project...
                    </p>

                )}

                {error && (

                    <p className="mt-6 rounded-lg bg-red-50 p-4 text-red-700">
                        {error}
                    </p>

                )}

                {project && !error && (

                    <>

                        <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6">

                            <div className="flex flex-wrap items-start justify-between gap-4">

                                <div>

                                    <div className="flex flex-wrap items-center gap-3">

                                        <h1 className="text-3xl font-bold text-slate-900">
                                            {project.name}
                                        </h1>

                                        <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-medium capitalize text-indigo-700">

                                            {project.role === "manager"
                                                ? "Project Manager"
                                                : project.role}

                                        </span>

                                    </div>

                                    <p className="mt-3 whitespace-pre-wrap text-slate-600">
                                        {project.description || "No description"}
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
                                            Edit Project
                                        </button>

                                    )}

                                    {canDelete && (

                                        <button
                                            type="button"
                                            disabled={isDeleting || isSaving}
                                            onClick={handleDeleteProject}
                                            className="rounded-lg border border-red-200 px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 disabled:opacity-50"
                                        >
                                            {isDeleting
                                                ? "Deleting..."
                                                : "Delete Project"}
                                        </button>

                                    )}

                                </div>

                            </div>

                            <div className="mt-6 grid gap-4 sm:grid-cols-3">

                                <div className="rounded-lg bg-slate-50 p-4">

                                    <p className="text-sm text-slate-500">
                                        Start date
                                    </p>

                                    <p className="mt-1 font-medium text-slate-900">
                                        {formatDate(project.start_date)}
                                    </p>

                                </div>

                                <div className="rounded-lg bg-slate-50 p-4">

                                    <p className="text-sm text-slate-500">
                                        Deadline
                                    </p>

                                    <p className="mt-1 font-medium text-slate-900">
                                        {formatDate(project.deadline)}
                                    </p>

                                </div>

                                <div className="rounded-lg bg-slate-50 p-4">

                                    <p className="text-sm text-slate-500">
                                        Created on
                                    </p>

                                    <p className="mt-1 font-medium text-slate-900">
                                        {formatDate(project.created_at)}
                                    </p>

                                </div>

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
                                    onSubmit={handleUpdateProject}
                                    className="mt-6 space-y-4 rounded-lg bg-slate-50 p-5"
                                >

                                    <h2 className="text-lg font-semibold text-slate-900">
                                        Edit project details
                                    </h2>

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
                                            onChange={(event) =>
                                                setName(event.target.value)
                                            }
                                            required
                                            maxLength={150}
                                            disabled={isSaving}
                                            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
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
                                            onChange={(event) =>
                                                setDescription(event.target.value)
                                            }
                                            rows={4}
                                            maxLength={5000}
                                            disabled={isSaving}
                                            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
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
                                                onChange={(event) =>
                                                    setStartDate(event.target.value)
                                                }
                                                disabled={isSaving}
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
                                                min={startDate || undefined}
                                                onChange={(event) =>
                                                    setDeadline(event.target.value)
                                                }
                                                disabled={isSaving}
                                                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                                            />

                                        </div>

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

                        <div className="mt-6">

                            <KanbanBoard
                                key={`kanban-${project.id}`}
                                workspaceId={workspaceNumber}
                                projectId={projectNumber}
                                currentRole={project.role}
                            />

                        </div>

                        <div className="mt-6">

                            <AIProjectPlanner
                                key={`ai-planner-${project.id}`}
                                workspaceId={workspaceNumber}
                                projectId={projectNumber}
                                projectName={project.name}
                                projectDescription={project.description}
                            />

                        </div>

                        <div className="mt-6">

                            <ProjectMembers
                                key={`members-${project.id}`}
                                workspaceId={workspaceNumber}
                                projectId={projectNumber}
                                currentRole={project.role}
                            />

                        </div>

                    </>

                )}

            </main>

        </div>

    );
}