import { Link } from "react-router-dom";

import type {
    ProjectProgress,
} from "../types/dashboard";


interface DashboardProjectProgressProps {

    projects: ProjectProgress[];

}


function formatDate(value: string | null): string {

    if (!value) {

        return "No deadline";

    }

    return new Date(
        `${value}T00:00:00`
    ).toLocaleDateString("en-GB");

}


export default function DashboardProjectProgress({

    projects,

}: DashboardProjectProgressProps) {

    return (

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">

            <div className="mb-5 flex items-center justify-between">

                <h3 className="font-semibold text-slate-800">

                    Project Progress

                </h3>

                <span className="text-sm text-slate-500">

                    {projects.length} projects

                </span>

            </div>


            {projects.length === 0 && (

                <p className="py-6 text-center text-sm text-slate-500">

                    No accessible projects yet.

                </p>

            )}


            <div className="space-y-4">

                {projects.map((project) => (

                    <div
                        key={project.project_id}
                        className="rounded-lg border border-slate-200 p-4"
                    >

                        <div className="flex flex-wrap items-center justify-between gap-2">

                            <Link
                                to={`/workspaces/${project.workspace_id}/projects/${project.project_id}`}
                                className="font-medium text-blue-600 hover:underline"
                            >

                                {project.project_name}

                            </Link>

                            <span className="font-semibold text-slate-700">

                                {project.completion_percentage}%

                            </span>

                        </div>


                        <div
                            role="progressbar"
                            aria-label={`${project.project_name} completion`}
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-valuenow={project.completion_percentage}
                            className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-200"
                        >

                            <div
                                className="h-full rounded-full bg-blue-500 transition-all"
                                style={{
                                    width: `${project.completion_percentage}%`,
                                }}
                            />

                        </div>


                        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-xs text-slate-500">

                            <span>

                                {project.completed_tasks} of {project.total_tasks} tasks completed

                            </span>

                            <span>

                                Deadline: {formatDate(project.deadline)}

                            </span>

                            {project.overdue_tasks > 0 && (

                                <span className="font-medium text-red-600">

                                    {project.overdue_tasks} overdue

                                </span>

                            )}

                        </div>

                    </div>

                ))}

            </div>

        </section>

    );

}